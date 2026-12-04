FROM python:3.12-slim

# Non-root user: limits the damage if the app is compromised
RUN useradd --create-home appuser
WORKDIR /app

# Dependencies first so the layer cache survives code edits
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
USER appuser

# --preload: init_db() runs once, not once per worker (avoids a race)
CMD ["gunicorn", "--preload", "--workers", "2", "--bind", "0.0.0.0:8000", "app:app"]
