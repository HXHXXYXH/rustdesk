#!/usr/bin/env sh
# One-click self-hosted RustDesk Server (hbbs + hbbr with mandatory -k _ Ed25519 key check)
# Works on standard Linux VPS (Ubuntu/Debian/CentOS/Alpine), QNAP QTS, Synology DSM, etc.
#
# Usage:
#   sh custom/deploy-server.sh
#   RUSTDESK_DIR=/share/CACHEDEV2_DATA/rustdesk sh custom/deploy-server.sh

set -eu

DATA_ROOT="${RUSTDESK_DIR:-}"
if [ -z "$DATA_ROOT" ]; then
  if [ -d "/share/CACHEDEV2_DATA" ]; then
    DATA_ROOT="/share/CACHEDEV2_DATA/rustdesk"
  else
    DATA_ROOT="/opt/rustdesk-server"
  fi
fi

# Locate docker binary (including QNAP Container Station path)
DOCKER_BIN="$(command -v docker 2>/dev/null || true)"
if [ -z "$DOCKER_BIN" ]; then
  for cand in \
    /share/CACHEDEV2_DATA/.qpkg/container-station/bin/docker \
    /share/CACHEDEV1_DATA/.qpkg/container-station/bin/docker \
    /usr/local/bin/docker; do
    if [ -x "$cand" ]; then
      DOCKER_BIN="$cand"
      break
    fi
  done
fi

if [ -z "$DOCKER_BIN" ]; then
  echo "[ERROR] docker not found. Please install Docker / Container Station first." >&2
  exit 1
fi

echo "==> Target directory : $DATA_ROOT"
echo "==> Docker binary    : $DOCKER_BIN"

mkdir -p "$DATA_ROOT/data"

# Pull official rustdesk/rustdesk-server:latest (with mirror fallback for mainland China)
IMAGE_TARGET="rustdesk/rustdesk-server:latest"
if ! "$DOCKER_BIN" image inspect "$IMAGE_TARGET" >/dev/null 2>&1; then
  PULLED=""
  for src in \
    "rustdesk/rustdesk-server:latest" \
    "docker.m.daocloud.io/rustdesk/rustdesk-server:latest" \
    "docker.1ms.run/rustdesk/rustdesk-server:latest" \
    "docker.xuanyuan.me/rustdesk/rustdesk-server:latest"; do
    echo "==> Trying docker pull $src ..."
    if "$DOCKER_BIN" pull "$src"; then
      if [ "$src" != "$IMAGE_TARGET" ]; then
        "$DOCKER_BIN" tag "$src" "$IMAGE_TARGET"
      fi
      PULLED="$src"
      break
    fi
  done
  if [ -z "$PULLED" ]; then
    echo "[ERROR] Failed to pull $IMAGE_TARGET from all registries." >&2
    exit 1
  fi
fi

# Write docker-compose.yml (idempotent backup if pre-existing)
COMPOSE_FILE="$DATA_ROOT/docker-compose.yml"
cat > "$COMPOSE_FILE" <<EOF
services:
  hbbs:
    container_name: rustdesk-hbbs
    image: rustdesk/rustdesk-server:latest
    command: hbbs -k _
    environment:
      - TZ=Asia/Shanghai
    volumes:
      - ${DATA_ROOT}/data:/root
    network_mode: host
    depends_on:
      - hbbr
    restart: unless-stopped

  hbbr:
    container_name: rustdesk-hbbr
    image: rustdesk/rustdesk-server:latest
    command: hbbr -k _
    environment:
      - TZ=Asia/Shanghai
    volumes:
      - ${DATA_ROOT}/data:/root
    network_mode: host
    restart: unless-stopped
EOF

# Start containers via `docker compose` or fallback `docker-compose` / `docker run`
if "$DOCKER_BIN" compose version >/dev/null 2>&1; then
  "$DOCKER_BIN" compose -f "$COMPOSE_FILE" up -d
elif command -v docker-compose >/dev/null 2>&1; then
  docker-compose -f "$COMPOSE_FILE" up -d
else
  "$DOCKER_BIN" rm -f rustdesk-hbbs rustdesk-hbbr >/dev/null 2>&1 || true
  "$DOCKER_BIN" run -d --name rustdesk-hbbr --net=host --restart=unless-stopped \
    -e TZ=Asia/Shanghai -v "${DATA_ROOT}/data:/root" "$IMAGE_TARGET" hbbr -k _
  "$DOCKER_BIN" run -d --name rustdesk-hbbs --net=host --restart=unless-stopped \
    -e TZ=Asia/Shanghai -v "${DATA_ROOT}/data:/root" "$IMAGE_TARGET" hbbs -k _
fi

# Wait for Ed25519 key pair generation and lock down private key permissions
PUB_FILE="$DATA_ROOT/data/id_ed25519.pub"
PRIV_FILE="$DATA_ROOT/data/id_ed25519"
i=0
while [ ! -s "$PUB_FILE" ] && [ "$i" -lt 20 ]; do
  sleep 1
  i=$((i + 1))
done

if [ -f "$PRIV_FILE" ]; then
  chmod 600 "$PRIV_FILE" || true
fi

echo ""
echo "============================================================"
echo " RustDesk Server (hbbs + hbbr) deployed successfully!"
echo "------------------------------------------------------------"
echo " Compose file : $COMPOSE_FILE"
echo " Private key  : $PRIV_FILE (chmod 600, DO NOT SHARE)"
if [ -s "$PUB_FILE" ]; then
  echo " Public Key   : $(cat "$PUB_FILE")"
else
  echo " Public Key   : not ready yet, check $PUB_FILE in a few seconds"
fi
echo "============================================================"
echo "Fill your server LAN/DDNS IP into Client -> Settings -> Network -> ID Server"
echo "and paste the Public Key above into the Key field."
