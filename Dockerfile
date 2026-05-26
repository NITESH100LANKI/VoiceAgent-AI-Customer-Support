# Use official Python runtime as a parent image
FROM python:3.10-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=8000
ENV STREAMLIT_PORT=8501

# Install system dependencies (ffmpeg is required for audio processing)
RUN apt-get update && apt-get install -y \
    ffmpeg \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . .

# Expose ports for FastAPI and Streamlit
EXPOSE 8000
EXPOSE 8501

# Start script
RUN echo '#!/bin/bash\npython -m uvicorn src.api.server:app --host 0.0.0.0 --port 8000 &\npython -m streamlit run streamlit_app.py --server.port 8501 --server.address 0.0.0.0\nwait -n' > start.sh
RUN chmod +x start.sh

CMD ["./start.sh"]
