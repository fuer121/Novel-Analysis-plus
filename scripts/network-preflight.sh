#!/usr/bin/env sh
set -eu

docker compose run --rm worker python -m app.worker --check
