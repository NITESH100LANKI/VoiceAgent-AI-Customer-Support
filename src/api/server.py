from fastapi import FastAPI, UploadFile, File, Form, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional
import logging
import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from src.pipeline import AudioSupportPipeline, create_pipeline

# Load environment variables
load_dotenv()

class TextRequest(BaseModel):
    text: str
    parameters: Optional[Dict[str, Any]] = {}

class HealthResponse(BaseModel):
    status: str
    components: Dict[str, bool]
    message: str

class TextResponse(BaseModel):
    response_text: str
    audio_available: bool
    processing_time_ms: int

pipeline: Optional[AudioSupportPipeline] = None
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Modern FastAPI Lifespan (Replaces the deprecated @app.on_event)
@asynccontextmanager
async def lifespan(app: FastAPI):
    global pipeline
    try:
        logger.info("Starting API server...")
        pipeline = await create_pipeline(
            stt_config={"model": "base"},
            llm_config={"model": "llama3.2", "temperature": 0.7},
            tts_config={"voice": "en-US-AriaNeural"}
        )
        logger.info("Pipeline initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize pipeline: {str(e)}")
    
    yield  # Server runs here
    
    # Shutdown logic
    if pipeline:
        await pipeline.cleanup()
        pipeline = None

app = FastAPI(title="Audio Customer Support Agent API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

@app.get("/health", response_model=HealthResponse)
async def health_check():
    global pipeline
    if not pipeline:
        return HealthResponse(status="unhealthy", components={"pipeline_initialized": False, "stt_ready": False, "llm_ready": False, "tts_ready": False}, message="Not initialized")
    
    try:
        components = await pipeline.health_check()
        all_healthy = all(components.values())
        return HealthResponse(status="healthy" if all_healthy else "unhealthy", components=components, message="All ready" if all_healthy else "Some not ready")
    except Exception as e:
        return HealthResponse(status="error", components={}, message=str(e))

@app.post("/chat/text", response_model=TextResponse)
async def chat_text(request: TextRequest):
    global pipeline
    if not pipeline: raise HTTPException(status_code=503, detail="Pipeline not initialized")
    
    try:
        import time
        start_time = time.time()
        response_text, response_audio = await pipeline.process_text(request.text, **request.parameters)
        return TextResponse(
            response_text=response_text,
            audio_available=True if response_audio else False,
            processing_time_ms=int((time.time() - start_time) * 1000)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chat/audio")
async def chat_audio(audio: UploadFile = File(...), voice: Optional[str] = Form(None)):
    global pipeline
    if not pipeline: raise HTTPException(status_code=503, detail="Pipeline not initialized")
    
    try:
        audio_bytes = await audio.read()
        if len(audio_bytes) == 0: raise HTTPException(status_code=400, detail="Empty audio")
        
        # 5. Noise Reduction
        try:
            import noisereduce as nr
            import soundfile as sf
            import io
            data, samplerate = sf.read(io.BytesIO(audio_bytes))
            reduced_noise = nr.reduce_noise(y=data, sr=samplerate)
            out_buf = io.BytesIO()
            sf.write(out_buf, reduced_noise, samplerate, format='wav')
            audio_bytes = out_buf.getvalue()
        except Exception as e:
            logger.warning(f"Noise reduction skipped: {e}")
            
        kwargs = {}
        if voice:
            kwargs["voice"] = voice
        response_audio = await pipeline.process_audio(audio_bytes, **kwargs)
        return Response(content=response_audio, media_type="audio/mpeg", headers={"Content-Disposition": "attachment; filename=response.mp3"})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.websocket("/ws/audio")
async def websocket_audio(websocket: WebSocket):
    global pipeline
    await websocket.accept()
    if not pipeline:
        await websocket.close(code=1011, reason="Pipeline not initialized")
        return
        
    try:
        while True:
            # Receive audio chunk from client
            audio_bytes = await websocket.receive_bytes()
            
            # Process the audio with session memory support
            # For a true live stream, this would use a VAD (Voice Activity Detection) 
            # buffer, but for MVP we process each message as a discrete turn.
            response_audio = await pipeline.process_audio(audio_bytes, session_id="ws_session")
            
            # Send synthesized audio back
            if response_audio:
                await websocket.send_bytes(response_audio)
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
        if not websocket.client_state.name == "DISCONNECTED":
            await websocket.close(code=1011, reason=str(e))

@app.post("/upload/pdf")
async def upload_pdf(file: UploadFile = File(...)):
    global pipeline
    if not pipeline or not pipeline.llm_agent:
        raise HTTPException(status_code=503, detail="Pipeline not initialized")
        
    try:
        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_pdf:
            content = await file.read()
            temp_pdf.write(content)
            temp_path = temp_pdf.name
            
        success = await pipeline.llm_agent.ingest_pdf(temp_path)
        os.remove(temp_path)
        
        if success:
            return {"status": "success", "message": f"Ingested {file.filename} into RAG knowledge base."}
        else:
            raise HTTPException(status_code=500, detail="Failed to ingest PDF")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# THIS IS THE CRITICAL BLOCK THAT KEEPS THE SERVER OPEN!
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.api.server:app", host="0.0.0.0", port=8000, reload=True, log_level="info")