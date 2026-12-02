#!/bin/bash
# Back up or restore the robot's calibration (run on the robot laptop).
#   calibration/sync.sh backup    LeRobot calibration dir -> this repo (+ a timestamped local copy)
#   calibration/sync.sh restore   this repo -> LeRobot calibration dir (old files kept as *.bak)
# After a backup, commit and push so the copy also lives on GitHub.
set -euo pipefail
LIVE="${HF_LEROBOT_CALIBRATION:-$HOME/.cache/huggingface/lerobot/calibration}/robots/xlerobot_2wheels"
REPO="$(cd "$(dirname "$0")" && pwd)/xlerobot_2wheels"

case "${1:-}" in
  backup)
    mkdir -p "$REPO"
    cp -v "$LIVE"/*.json "$REPO"/
    local_copy="$HOME/calibration_backups/$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$local_copy" && cp "$LIVE"/*.json "$local_copy"/
    echo "Also saved to $local_copy. Now: git add calibration && git commit -m 'Calibration backup' && git push"
    ;;
  restore)
    mkdir -p "$LIVE"
    for f in "$REPO"/*.json; do
      dest="$LIVE/$(basename "$f")"
      [[ -f "$dest" ]] && cp "$dest" "$dest.bak"
      cp -v "$f" "$dest"
    done
    ;;
  *)
    echo "usage: $0 backup|restore"; exit 1
    ;;
esac
