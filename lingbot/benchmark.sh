#!/bin/bash
# Start the LingBot-VLA-v2 model server in the "lingbot" container and time inference.
# Usage: [COMPILE=True] [TORCH_BLAS_PREFER_HIPBLASLT=0] benchmark.sh [fp32|bf16] [PORT]
# The benchmark sends RoboTwin-shaped requests (3 random 256x256 images + 14-dim state);
# the model cost is the same for our robot's inputs.
set -euo pipefail
PRECISION=${1:-bf16}
PORT=${2:-13400}
COMPILE=${COMPILE:-False}
REPEATS=${REPEATS:-5}
EXP=/RoboTwin/experiments/lingbot_vla_v2_6b_robotwin
LOG=/workspace/runtime/logs/server_${PRECISION}.log
OUT=/workspace/runtime/outputs/benchmarks/inference_${PRECISION}.json

if [[ $PRECISION == bf16 ]]; then FLAGS="USE_BF16=True USE_FP32=False"; else FLAGS="USE_BF16=False USE_FP32=True"; fi
FLAGS="$FLAGS TORCH_BLAS_PREFER_HIPBLASLT=${TORCH_BLAS_PREFER_HIPBLASLT:-1}"

docker exec lingbot bash -c "pkill -f [l]ingbot_vla_v2_policy || true"
docker exec -d lingbot bash -c "source /usr/local/bin/robotwin-env; $FLAGS bash $EXP/scripts/serving/launch_official_server.sh 0 $PORT $LOG $COMPILE"

echo "Loading model (server log: ~/lingbot/runtime/logs/server_${PRECISION}.log)..."
started=$SECONDS
sleep 10
until curl -sf "http://127.0.0.1:$PORT/healthz" >/dev/null; do
  if ! docker exec lingbot pgrep -f [l]ingbot_vla_v2_policy >/dev/null; then
    echo "Server exited during load:"; docker exec lingbot tail -30 "$LOG"; exit 1
  fi
  if (( SECONDS - started > 900 )); then echo "Timed out waiting for server"; exit 1; fi
  sleep 5
done
echo "Server ready after $((SECONDS - started)) s"

docker exec lingbot bash -c "source /usr/local/bin/robotwin-env; cd $EXP/source/lingbot-vla-v2 && \
  PYTHONPATH=$EXP/source/lingbot-vla-v2:/RoboTwin python $EXP/scripts/serving/benchmark_official_inference.py \
  --port $PORT --repeats $REPEATS --batch-sizes 1 --output $OUT"
