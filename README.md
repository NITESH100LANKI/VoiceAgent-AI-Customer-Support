# Agentic Voice Assistant

An advanced, modular audio-based customer support agent leveraging Large Language Models (LLMs), Retrieval-Augmented Generation (RAG), Speech-to-Text (STT), and Text-to-Speech (TTS).

## Features

- **Full-Duplex Real-Time Voice Streaming:** WebSockets interface for live continuous conversation.
- **Advanced RAG Capabilities:** Upload PDFs via Streamlit, stored in ChromaDB, to act as a source of truth for the Agent.
- **Multilingual Autodetection:** Whisper integration automatically detects the user's language and responds via the LLM in the same language, paired with an appropriate Edge-TTS localized voice.
- **Emotion-Aware Voice Generation:** The LLM generates emotion tags (`[happy]`, `[empathetic]`, `[sad]`, `[angry]`) which dynamically alter the TTS prosody (pitch and speed) for an expressive conversation.
- **LangGraph Memory:** Sustained session states and conversation history management.
- **Noise Reduction:** Backend native noise suppression via `noisereduce` for clear microphone inputs.
- **Analytics Dashboard:** Integrated SQLite database tracking conversation metrics, languages, and emotional distributions.
- **Modern UI:** Premium dark-themed UI built with Streamlit, gated by a secure authentication wrapper.

## Architecture

1. **Frontend:** Streamlit with custom HTML/JS WebSocket clients for cross-platform audio streaming.
2. **Backend:** FastAPI managing REST endpoints and WebSocket communication.
3. **STT:** OpenAI Whisper (Local Inference).
4. **LLM:** Google Gemini 2.5 Flash via LangChain ReAct framework.
5. **RAG:** PyPDFLoader and ChromaDB for vector retrieval.
6. **TTS:** Microsoft Edge TTS for neural, zero-cost voice synthesis.

## Quickstart

### Prerequisites
- Python 3.10+
- FFmpeg (must be installed on your system)
- A `.env` file containing your `GEMINI_API_KEY`

### Local Installation
```bash
pip install -r requirements.txt
```

### Running the System
Start both the backend and frontend:
```bash
# Terminal 1: Backend
python -m uvicorn src.api.server:app --host 0.0.0.0 --port 8000

# Terminal 2: Frontend
streamlit run streamlit_app.py
```
Log in using the password: `admin`.

### Docker
```bash
docker-compose up --build
```
Access the application at `http://localhost:8501`.

## Deployment

This application can be deployed to Render or Streamlit Cloud. Note that the backend (FastAPI) and frontend (Streamlit) must be deployed as separate services if using Streamlit Cloud.
For single-server deployment (e.g., a VPS or Render Docker environment), use the provided `Dockerfile`.