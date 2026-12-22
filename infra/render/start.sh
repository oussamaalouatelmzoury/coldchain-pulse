#!/bin/sh
# Starts the whole backend in one container (Render free tier).
set -e

redis-server --bind 127.0.0.1 --save "" --appendonly no --daemonize yes
mosquitto -c /render/mosquitto.conf -d

# The simulator waits until the API answers, then publishes telemetry
(cd /sim && API_URL="http://127.0.0.1:${PORT:-8000}" MQTT_URL="mqtt://127.0.0.1:1883" \
  ./node_modules/.bin/tsx src/index.ts) &

exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" \
  --proxy-headers --forwarded-allow-ips="*"