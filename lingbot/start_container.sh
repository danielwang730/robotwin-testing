#!/bin/bash
# Start (or reuse) a long-running "lingbot" container from the gfx1151 image.
# Models are mounted from ~/lingbot/models (same layout as Radeon Cloud's /models).
# The image's entrypoint checks for the full RoboTwin dataset, which inference doesn't need,
# so it is bypassed here.
set -euo pipefail
LINGBOT_HOME=${LINGBOT_HOME:-$HOME/lingbot}
IMAGE=${IMAGE:-robotwin-lingbot-vla-v2:gfx1151}

if docker ps --format '{{.Names}}' | grep -qx lingbot; then
  echo "lingbot container already running"
  exit 0
fi
docker rm -f lingbot >/dev/null 2>&1 || true
mkdir -p "$LINGBOT_HOME/runtime"

docker run -d --name lingbot \
  --device=/dev/kfd --device=/dev/dri \
  --group-add video --group-add "$(getent group render | cut -d: -f3)" \
  --ipc=host --shm-size=16g \
  --security-opt seccomp=unconfined \
  --network=host \
  -v "$LINGBOT_HOME/models:/models" \
  -v "$LINGBOT_HOME/runtime:/workspace/runtime" \
  --entrypoint bash \
  "$IMAGE" -c 'source /usr/local/bin/robotwin-env; mkdir -p /workspace/runtime/{logs,outputs,tmp,.cache/huggingface}; sleep infinity'
echo "started lingbot container"
