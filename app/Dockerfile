# Drop the password-recovery-tool repo's files (streamlit_app.py,
# password_recovery.py, wordlist.txt, requirements.txt, etc.) into this
# same app/ folder, next to this Dockerfile, before building.

FROM python:3.11-slim

WORKDIR /app

ENV DEBIAN_FRONTEND=noninteractive

# System dependency: the tool's test-file generator shells out to `zip`.
# Not needed to just run the Streamlit UI, but cheap to include.
RUN apt-get update && apt-get install -y --no-install-recommends zip \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8501

# Streamlit's own health endpoint — Jenkins and the ALB/health-checker (if
# you add one later) can both poll this instead of guessing.
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0) if urllib.request.urlopen('http://localhost:8501/_stcore/health').status==200 else sys.exit(1)"

ENTRYPOINT ["streamlit", "run", "streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0"]
