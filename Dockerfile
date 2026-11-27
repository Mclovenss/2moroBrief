# syntax=docker/dockerfile:1
FROM python:3.11-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PATH="/opt/venv/bin:/usr/local/node/bin:${PATH}" \
    FFMPEG_PATH="/usr/bin/ffmpeg" \
    KOKORO_PYTHON="/opt/venv/bin/python" \
    ALIGNMENT_PYTHON="/opt/venv/bin/python" \
    KOKORO_MODEL_DIR="/app/tools/kokoro/models" \
    TWOMOROBRIEF_DRAFT_DIR="/tmp/2morobrief_draft" \
    TWOMOROBRIEF_FINAL_DIR="/tmp/2morobrief_final" \
    TWOMOROBRIEF_SKIP_DOTENV="1"

WORKDIR /app

# 1. System packages + Node.js 22 LTS
RUN apt-get update -qq && \
    apt-get install -y -qq --no-install-recommends \
      ca-certificates \
      curl \
      espeak-ng \
      ffmpeg \
      fonts-dejavu-core \
      fonts-liberation \
      libsndfile1 \
      xz-utils && \
    curl -fsSL https://nodejs.org/dist/v22.14.0/node-v22.14.0-linux-x64.tar.xz \
      | tar -xJ -C /usr/local && \
    mv /usr/local/node-v22.14.0-linux-x64 /usr/local/node && \
    rm -rf /var/lib/apt/lists/*

# 2. Python production + pinned Kokoro v1.0 Heart + Wav2Vec2 alignment runtime
COPY requirements-production.txt requirements-kokoro.lock ./
RUN python -m venv /opt/venv && \
    /opt/venv/bin/pip install --upgrade pip && \
    /opt/venv/bin/pip install --index-url https://download.pytorch.org/whl/cpu \
      torch==2.6.0+cpu torchaudio==2.6.0+cpu && \
    /opt/venv/bin/pip install -r requirements-production.txt && \
    /opt/venv/bin/pip install \
      kokoro==0.9.4 \
      misaki==0.9.4 \
      espeakng-loader==0.2.4 \
      soundfile==0.14.0 \
      spacy==3.8.16 \
      transformers==4.49.0 \
      huggingface-hub==0.36.2 \
      rembg \
      onnxruntime && \
    /opt/venv/bin/pip install \
      https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl && \
    /opt/venv/bin/playwright install chromium --with-deps && \
    rm -rf /var/lib/apt/lists/*

# 3. Pre-cache Wav2Vec2 alignment weights so Cloud Run Jobs start fast
RUN /opt/venv/bin/python -c "import torchaudio; torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H.get_model()"

# 4. Install Remotion Node dependencies & pre-cache Chrome Headless Shell
COPY remotion/2morobrief-render/package.json remotion/2morobrief-render/package-lock.json ./remotion/2morobrief-render/
RUN cd /app/remotion/2morobrief-render && \
    npm ci && \
    npx remotion browser ensure

# 5. Copy pipeline source, verified cutout library, music, SFX, and playlists
COPY . /app

# 6. Download & SHA-256 verify pinned Kokoro v1.0 Heart assets
RUN /opt/venv/bin/python /app/scripts/setup_kokoro_models.py && \
    mkdir -p /tmp/2morobrief_draft /tmp/2morobrief_final

ENTRYPOINT ["/opt/venv/bin/python", "/app/scripts/cloud_run_entrypoint.py"]
