FROM python:3.15-slim@sha256:8c13a3f37a6a5b71498228e902c4b9f51c1f7900d49fabf71f9a650c6120e0d0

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
