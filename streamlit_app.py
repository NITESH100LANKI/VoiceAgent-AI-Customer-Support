"""
Streamlit UI for Audio Customer Support Agent
Modern Light SaaS Dashboard - v2.0
"""

import streamlit as st
import requests
import time
import io
import os
from typing import Dict, Any, Optional
from datetime import datetime
import streamlit.components.v1 as components

# ─── Configuration ─────────────────────────────────────────────────────────────
DEFAULT_SERVER_URL = "http://localhost:8000"
AUDIO_SAMPLE_RATE  = 16000
AUDIO_CHANNELS     = 1
APP_VERSION        = "2.0.0"

# ─── Light SaaS CSS ────────────────────────────────────────────────────────────
LIGHT_THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* ── Global Reset ── */
html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
}

/* ── App Background ── */
.stApp {
    background-color: #f5f7fa !important;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: #ffffff !important;
    border-right: 1px solid #e8ecf0 !important;
    box-shadow: 2px 0 8px rgba(0,0,0,0.04) !important;
}
[data-testid="stSidebar"] .stMarkdown h1,
[data-testid="stSidebar"] .stMarkdown h2,
[data-testid="stSidebar"] .stMarkdown h3 {
    color: #1a1f2e !important;
    font-weight: 600 !important;
}
[data-testid="stSidebar"] .stSelectbox label,
[data-testid="stSidebar"] .stTextInput label,
[data-testid="stSidebar"] .stFileUploader label {
    color: #374151 !important;
    font-weight: 500 !important;
    font-size: 13px !important;
}

/* ── Main Content Area ── */
.main .block-container {
    background-color: #f5f7fa !important;
    padding: 1.5rem 2rem 2rem 2rem !important;
    max-width: 1400px !important;
}

/* ── Header Banner ── */
.app-header {
    background: linear-gradient(135deg, #3B82F6 0%, #6366F1 100%);
    border-radius: 16px;
    padding: 28px 36px;
    margin-bottom: 24px;
    color: white;
    display: flex;
    align-items: center;
    gap: 20px;
    box-shadow: 0 4px 20px rgba(99, 102, 241, 0.25);
}
.app-header h1 {
    font-size: 26px !important;
    font-weight: 700 !important;
    margin: 0 !important;
    color: white !important;
}
.app-header p {
    font-size: 14px !important;
    opacity: 0.85 !important;
    margin: 4px 0 0 0 !important;
    color: white !important;
}
.header-badge {
    background: rgba(255,255,255,0.2);
    border-radius: 20px;
    padding: 4px 12px;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.5px;
}

/* ── Card Containers ── */
.card {
    background: #ffffff;
    border-radius: 12px;
    padding: 20px 24px;
    border: 1px solid #e8ecf0;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
    margin-bottom: 16px;
    transition: box-shadow 0.2s ease;
}
.card:hover {
    box-shadow: 0 4px 12px rgba(0,0,0,0.10);
}

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {
    background: #ffffff;
    border-radius: 10px;
    padding: 4px;
    border: 1px solid #e8ecf0;
    gap: 2px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.05);
}
.stTabs [data-baseweb="tab"] {
    background: transparent;
    border-radius: 8px;
    padding: 10px 18px;
    font-size: 13px;
    font-weight: 500;
    color: #6B7280;
    border: none;
    transition: all 0.2s ease;
}
.stTabs [data-baseweb="tab"]:hover {
    background: #f3f4f6;
    color: #374151;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #3B82F6, #6366F1) !important;
    color: white !important;
    font-weight: 600 !important;
    box-shadow: 0 2px 8px rgba(99, 102, 241, 0.35);
}
[data-baseweb="tab-panel"] {
    background: transparent !important;
    padding-top: 20px !important;
}

/* ── Primary Buttons ── */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #3B82F6, #6366F1) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 10px 22px !important;
    font-weight: 600 !important;
    font-size: 14px !important;
    letter-spacing: 0.3px !important;
    transition: all 0.2s ease !important;
    box-shadow: 0 2px 8px rgba(99, 102, 241, 0.30) !important;
}
.stButton > button[kind="primary"]:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 4px 14px rgba(99, 102, 241, 0.40) !important;
}
.stButton > button[kind="primary"]:active {
    transform: translateY(0px) !important;
}

/* ── Secondary Buttons ── */
.stButton > button[kind="secondary"] {
    background: #ffffff !important;
    color: #374151 !important;
    border: 1.5px solid #d1d5db !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
    transition: all 0.2s ease !important;
}
.stButton > button[kind="secondary"]:hover {
    background: #f9fafb !important;
    border-color: #6366F1 !important;
    color: #6366F1 !important;
}

/* ── Text Inputs ── */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea {
    background: #ffffff !important;
    border: 1.5px solid #e5e7eb !important;
    border-radius: 8px !important;
    color: #1a1f2e !important;
    font-size: 14px !important;
    padding: 10px 14px !important;
    transition: border-color 0.2s ease !important;
}
.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
    border-color: #6366F1 !important;
    box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.12) !important;
    outline: none !important;
}

/* ── Select Boxes ── */
.stSelectbox > div > div {
    background: #ffffff !important;
    border: 1.5px solid #e5e7eb !important;
    border-radius: 8px !important;
    color: #1a1f2e !important;
}

/* ── Metric Cards ── */
div[data-testid="stMetric"] {
    background: #ffffff !important;
    border: 1px solid #e8ecf0 !important;
    border-radius: 12px !important;
    padding: 18px 20px !important;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06) !important;
    transition: box-shadow 0.2s ease !important;
}
div[data-testid="stMetric"]:hover {
    box-shadow: 0 4px 12px rgba(0,0,0,0.10) !important;
}
div[data-testid="stMetricLabel"] {
    color: #6B7280 !important;
    font-size: 13px !important;
    font-weight: 500 !important;
}
div[data-testid="stMetricValue"] {
    color: #1a1f2e !important;
    font-size: 24px !important;
    font-weight: 700 !important;
}

/* ── Headings ── */
h1, h2, h3 { color: #1a1f2e !important; font-weight: 700 !important; }
h1 { font-size: 22px !important; }
h2 { font-size: 18px !important; }
h3 { font-size: 15px !important; }
p, .stMarkdown p { color: #374151 !important; font-size: 14px !important; line-height: 1.6 !important; }

/* ── Info / Success / Warning / Error ── */
.stAlert {
    border-radius: 10px !important;
    border: none !important;
    font-size: 14px !important;
}

/* ── Dividers ── */
hr { border-color: #e8ecf0 !important; }

/* ── Dataframe ── */
.stDataFrame {
    border-radius: 10px !important;
    overflow: hidden !important;
    border: 1px solid #e8ecf0 !important;
}

/* ── File Uploader ── */
[data-testid="stFileUploader"] {
    background: #f9fafb !important;
    border: 2px dashed #d1d5db !important;
    border-radius: 10px !important;
    padding: 12px !important;
    transition: border-color 0.2s ease !important;
}
[data-testid="stFileUploader"]:hover {
    border-color: #6366F1 !important;
}

/* ── Chat messages ── */
.user-bubble {
    background: linear-gradient(135deg, #3B82F6, #6366F1);
    color: white;
    border-radius: 18px 18px 4px 18px;
    padding: 12px 18px;
    margin: 8px 0 4px auto;
    max-width: 75%;
    font-size: 14px;
    line-height: 1.5;
    box-shadow: 0 2px 8px rgba(99, 102, 241, 0.25);
}
.agent-bubble {
    background: #ffffff;
    color: #1a1f2e;
    border-radius: 18px 18px 18px 4px;
    padding: 12px 18px;
    margin: 4px auto 8px 0;
    max-width: 75%;
    font-size: 14px;
    line-height: 1.5;
    border: 1px solid #e8ecf0;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}
.chat-meta {
    font-size: 11px;
    color: #9CA3AF;
    margin: 2px 6px;
}

/* ── Status badges ── */
.badge-online {
    display: inline-block;
    background: #dcfce7;
    color: #166534;
    border-radius: 20px;
    padding: 3px 10px;
    font-size: 12px;
    font-weight: 600;
}
.badge-offline {
    display: inline-block;
    background: #fee2e2;
    color: #991b1b;
    border-radius: 20px;
    padding: 3px 10px;
    font-size: 12px;
    font-weight: 600;
}

/* ── Footer ── */
.footer {
    text-align: center;
    padding: 20px;
    color: #9CA3AF;
    font-size: 12px;
    border-top: 1px solid #e8ecf0;
    margin-top: 40px;
}

/* ── Spinner ── */
.stSpinner > div {
    border-top-color: #6366F1 !important;
}

/* ── Code blocks ── */
code {
    background: #f3f4f6 !important;
    color: #6366F1 !important;
    border-radius: 4px !important;
    padding: 2px 6px !important;
    font-size: 13px !important;
}
pre code {
    background: #f3f4f6 !important;
    color: #1a1f2e !important;
}

/* ── Sidebar toggle ── */
[data-testid="collapsedControl"] {
    color: #374151 !important;
}

/* ── Audio player ── */
audio {
    width: 100% !important;
    border-radius: 8px !important;
}
</style>
"""

# ─── Session State Init ────────────────────────────────────────────────────────
def init_session_state():
    if "server_url" not in st.session_state:
        st.session_state.server_url = DEFAULT_SERVER_URL
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "server_status" not in st.session_state:
        st.session_state.server_status = "Unknown"
    if "audio_data" not in st.session_state:
        st.session_state.audio_data = None

# ─── API Helpers ───────────────────────────────────────────────────────────────
def check_server_status(server_url: str) -> Dict[str, Any]:
    try:
        r = requests.get(f"{server_url}/", timeout=5)
        root_info = r.json() if r.status_code == 200 else {"status": "error"}
        h = requests.get(f"{server_url}/health", timeout=5)
        health_info = h.json() if h.status_code == 200 else {"status": "unhealthy", "message": "Health check failed"}
        return {"server_running": True, "root_info": root_info, "health_info": health_info}
    except Exception as e:
        return {"server_running": False, "error": str(e)}

def send_text_message(server_url: str, text: str, parameters: Dict[str, Any] = None) -> Dict[str, Any]:
    try:
        payload = {"text": text, "parameters": parameters or {}}
        r = requests.post(f"{server_url}/chat/text", json=payload,
                          headers={"Content-Type": "application/json"}, timeout=30)
        if r.status_code == 200:
            return {"success": True, "data": r.json()}
        return {"success": False, "error": f"HTTP {r.status_code}: {r.text}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def send_audio_message(server_url: str, audio_data: bytes, voice: str = None) -> Dict[str, Any]:
    try:
        files = {"audio": ("audio.wav", audio_data, "audio/wav")}
        data = {}
        if voice:
            data["voice"] = voice
        r = requests.post(f"{server_url}/chat/audio", files=files, data=data, timeout=60)
        if r.status_code == 200:
            return {"success": True, "audio_data": r.content,
                    "content_type": r.headers.get("content-type", "audio/mpeg")}
        return {"success": False, "error": f"HTTP {r.status_code}: {r.text}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def create_audio_player(audio_data: bytes, label: str = "Agent Response"):
    if audio_data:
        st.audio(audio_data, format="audio/mpeg")
        st.download_button(
            label=f"⬇️ Download {label}",
            data=audio_data,
            file_name=f"{label.lower().replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp3",
            mime="audio/mpeg"
        )

# ─── Main App ──────────────────────────────────────────────────────────────────
def main():
    st.set_page_config(
        page_title="VoiceAgent — AI Customer Support",
        page_icon="🎧",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # Inject CSS
    st.markdown(LIGHT_THEME_CSS, unsafe_allow_html=True)
    init_session_state()

    # ── Header ──────────────────────────────────────────────────────────────────
    st.markdown(f"""
    <div class="app-header">
        <div style="font-size:48px;line-height:1;">🎧</div>
        <div>
            <h1>VoiceAgent — AI Customer Support</h1>
            <p>Powered by Gemini 2.5 Flash · Whisper STT · Edge TTS · ChromaDB RAG</p>
        </div>
        <div style="margin-left:auto;">
            <span class="header-badge">v{APP_VERSION}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Sidebar ──────────────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("### ⚙️ Configuration")

        server_url = st.text_input(
            "Backend API URL",
            value=st.session_state.server_url,
            help="FastAPI server address"
        )
        st.session_state.server_url = server_url

        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("🔍 Check", use_container_width=True):
                with st.spinner("Checking…"):
                    status = check_server_status(server_url)
                    st.session_state.server_status = status

        # Quick status badge
        if st.session_state.server_status != "Unknown":
            s = st.session_state.server_status
            if isinstance(s, dict) and s.get("server_running"):
                h = s.get("health_info", {})
                badge = "online" if h.get("status") == "healthy" else "offline"
                label = "All systems go" if badge == "online" else h.get("message", "Degraded")
                st.markdown(f'<span class="badge-{badge}">● {label}</span>', unsafe_allow_html=True)
            else:
                st.markdown('<span class="badge-offline">● Backend offline</span>', unsafe_allow_html=True)

        st.divider()
        st.markdown("### 🔊 Voice Settings")
        selected_voice = st.selectbox(
            "TTS Voice",
            options=[
                "Auto (Language-Matched)",
                "en-US-AriaNeural",
                "en-US-GuyNeural",
                "en-GB-SoniaNeural",
                "es-ES-AlvaroNeural",
                "fr-FR-DeniseNeural",
                "de-DE-KillianNeural",
                "ja-JP-NanamiNeural",
            ],
            help="Override the auto-selected voice"
        )
        if selected_voice != "Auto (Language-Matched)":
            st.session_state.voice = selected_voice
        elif "voice" in st.session_state:
            del st.session_state.voice

        st.divider()
        st.markdown("### 📚 Knowledge Base (RAG)")
        pdf_file = st.file_uploader("Upload PDF to Knowledge Base", type=["pdf"])
        if pdf_file is not None:
            if st.button("📤 Ingest PDF", use_container_width=True):
                with st.spinner("Ingesting into ChromaDB…"):
                    try:
                        files = {"file": (pdf_file.name, pdf_file.getvalue(), "application/pdf")}
                        r = requests.post(f"{server_url}/upload/pdf", files=files, timeout=60)
                        if r.status_code == 200:
                            st.success(f"✅ Ingested **{pdf_file.name}**")
                        else:
                            st.error(f"Failed: {r.text}")
                    except Exception as e:
                        st.error(f"Upload error: {e}")

        st.divider()
        st.markdown(f"""
        <div style="font-size:11px;color:#9CA3AF;padding-top:8px;">
        🤖 <b>VoiceAgent</b> v{APP_VERSION}<br>
        FastAPI · Streamlit · LangChain
        </div>
        """, unsafe_allow_html=True)

    # ── Tabs ─────────────────────────────────────────────────────────────────────
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "💬 Text Chat",
        "🎤 Audio Chat",
        "🎙️ Live Stream",
        "📊 Health Monitor",
        "📖 Docs",
        "📈 Analytics",
    ])

    # ── Tab 1 — Text Chat ────────────────────────────────────────────────────────
    with tab1:
        st.markdown("#### 💬 Text Chat")
        st.caption("Have a conversation with the AI support agent via text.")

        # Message input
        with st.container():
            user_message = st.text_input(
                "Your message",
                placeholder="e.g. What is your return policy?",
                key="text_input",
                label_visibility="collapsed"
            )
            c1, c2 = st.columns([1, 5])
            with c1:
                send_btn = st.button("Send ➤", type="primary", key="send_text_btn", use_container_width=True)
            with c2:
                if st.button("🗑️ Clear History", key="clear_hist"):
                    st.session_state.chat_history = []
                    st.rerun()

        if send_btn and user_message:
            with st.spinner("Agent is thinking…"):
                params = {}
                if "voice" in st.session_state:
                    params["voice"] = st.session_state.voice
                result = send_text_message(server_url, user_message, parameters=params)
            timestamp = datetime.now().strftime("%H:%M:%S")
            st.session_state.chat_history.append({
                "timestamp": timestamp, "user": user_message, "result": result
            })

        # Chat display
        if st.session_state.chat_history:
            st.divider()
            for chat in reversed(st.session_state.chat_history[-15:]):
                # User bubble
                st.markdown(f"""
                <div style="display:flex;justify-content:flex-end;margin:8px 0 2px 0;">
                    <div class="user-bubble">{chat['user']}</div>
                </div>
                <div style="text-align:right;" class="chat-meta">{chat['timestamp']}</div>
                """, unsafe_allow_html=True)

                # Agent bubble
                if chat["result"]["success"]:
                    resp = chat["result"]["data"]
                    agent_text = resp.get("response_text", "No response")
                    proc_time  = resp.get("processing_time_ms", "")
                    st.markdown(f"""
                    <div style="display:flex;justify-content:flex-start;margin:8px 0 2px 0;">
                        <div class="agent-bubble">🤖 {agent_text}</div>
                    </div>
                    <div class="chat-meta">{f'⚡ {proc_time}ms' if proc_time else ''}</div>
                    """, unsafe_allow_html=True)

                    # Play audio if available
                    if resp.get("audio_available") and resp.get("audio_data"):
                        import base64
                        audio_b64 = resp["audio_data"]
                        st.audio(base64.b64decode(audio_b64), format="audio/mpeg")
                else:
                    st.error(f"❌ {chat['result']['error']}")
        else:
            st.markdown("""
            <div style="text-align:center;padding:60px 20px;color:#9CA3AF;">
                <div style="font-size:48px;margin-bottom:16px;">💬</div>
                <p style="font-size:16px;font-weight:500;color:#6B7280;">Start the conversation</p>
                <p style="font-size:13px;">Ask about returns, shipping, orders, warranties and more.</p>
            </div>
            """, unsafe_allow_html=True)

    # ── Tab 2 — Audio Chat ───────────────────────────────────────────────────────
    with tab2:
        st.markdown("#### 🎤 Audio Chat")
        st.caption("Record your voice or upload an audio file and get a spoken response.")

        col_in, col_out = st.columns(2, gap="large")

        with col_in:
            st.markdown("""
            <div class="card">
                <strong style="font-size:15px;">🎙️ Audio Input</strong>
            </div>
            """, unsafe_allow_html=True)

            audio_val = st.audio_input("Record your message")
            if audio_val:
                st.session_state.audio_data = audio_val.getvalue()
                st.success("✅ Recording captured!")

            st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
            st.caption("— or upload a file —")
            uploaded = st.file_uploader(
                "Upload audio file", type=["wav", "mp3", "ogg", "flac"],
                label_visibility="collapsed"
            )
            if uploaded:
                st.session_state.audio_data = uploaded.read()
                st.audio(st.session_state.audio_data)
                st.success(f"✅ Loaded: **{uploaded.name}**")

        with col_out:
            st.markdown("""
            <div class="card">
                <strong style="font-size:15px;">🔊 Agent Response</strong>
            </div>
            """, unsafe_allow_html=True)

            if st.session_state.audio_data:
                if st.button("🚀 Send to Agent", type="primary", key="send_audio_btn", use_container_width=True):
                    with st.spinner("Transcribing → Thinking → Synthesising…"):
                        voice_param = st.session_state.get("voice")
                        result = send_audio_message(server_url, st.session_state.audio_data, voice=voice_param)

                    if result["success"]:
                        st.success("✅ Response ready!")
                        st.markdown("**🤖 Agent audio reply:**")
                        create_audio_player(result["audio_data"], "Agent Response")
                    else:
                        st.error(f"❌ {result['error']}")
            else:
                st.markdown("""
                <div style="text-align:center;padding:40px 20px;color:#9CA3AF;">
                    <div style="font-size:36px;margin-bottom:12px;">🎙️</div>
                    <p style="color:#6B7280;font-size:13px;">Record or upload audio to get started.</p>
                </div>
                """, unsafe_allow_html=True)

    # ── Tab 3 — Live Stream ──────────────────────────────────────────────────────
    with tab3:
        st.markdown("#### 🎙️ Live WebSocket Stream")
        st.caption("Real-time bidirectional voice conversation via WebSocket.")

        ws_url = server_url.replace("http://", "ws://").replace("https://", "wss://") + "/ws/audio"

        websocket_html = f"""
        <div style="font-family:'Inter',sans-serif;background:#ffffff;border:1px solid #e8ecf0;
                    border-radius:14px;padding:28px 32px;text-align:center;max-width:560px;margin:0 auto;
                    box-shadow:0 2px 12px rgba(0,0,0,0.08);">
            <div style="font-size:40px;margin-bottom:12px;">🎙️</div>
            <h3 style="margin:0 0 4px;font-size:17px;color:#1a1f2e;font-weight:700;">Live Audio Connection</h3>
            <p style="color:#6B7280;font-size:13px;margin:0 0 20px;">Streams 5-second audio chunks to the AI agent in real time.</p>

            <div style="display:flex;gap:12px;justify-content:center;margin-bottom:16px;">
                <button id="startBtn" onclick="startSession()" style="
                    padding:11px 26px;font-size:14px;font-weight:600;cursor:pointer;
                    background:linear-gradient(135deg,#3B82F6,#6366F1);color:white;
                    border:none;border-radius:8px;
                    box-shadow:0 2px 8px rgba(99,102,241,0.35);transition:all 0.2s;">
                    ▶ Connect & Start
                </button>
                <button id="stopBtn" onclick="stopSession()" disabled style="
                    padding:11px 26px;font-size:14px;font-weight:600;cursor:pointer;
                    background:#ffffff;color:#6B7280;border:1.5px solid #d1d5db;
                    border-radius:8px;transition:all 0.2s;">
                    ■ Stop
                </button>
            </div>

            <div id="statusWrap" style="display:inline-flex;align-items:center;gap:8px;
                    background:#f3f4f6;border-radius:20px;padding:6px 16px;">
                <span id="statusDot" style="width:8px;height:8px;border-radius:50%;background:#d1d5db;display:inline-block;"></span>
                <span id="status" style="font-size:13px;color:#6B7280;font-weight:500;">Disconnected</span>
            </div>
        </div>

        <script>
            let socket, mediaRecorder;

            function setStatus(msg, connected) {{
                document.getElementById('status').innerText = msg;
                document.getElementById('statusDot').style.background = connected ? '#10B981' : '#d1d5db';
            }}

            async function startSession() {{
                try {{
                    const stream = await navigator.mediaDevices.getUserMedia({{ audio: true }});
                    socket = new WebSocket("{ws_url}");

                    socket.onopen = () => {{
                        setStatus('Connected & Recording', true);
                        document.getElementById('startBtn').disabled = true;
                        document.getElementById('stopBtn').disabled = false;
                        document.getElementById('stopBtn').style.borderColor = '#ef4444';
                        document.getElementById('stopBtn').style.color = '#ef4444';

                        mediaRecorder = new MediaRecorder(stream);
                        mediaRecorder.ondataavailable = e => {{
                            if (e.data.size > 0 && socket.readyState === WebSocket.OPEN)
                                socket.send(e.data);
                        }};
                        mediaRecorder.start(5000);
                    }};

                    socket.onmessage = async (event) => {{
                        const blob = new Blob([event.data], {{ type: 'audio/mpeg' }});
                        const url  = URL.createObjectURL(blob);
                        new Audio(url).play();
                    }};

                    socket.onclose = () => {{ setStatus('Disconnected', false); stopSession(); }};
                    socket.onerror = (e) => {{ setStatus('Connection error', false); }};
                }} catch(err) {{
                    alert('Microphone access error: ' + err);
                }}
            }}

            function stopSession() {{
                if (mediaRecorder && mediaRecorder.state !== 'inactive') {{
                    mediaRecorder.stop();
                    mediaRecorder.stream.getTracks().forEach(t => t.stop());
                }}
                if (socket && socket.readyState === WebSocket.OPEN) socket.close();
                document.getElementById('startBtn').disabled = false;
                document.getElementById('stopBtn').disabled = true;
                document.getElementById('stopBtn').style.borderColor = '#d1d5db';
                document.getElementById('stopBtn').style.color = '#6B7280';
                setStatus('Disconnected', false);
            }}
        </script>
        """
        components.html(websocket_html, height=280)

    # ── Tab 4 — Health Monitor ───────────────────────────────────────────────────
    with tab4:
        st.markdown("#### 📊 Health Monitor")
        st.caption("Live status of all pipeline components.")

        auto_refresh = st.checkbox("🔄 Auto-refresh (every 10 s)", value=False)

        if st.button("🔄 Refresh Now", key="health_refresh") or auto_refresh:
            with st.spinner("Checking backend health…"):
                fresh = check_server_status(server_url)
                st.session_state.server_status = fresh

        if st.session_state.server_status != "Unknown":
            s = st.session_state.server_status

            if isinstance(s, dict) and s.get("server_running"):
                root_info   = s.get("root_info", {})
                health_info = s.get("health_info", {})
                health_components = health_info.get("components", {})

                # KPI row
                k1, k2, k3 = st.columns(3)
                k1.metric("Server Status", "🟢 Running")
                k2.metric("API Version", root_info.get("version", "—"))
                k3.metric("Last Check", datetime.now().strftime("%H:%M:%S"))

                st.divider()
                st.markdown("**Component Health**")

                if health_components:
                    cols = st.columns(len(health_components))
                    for idx, (comp, healthy) in enumerate(health_components.items()):
                        with cols[idx]:
                            icon = "✅" if healthy else "❌"
                            st.metric(comp.upper(), f"{icon} {'Ready' if healthy else 'Unavailable'}")
                else:
                    overall = health_info.get("status", "unknown")
                    icon = "✅" if overall == "healthy" else "⚠️"
                    st.metric("Overall Status", f"{icon} {overall.title()}")

                if health_info.get("message"):
                    st.info(health_info["message"])

            else:
                st.error("❌ Backend server is not reachable")
                if s.get("error"):
                    st.code(s["error"])
                st.markdown("""
                **Troubleshooting checklist:**
                1. Run `python -m uvicorn src.api.server:app --port 8000`
                2. Ensure `.env` contains a valid `GEMINI_API_KEY`
                3. Check no firewall is blocking port 8000
                """)
        else:
            st.info("Press **Refresh Now** to check backend status.")

        if auto_refresh:
            time.sleep(1)
            st.rerun()

    # ── Tab 5 — Documentation ────────────────────────────────────────────────────
    with tab5:
        st.markdown("#### 📖 Documentation")

        c1, c2 = st.columns(2, gap="large")

        with c1:
            st.markdown("""
**🏗️ Pipeline Architecture**

```
Audio Input
    ↓
Whisper STT  (auto-detect language)
    ↓
Gemini 2.5 Flash LLM + ChromaDB RAG
    ↓
Edge TTS  (emotion-aware synthesis)
    ↓
Audio Output
```
""")
            st.markdown("""
**🚀 Quick Start**

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set your Gemini API key
echo "GEMINI_API_KEY=your_key" > .env

# 3. Start backend
python -m uvicorn src.api.server:app --port 8000

# 4. Start frontend
streamlit run streamlit_app.py
```
""")

        with c2:
            st.markdown("""
**🌐 API Endpoints**

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET | Server info |
| `/health` | GET | Component health |
| `/chat/text` | POST | Text conversation |
| `/chat/audio` | POST | Full audio pipeline |
| `/upload/pdf` | POST | Ingest PDF to RAG |
| `/ws/audio` | WS | Live stream |
""")
            st.markdown("""
**🔑 Environment Variables**

| Variable | Required | Description |
|---|---|---|
| `GEMINI_API_KEY` | ✅ Yes | Google Gemini API key |
| `WHISPER_MODEL` | Optional | `tiny`/`base`/`small` |
| `TTS_VOICE` | Optional | Edge-TTS voice name |
""")

        st.divider()
        st.markdown("""
**🛠️ Troubleshooting**

- **STT empty transcript** — Speak for at least 2 seconds. Whisper needs a WAV with audio content.
- **TTS synthesis fails** — Check internet connection (Edge-TTS streams from Microsoft).
- **RAG returns no results** — Upload a PDF via the sidebar Knowledge Base section first.
- **WebSocket disconnects** — Ensure the backend is running and port 8000 is open.
""")

    # ── Tab 6 — Analytics ────────────────────────────────────────────────────────
    with tab6:
        st.markdown("#### 📈 Conversation Analytics")
        st.caption("Insights from all conversations logged in the SQLite database.")

        try:
            import sqlite3
            import pandas as pd

            if not os.path.exists("analytics.db"):
                st.markdown("""
                <div style="text-align:center;padding:60px 20px;color:#9CA3AF;">
                    <div style="font-size:48px;margin-bottom:16px;">📭</div>
                    <p style="font-size:16px;font-weight:500;color:#6B7280;">No data yet</p>
                    <p style="font-size:13px;">Start chatting — every conversation is automatically logged.</p>
                </div>
                """, unsafe_allow_html=True)
            else:
                conn = sqlite3.connect("analytics.db")
                df = pd.read_sql_query(
                    "SELECT * FROM conversations ORDER BY timestamp DESC", conn
                )
                conn.close()

                if df.empty:
                    st.info("📭 No conversations recorded yet. Start chatting to see analytics!")
                else:
                    # KPI row
                    k1, k2, k3, k4 = st.columns(4)
                    k1.metric("Total Conversations", len(df))
                    k2.metric("Unique Languages", df["language"].nunique())
                    k3.metric("Avg Response Length", f"{int(df['response_length'].mean())} chars")
                    k4.metric("Most Common Emotion", df["emotion"].mode()[0] if not df.empty else "—")

                    st.divider()

                    col_chart, col_table = st.columns([1, 2], gap="large")

                    with col_chart:
                        st.markdown("**Emotion Distribution**")
                        emotion_counts = df["emotion"].value_counts().reset_index()
                        emotion_counts.columns = ["Emotion", "Count"]
                        st.bar_chart(emotion_counts.set_index("Emotion"))

                        st.markdown("**Language Breakdown**")
                        lang_counts = df["language"].value_counts().reset_index()
                        lang_counts.columns = ["Language", "Conversations"]
                        st.bar_chart(lang_counts.set_index("Language"))

                    with col_table:
                        st.markdown("**Recent Conversations**")
                        display_df = df[["timestamp", "language", "query_text", "response_length", "emotion"]].copy()
                        display_df.columns = ["Time", "Lang", "Query", "Resp. Len", "Emotion"]
                        st.dataframe(display_df, use_container_width=True, height=400)

        except Exception as e:
            st.error(f"Analytics error: {e}")

    # ── Footer ────────────────────────────────────────────────────────────────────
    st.markdown(f"""
    <div class="footer">
        🎧 <strong>VoiceAgent</strong> v{APP_VERSION} &nbsp;·&nbsp;
        Built with FastAPI, Streamlit, LangChain & Google Gemini &nbsp;·&nbsp;
        <a href="https://github.com/NITESH100LANKI/agentic-voice-assistant" target="_blank"
           style="color:#6366F1;text-decoration:none;">GitHub ↗</a>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()