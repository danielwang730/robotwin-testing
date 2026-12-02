#!/bin/bash
# Build Roy's RoboTwin + LingBot-VLA-v2 ROCm image for Strix Halo (gfx1151).
# Base: the ROCm 7.2.1 / PyTorch 2.9.1 vLLM image already on the laptop, instead of
# rocm/pytorch:rocm7.2.1_..._release_2.9.1 (same ROCm/PyTorch; avoids a ~25 GB pull).
set -euo pipefail
LINGBOT_HOME=${LINGBOT_HOME:-$HOME/lingbot}
cd "$LINGBOT_HOME/Robotwin-radeon-cloud"
AITER_GPU_ARCHS="gfx1151" \
IMAGE_NAME="robotwin-lingbot-vla-v2:gfx1151" \
BASE_IMAGE="rocm/vllm-dev:rocm7.2.1_navi_ubuntu24.04_py3.12_pytorch_2.9_vllm_0.16.0" \
bash docker/external-data/build.sh
