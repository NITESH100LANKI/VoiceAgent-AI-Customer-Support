"""
Audio Customer Support Agent Pipeline
"""
import asyncio
import logging
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass

from src.stt.base_stt import BaseSTT, STTService
from src.llm.agent import BaseAgent, CustomerSupportAgent
from src.tts.base_tts import BaseTTS, TTSService

@dataclass
class PipelineConfig:
    stt_config: Dict[str, Any]
    llm_config: Dict[str, Any]
    tts_config: Dict[str, Any]
    enable_logging: bool = True

class AudioSupportPipeline:
    def __init__(self, config: PipelineConfig):
        self.config = config
        self.stt: Optional[BaseSTT] = None
        self.llm_agent: Optional[BaseAgent] = None
        self.tts: Optional[BaseTTS] = None
        self.is_initialized = False
        
        if config.enable_logging:
            logging.basicConfig(level=logging.INFO)
            self.logger = logging.getLogger(__name__)
        else:
            self.logger = logging.getLogger(__name__)
            self.logger.setLevel(logging.CRITICAL)
    
    async def initialize(self) -> None:
        try:
            self.logger.info("Initializing Audio Support Pipeline...")
            
            # These were commented out in the skeleton!
            self.logger.info("Initializing STT service...")
            self.stt = STTService(self.config.stt_config)
            await self.stt.initialize()
            
            self.logger.info("Initializing LLM agent...")
            self.llm_agent = CustomerSupportAgent(self.config.llm_config)
            await self.llm_agent.initialize()
            
            self.logger.info("Initializing TTS service...")
            self.tts = TTSService(self.config.tts_config)
            await self.tts.initialize()
            
            self.is_initialized = True
            
            if not all([self.stt.is_ready(), self.llm_agent.is_initialized, self.tts.is_ready()]):
                self.is_initialized = False
                raise RuntimeError("Some pipeline components failed to initialize")
            
            self.logger.info("Pipeline initialized successfully!")
            
        except Exception as e:
            self.logger.error(f"Pipeline initialization failed: {str(e)}")
            await self.cleanup()
            raise
    
    async def process_audio(self, audio_bytes: bytes, **kwargs) -> bytes:
        if not self.is_initialized:
            raise RuntimeError("Pipeline not initialized. Call initialize() first.")
        
        try:
            self.logger.info("Converting speech to text...")
            stt_result = await self.stt.transcribe(audio_bytes, **kwargs)
            text_input = stt_result.get("text", "")
            language = stt_result.get("language", "en")
            
            # Pass detected language downstream
            kwargs["language"] = language
            
            if not text_input:
                self.logger.warning("Empty transcription received.")
                return await self.tts.synthesize("I could not hear you clearly. Could you please repeat that?", **kwargs)
                
            self.logger.info(f"Transcribed text: {text_input} (Language: {language})")
            
            self.logger.info("Processing query with LLM agent...")
            agent_response = await self.llm_agent.process_query(text_input, **kwargs)
            
            self.logger.info(f"Agent response: {agent_response}")
            
            # Extract emotion
            import re
            emotion_match = re.search(r'\[(.*?)\]', agent_response)
            if emotion_match:
                emotion = emotion_match.group(1).lower()
                agent_response = re.sub(r'\[(.*?)\]', '', agent_response).strip()
                kwargs['emotion'] = emotion
                self.logger.info(f"Detected emotion: {emotion}")
            
            self.logger.info("Converting response to speech...")
            response_audio = await self.tts.synthesize(agent_response, **kwargs)
            
            # Log to Analytics DB
            try:
                import sqlite3
                from datetime import datetime
                conn = sqlite3.connect('analytics.db')
                c = conn.cursor()
                c.execute(
                    "INSERT INTO conversations (timestamp, language, query_text, response_length, emotion, processing_time_ms) VALUES (?, ?, ?, ?, ?, ?)",
                    (datetime.now().isoformat(), language, text_input, len(agent_response), kwargs.get('emotion', 'neutral'), 0)
                )
                conn.commit()
                conn.close()
            except Exception as db_err:
                self.logger.error(f"Analytics log failed: {db_err}")
            
            self.logger.info("Audio response generated successfully")
            return response_audio
            
        except Exception as e:
            self.logger.error(f"Pipeline processing failed: {str(e)}")
            try:
                return await self.tts.synthesize("I'm sorry, I encountered a system error.")
            except:
                raise
    
    async def process_text(self, text_input: str, **kwargs) -> Tuple[str, bytes]:
        if not self.is_initialized:
            raise RuntimeError("Pipeline not initialized.")
        
        try:
            self.logger.info(f"Processing text query: {text_input}")
            agent_response = await self.llm_agent.process_query(text_input, **kwargs)
            
            # Extract emotion
            import re
            emotion_match = re.search(r'\[(.*?)\]', agent_response)
            if emotion_match:
                emotion = emotion_match.group(1).lower()
                agent_response = re.sub(r'\[(.*?)\]', '', agent_response).strip()
                kwargs['emotion'] = emotion
                self.logger.info(f"Detected emotion: {emotion}")
            
            response_audio = await self.tts.synthesize(agent_response, **kwargs)
            
            # Log to Analytics DB
            try:
                import sqlite3
                from datetime import datetime
                conn = sqlite3.connect('analytics.db')
                c = conn.cursor()
                c.execute(
                    "INSERT INTO conversations (timestamp, language, query_text, response_length, emotion, processing_time_ms) VALUES (?, ?, ?, ?, ?, ?)",
                    (datetime.now().isoformat(), kwargs.get('language', 'en'), text_input, len(agent_response), kwargs.get('emotion', 'neutral'), 0)
                )
                conn.commit()
                conn.close()
            except Exception as db_err:
                self.logger.error(f"Analytics log failed: {db_err}")
                
            return agent_response, response_audio
            
        except Exception as e:
            self.logger.error(f"Text processing failed: {str(e)}")
            raise
    
    async def health_check(self) -> Dict[str, bool]:
        return {
            "pipeline_initialized": self.is_initialized,
            "stt_ready": self.stt.is_ready() if self.stt else False,
            "llm_ready": self.llm_agent.is_initialized if self.llm_agent else False,
            "tts_ready": self.tts.is_ready() if self.tts else False,
        }
    
    async def cleanup(self) -> None:
        self.logger.info("Cleaning up pipeline resources...")
        try:
            if self.stt:
                await self.stt.cleanup()
            if self.llm_agent:
                await self.llm_agent.cleanup()
            if self.tts:
                await self.tts.cleanup()
                
            self.stt = None
            self.llm_agent = None
            self.tts = None
            self.is_initialized = False
            
            self.logger.info("Pipeline cleanup completed")
        except Exception as e:
            self.logger.error(f"Cleanup failed: {str(e)}")
            raise

async def create_pipeline(
    stt_config: Dict[str, Any],
    llm_config: Dict[str, Any],
    tts_config: Dict[str, Any],
    enable_logging: bool = True
) -> AudioSupportPipeline:
    config = PipelineConfig(
        stt_config=stt_config,
        llm_config=llm_config,
        tts_config=tts_config,
        enable_logging=enable_logging
    )
    
    pipeline = AudioSupportPipeline(config)
    await pipeline.initialize()
    
    return pipeline