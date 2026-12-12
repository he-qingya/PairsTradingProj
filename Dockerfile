# Container image for the web app. Works on Google Cloud Run (or any Docker host).
#   docker build -t etf-pairs-app .
#   docker run -p 8080:8080 etf-pairs-app        # then open http://localhost:8080
# The app only reads the frozen files baked into the image (data/processed, results, models).
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8080

WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --upgrade pip && python -m pip install -r requirements.txt

COPY . .

# Run as a non-root user.
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8080
# Cloud Run tells the container which port to use through $PORT.
CMD ["sh", "-c", "streamlit run streamlit_app.py --server.port=${PORT} --server.address=0.0.0.0"]
