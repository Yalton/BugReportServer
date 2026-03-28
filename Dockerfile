FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY db.py api.py viewer.py ./

VOLUME /app/data
ENV DB_PATH=/app/data/reports.db

EXPOSE 8080
