#!/bin/bash
# Download the LingBot-VLA-v2 base model and Qwen3-VL config/tokenizer, using the same
# revisions and folder layout as Robotwin-radeon-cloud/scripts/data/prepare_external_data.sh.
set -euo pipefail
LINGBOT_HOME=${LINGBOT_HOME:-$HOME/lingbot}
M="$LINGBOT_HOME/models/robotwin-persistent/models"
HF=${HF:-$HOME/.venvs/lerobot/bin/hf}

$HF download robbyant/lingbot-vla-v2-6b \
  --revision 11c703bf6a5c1f45b3b69168482da11fdbba53d7 \
  --local-dir "$M/robbyant_lingbot-vla-v2-6b"
$HF download Qwen/Qwen3-VL-4B-Instruct \
  --revision ebb281ec70b05090aa6165b016eac8ec08e71b17 \
  --include '*.json' '*.txt' '*.jinja' merges.txt vocab.json \
  --local-dir "$M/Qwen3-VL-4B-Instruct-config-tokenizer"
echo DOWNLOADS_DONE
