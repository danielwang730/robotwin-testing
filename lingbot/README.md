# LingBot-VLA-v2 on the Strix Halo laptop

Runs Roy/Xun's ROCm setup ([Robotwin-radeon-cloud](https://github.com/ZiguanWang/Robotwin-radeon-cloud)) on Strix Halo (gfx1151). Everything lives under `~/lingbot/` on the laptop:

```
~/lingbot/
├── Robotwin-radeon-cloud/                 # Roy's repo (Dockerfile, serving + eval scripts)
├── models/robotwin-persistent/models/     # mounted at /models (same layout as Radeon Cloud)
│   ├── robbyant_lingbot-vla-v2-6b/        # base model (6 shards + depth/ + dino_video/)
│   └── Qwen3-VL-4B-Instruct-config-tokenizer/
├── runtime/                               # mounted at /workspace/runtime (logs/, outputs/)
└── logs/                                  # build/download logs
```

## One-time setup (done 2026-12-02)

```bash
git clone https://github.com/ZiguanWang/Robotwin-radeon-cloud.git ~/lingbot/Robotwin-radeon-cloud
lingbot/download_models.sh     # ~27 GB
lingbot/build_image.sh         # image robotwin-lingbot-vla-v2:gfx1151
```

`build_image.sh` differs from Roy's defaults in two ways:
- `AITER_GPU_ARCHS=gfx1151`, so AITER/FlashAttention2 build for Strix Halo.
- `BASE_IMAGE` is the ROCm 7.2.1 / PyTorch 2.9.1 vLLM image already on the laptop, which avoids a ~25 GB pull over guest wifi. Roy's default is `rocm/pytorch:rocm7.2.1_ubuntu24.04_py3.12_pytorch_release_2.9.1`.

## Run

```bash
lingbot/start_container.sh                       # long-running "lingbot" container
TORCH_BLAS_PREFER_HIPBLASLT=0 COMPILE=True lingbot/benchmark.sh bf16
```

`benchmark.sh` starts the model server (`deploy.lingbot_vla_v2_policy`, port 13400) and sends Roy's benchmark requests: 3 random 256×256 images + 14-dim state → a 50-step action chunk. Server log: `~/lingbot/runtime/logs/server_bf16.log`. Health check: `curl http://127.0.0.1:13400/healthz`.

## Results (2026-12-02, base model, batch 1, BF16)

| Setting | Time per 50-step chunk | Notes |
|---|---|---|
| Default (hipBLASLt) | 1.43–1.54 s | First call 28.6 s (Triton kernel JIT). Warnings: hipBLASLt doesn't support some einsum shapes. |
| `TORCH_BLAS_PREFER_HIPBLASLT=0` (rocBLAS) | 1.17–1.32 s | |
| rocBLAS + `COMPILE=True` | **0.91–0.98 s** | First call ~176 s (compilation). |
| Reference: RTX 4090D (Robbyant README) | 0.13 s | With compile, 10 denoising steps. |

- Model load: 56 s. GPU memory: ~15 GB of 96 GB.
- What this means for the robot: at 30 Hz, a 50-step chunk lasts 1.67 s and a 25-step chunk lasts 0.83 s. With inference overlapping execution (compute the next chunk while running the current one), ~0.95 s keeps up with 50-step chunks at 30 Hz, or 25-step chunks at ≤25 Hz.
- Not tried yet: FP32 (Robbyant's validated setting, slower), fewer denoising steps, and checking that the compiled path is numerically the same.
