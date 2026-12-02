#!/bin/bash
# Container entrypoint: prepare the data directories, update the database, start the app
set -euo pipefail

mkdir -p mnt/db mnt/uploads
alembic upgrade head
exec fastapi run main.py --host 0.0.0.0 --port 8080 --proxy-headers --forwarded-allow-ips='*'
