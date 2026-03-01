FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --upgrade pip && pip install -r /app/requirements.txt

#EXPOSE 8080

# копирует всё из текущей папки в рабочую директорию контейнера (/app)
COPY . .

CMD ["python", "api.py"]