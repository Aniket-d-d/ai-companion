FROM python:3.14-slim

WORKDIR /app
RUN pip install --no-cache-dir requests textual \
    && useradd --create-home --shell /bin/sh appuser

COPY app.py /app/app.py
USER appuser
