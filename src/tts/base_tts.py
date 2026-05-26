from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
import io
import logging

logger = logging.getLogger(__name__)

class BaseTTS(ABC):
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.is_initialized = False
    
    @abstractmethod
    async def initialize(self) -> None: pass
    @abstractmethod
    async def synthesize(self, text: str, **kwargs) -> bytes: pass
    @abstractmethod
    async def synthesize_stream(self, text: str, **kwargs) -> io.BytesIO: pass
    @abstractmethod
    async def cleanup(self) -> None: pass
    def is_ready(self) -> bool: return self.is_initialized

class TTSService(BaseTTS):
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.client = None
    
    async def initialize(self) -> None:
        try:
            self.voice = self.config.get("voice", "en-US-AriaNeural")
            self.is_initialized = True
        except Exception as e:
            raise RuntimeError(f"Failed to initialize TTS: {str(e)}")
    
    async def synthesize(self, text: str, **kwargs) -> bytes:
        if not self.is_ready(): raise RuntimeError("TTS not initialized")
        if not text or not text.strip(): return b""
            
        try:
            import edge_tts
            # Auto-voice selection based on language code
            language = kwargs.get("language", "en")
            voice = kwargs.get("voice") or self.voice
            
            # Simple voice mapping for common languages if default is English and no manual override
            if not kwargs.get("voice"):
                voice_map = {
                    "es": "es-ES-AlvaroNeural",
                    "fr": "fr-FR-DeniseNeural",
                    "de": "de-DE-KillianNeural",
                    "it": "it-IT-DiegoNeural",
                    "ja": "ja-JP-NanamiNeural",
                    "zh": "zh-CN-XiaoxiaoNeural"
                }
                if language in voice_map and self.voice.startswith("en-"):
                    voice = voice_map[language]
                
            # Emotion tuning
            emotion = kwargs.get("emotion", "neutral")
            rate = "+0%"
            pitch = "+0Hz"
            
            if emotion == "happy":
                rate = "+10%"
                pitch = "+10Hz"
            elif emotion in ["apologetic", "empathetic", "sad"]:
                rate = "-10%"
                pitch = "-5Hz"
            elif emotion == "angry":
                rate = "+15%"
                pitch = "-10Hz"
            
            communicate = edge_tts.Communicate(text.strip(), voice, rate=rate, pitch=pitch)
            audio_bytes = b""
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_bytes += chunk["data"]
            return audio_bytes
        except Exception as e:
            raise RuntimeError(f"Synthesis failed: {str(e)}")
    
    async def synthesize_stream(self, text: str, **kwargs) -> io.BytesIO:
        audio_data = await self.synthesize(text, **kwargs)
        audio_buffer = io.BytesIO()
        audio_buffer.write(audio_data)
        audio_buffer.seek(0)
        return audio_buffer
    
    async def cleanup(self) -> None:
        self.client = None
        self.is_initialized = False
    
    async def get_available_voices(self) -> List[Dict[str, Any]]:
        return []