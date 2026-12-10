FROM python:3.13-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && git config --system --add safe.directory /workspace

WORKDIR /app
COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=silodesk.settings \
    SILO_REPO=/workspace \
    SILO_DESK_PORT=8787

EXPOSE 8787
CMD ["uvicorn", "silodesk.asgi:application", "--host", "0.0.0.0", "--port", "8787"]
