from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
import asyncio
import logging
import tempfile
import os

logger = logging.getLogger(__name__)

class BaseSTT(ABC):
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.is_initialized = False
    
    @abstractmethod
    async def initialize(self) -> None: pass
    @abstractmethod
    async def transcribe(self, audio_bytes: bytes, **kwargs) -> Dict[str, Any]: pass
    @abstractmethod
    async def cleanup(self) -> None: pass
    def is_ready(self) -> bool: return self.is_initialized

class STTService(BaseSTT):
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.client = None
    
    async def initialize(self) -> None:
        try:
            logger.info("Initializing Whisper STT model...")
            import whisper
            model_name = self.config.get("model", "base")
            loop = asyncio.get_event_loop()
            self.client = await loop.run_in_executor(None, whisper.load_model, model_name)
            self.is_initialized = True
        except Exception as e:
            raise RuntimeError(f"Failed to initialize STT service: {str(e)}")
    
    async def transcribe(self, audio_bytes: bytes, **kwargs) -> Dict[str, Any]:
        if not self.is_ready() or not audio_bytes: return {"text": "", "language": "en"}
            
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                temp_file.write(audio_bytes)
                temp_path = temp_file.name
                
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, self.client.transcribe, temp_path)
            return {"text": result.get("text", "").strip(), "language": result.get("language", "en")}
        except Exception as e:
            logger.error(f"Error during transcription: {str(e)}")
            return {"text": "", "language": "en"}
        finally:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)
    
    async def cleanup(self) -> None:
        self.client = None
        self.is_initialized = False