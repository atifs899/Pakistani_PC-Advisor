FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt ./
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip install --no-cache-dir -r requirements.txt \
    && python -m pip check \
    && useradd --create-home --uid 10001 adviser

COPY app.py ./
COPY .streamlit/config.toml .streamlit/
COPY ml/ ml/
COPY pipeline/ pipeline/
COPY preprocessing/ preprocessing/
COPY recommendation/ recommendation/
COPY scrapers/ scrapers/
COPY ui/ ui/
COPY data/processed/*.csv data/processed/
COPY models/*_model.joblib models/*_model.json models/*_validation.csv models/build_ranker.json models/

USER adviser
RUN python -m pipeline.update --status
RUN python -c "from ml.ranking import load, MODEL; load(MODEL, MODEL.stat().st_mtime_ns)"

EXPOSE 8502
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --start-interval=3s --retries=3 \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8502/_stcore/health', timeout=3).close()"]

CMD ["python", "-m", "streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8502"]
