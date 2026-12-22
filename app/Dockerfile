FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DATABASE_PATH=/data/banking.db
ENV PROMETHEUS_MULTIPROC_DIR=/tmp/prometheus_multiproc

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .
COPY gunicorn.conf.py .

RUN useradd --create-home appuser \
    && mkdir -p /data /tmp/prometheus_multiproc \
    && chown -R appuser:appuser /data /tmp/prometheus_multiproc

USER appuser

EXPOSE 5000

CMD ["sh", "-c", "rm -f /tmp/prometheus_multiproc/* && exec gunicorn --config gunicorn.conf.py --bind 0.0.0.0:5000 --workers 2 --access-logfile - --error-logfile - main:app"]
