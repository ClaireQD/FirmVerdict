#!/usr/bin/env bash
# FirmVerdict server-side bootstrap script (run under /raid5/file/firmverdict on the host; removes nothing)
set -e

echo "== 1/4 Checking Docker =="
docker --version && docker compose version

echo "== 2/4 Creating data directories (idempotent) =="
mkdir -p /raid5/file/images /raid5/file/ghidra_projects /raid5/file/firmverdict/runs

echo "== 3/4 Building image (about 20-40 min on first build) =="
docker compose build

echo "== 4/4 Starting container =="
docker compose up -d

cat <<'EOF'

Done. Enter the container:
    docker exec -it firmverdict bash
First-run initialization inside the container (installs FirmAE, idempotent):
    /opt/first-run.sh
Then start the orchestrator:
    claude
EOF
