# FirmVerdict full-featured single container: Claude Code + FirmAE dependencies + Ghidra + binwalk + AFL++
# Build (run on the server host, under /raid5/file/firmverdict):
#   docker compose build
# Note: FirmAE itself and init.sh are installed by first-run.sh on first container start (avoids GitHub flakiness during build)
FROM ubuntu:22.04

ARG APT_MIRROR=""
ENV DEBIAN_FRONTEND=noninteractive
RUN if [ -n "$APT_MIRROR" ]; then sed -i "s|archive.ubuntu.com|$APT_MIRROR|g; s|security.ubuntu.com|$APT_MIRROR|g" /etc/apt/sources.list; fi

# Base tools + known FirmAE dependencies (aligned with FirmAE init.sh) + JDK for Ghidra + Node (Claude Code)
# Note: sasquatch is not in the Ubuntu repos; FirmAE init.sh installs it itself — do not add it to this list
# The build needs --network host (the host DNS stub is unreachable from the bridge network)
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates curl wget git tmux vim sudo file unzip xz-utils bzip2 cpio \
        build-essential g++ python3 python3-pip python3-dev python3-venv \
        binwalk squashfs-tools mtd-utils fakeroot \
        qemu-system-arm qemu-system-mips qemu-system-mipsel qemu-system-x86 \
        busybox-static tcpdump iptables net-tools iputils-ping netcat-openbsd \
        openjdk-17-jdk && \
    rm -rf /var/lib/apt/lists/*

# Python dependencies (pyyaml is required by case.py)
RUN pip3 install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple \
        pyyaml requests cryptography 2>/dev/null || \
    pip3 install --no-cache-dir pyyaml requests

# Node.js 20 (Claude Code runtime)
RUN curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && \
    apt-get install -y nodejs && npm install -g @anthropic-ai/claude-code

# Ghidra 11.x (GHIDRA_URL can point to a mirror)
ARG GHIDRA_URL=https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_11.3.1_build/ghidra_11.3.1_PUBLIC_20250219.zip
RUN cd /opt && curl -fL --retry 3 -o ghidra.zip "$GHIDRA_URL" && \
    unzip -q ghidra.zip && mv ghidra_*_PUBLIC ghidra && rm ghidra.zip || \
    echo "WARNING: Ghidra download failed; you can manually place it into /opt/ghidra later"

# AFL++ (CM4 second-line fuzzer)
RUN apt-get update && apt-get install -y --no-install-recommends afl++ || true

COPY first-run.sh /opt/first-run.sh
RUN chmod +x /opt/first-run.sh

# Working directory = repo mount point; runs as root (FirmAE needs TAP/iptables permissions)
WORKDIR /raid5/file/firmverdict
CMD ["/bin/bash"]
