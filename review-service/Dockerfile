FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

# SQLite file lives in /data (a Docker volume), owned by a non-root user
RUN useradd --create-home appuser && mkdir /data && chown appuser /data
USER appuser
ENV DB_PATH=/data/reviews.db
VOLUME /data

EXPOSE 5004
HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5004/health', timeout=2)"

CMD ["gunicorn", "--bind", "0.0.0.0:5004", "--workers", "2", "app:app"]
