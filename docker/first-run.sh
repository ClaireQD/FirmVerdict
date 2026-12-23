#!/usr/bin/env bash
# Container first-run initialization: installs FirmAE (idempotent, safe to re-run). Run inside the container:
#   docker exec -it firmverdict /opt/first-run.sh
set -e

if [ -d /opt/FirmAE/.git ]; then
    echo "[first-run] FirmAE already present, skipping clone"
else
    git clone https://github.com/pr0f0/FirmAE.git /opt/FirmAE
fi

cd /opt/FirmAE
# init.sh is idempotent: installs apt dependencies, downloads the firmadyne kernel/binwalk variant, etc.
if [ ! -f /opt/FirmAE/.init_done ]; then
    ./init.sh && touch /opt/FirmAE/.init_done
fi

echo "[first-run] Done. Afterwards start emulation with sudo ./run.sh -c <brand> -b <image>."
echo "[first-run] Claude Code: run 'claude' inside the container (first run requires login/API configuration)."
