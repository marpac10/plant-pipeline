FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY live_consumer.py .
RUN useradd --create-home appuser
USER appuser
CMD ["python", "live_consumer.py"]