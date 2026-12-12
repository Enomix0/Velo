FROM python:3.12-slim

# Install system ffmpeg for fast video/audio merging & downscaling
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Hugging Face Spaces runs containers as non-root UID 1000
RUN useradd -m -u 1000 user
WORKDIR /app

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY --chown=user:user backend /app/backend
COPY --chown=user:user frontend /app/frontend
RUN mkdir -p /app/downloads && chown -R user:user /app

USER user
ENV HOME=/home/user \
    PORT=7860

EXPOSE 7860

CMD ["sh", "-c", "uvicorn main:app --app-dir /app/backend --host 0.0.0.0 --port ${PORT:-7860}"]
