FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY db.py api.py viewer.py ./

# Run unprivileged. The data volume must be owned by this uid; an existing
# volume created by the old root image needs a one-time chown (see README).
RUN useradd --system --uid 10001 --no-create-home app \
    && mkdir -p /app/data && chown app:app /app/data
USER 10001:10001

VOLUME /app/data
ENV DB_PATH=/app/data/reports.db

EXPOSE 8080
