# The live engine for the website. Build from the REPO ROOT so the shared code and frozen data are included:
#   docker build -f api/Dockerfile -t pairslab-engine .
#   docker run -p 8000:8000 pairslab-engine        # docs at http://localhost:8000/docs
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PORT=8000
WORKDIR /srv
COPY api/requirements.txt api/requirements.txt
RUN python -m pip install --upgrade pip && python -m pip install -r api/requirements.txt

# Only what the engine reads: shared code, the pair-lab maths, the config and the frozen files.
COPY common/ common/
COPY app/__init__.py app/__init__.py
COPY app/lib/__init__.py app/lib/pair_lab.py app/lib/
COPY api/ api/
COPY data/processed/ data/processed/
COPY results/pairs/selected_pairs.csv results/pairs/selected_pairs.csv

RUN useradd --create-home engine && chown -R engine /srv
USER engine
EXPOSE 8000
HEALTHCHECK --interval=60s --timeout=5s CMD python -c "import urllib.request,os;urllib.request.urlopen(f'http://localhost:{os.environ.get(\"PORT\",\"8000\")}/health')"
CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
