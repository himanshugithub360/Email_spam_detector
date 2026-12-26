# SpamFinder web app: FastAPI backend + landing page + scanner.
# Works on Hugging Face Spaces (Docker SDK), Render, Railway, Fly.io or any Docker host.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NLTK_DATA=/opt/nltk_data \
    SPAMFINDER_FEEDBACK=/tmp/spamfinder/feedback.jsonl

WORKDIR /app

COPY requirements-deploy.txt .
RUN pip install --no-cache-dir -r requirements-deploy.txt

# Bake the NLTK data into the image so the app never downloads at runtime.
RUN python -c "import nltk; [nltk.download(n, download_dir='/opt/nltk_data', quiet=True) for n in ('punkt', 'punkt_tab', 'stopwords')]"

COPY api.py analyzer.py scam_signals.py email_tools.py text_normalize.py feedback.py spam_utils.py \
     transformer_model.py url_reputation.py combiner.py sender_trust.py known_companies.py \
     model.pkl vectorizer.pkl metrics.json spam_terms.json ./
COPY models ./models
COPY web ./web
# Keep the small ONNX model inside the free plan's 512 MB: few threads, no memory arena.
ENV SPAMFINDER_TRANSFORMER_THREADS=1 OMP_NUM_THREADS=1

# Run as a non-root user (required by Hugging Face Spaces, good practice elsewhere).
RUN useradd -m -u 1000 user
USER user

EXPOSE 7860
# Most hosts set $PORT; Hugging Face Spaces uses 7860.
CMD ["sh", "-c", "uvicorn api:app --host 0.0.0.0 --port ${PORT:-7860}"]
