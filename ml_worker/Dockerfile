FROM python:3.12-slim

WORKDIR /app

COPY ml_worker/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY ml_worker/ .

COPY app/models ./models
COPY app/database ./database
COPY app/utils/ ./utils
COPY app/services ./services

CMD ["python", "main.py"]