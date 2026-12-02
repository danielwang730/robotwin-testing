# LingBot-VLA on XLeRobot: Research Notes (2026-11-30)

## Update: use LingBot-VLA-v2 and the AMD Radeon reproduction

`vla/Robotwin-radeon-cloud/` (clone of https://github.com/ZiguanWang/Robotwin-radeon-cloud, 2026-11-25) is an **AMD ROCm reproduction of LingBot-VLA-v2-6B**, the newer model. It covers:
- Inference serving.
- RoboTwin simulation evaluation.
- **LoRA fine-tuning on one Radeon GPU** (R9700 / W7900).
- Full fine-tuning on 4–8 W7900s.

It ships a Docker image built on `rocm/pytorch:rocm7.2.1_ubuntu24.04_py3.12_pytorch_release_2.9.1`, which is the same ROCm 7.2.1 as the Strix Halo laptop. It also has a ROCm FlashAttention2 build, and patches for LingBot-v2, RoboTwin and LeRobot 0.6. **This replaces most of the "blockers" table below.**

- v2 = 6B, Qwen3-VL-4B backbone, MoE action expert. Base checkpoint: `robbyant/lingbot-vla-v2-6b`. Same camera layout (top + two wrists). Robot configs live in `configs/robot_configs/` (`robot_config_root`). Joint groups are `arm.position`, `end.position` (EEF pose) and `effector.position`.
- **RoboTwin 2.0** = a dual-arm manipulation **simulator benchmark** (SAPIEN physics, simulated AgileX Aloha arms, 50 tasks like `click_alarmclock` and `adjust_bottle`, in clean and randomized scenes). It's how LingBot gets trained and scored without a real robot. It's a different robot from ours, so skills don't transfer, but the workflow is the same.
- Measured numbers in the guide: full SFT on 4× W7900 runs about 41 s per optimizer step at global batch 256. LoRA workshop: one GPU, micro batch 4, 25 steps on 50 demos. A full DCP checkpoint is about 70 GB.
- Strix Halo (gfx1151) is not one of the tested GPUs (W7900 = gfx1100, R9700 = gfx1201). To check: FlashAttention build targets, SAPIEN rendering on the iGPU (RADV), speed.

**Phase 1 on Strix Halo, using this repo:**
1. Build the image.
2. Download the v2 base model, the Qwen config, and RoboTwin assets/data (one task is enough).
3. Start the server and run `benchmark_official_inference.py` to get latency.
4. Run a 10-episode RoboTwin eval with the RoboTwin-trained checkpoint and watch the videos.
5. Run the single-GPU LoRA workshop (`notebooks/lora_workshop.ipynb`).

The original v1 notes below are kept for reference.

Source: `vla/lingbot-vla/` (clone of https://github.com/Robbyant/lingbot-vla, last commit 2026-06-12).

## What it is

- Robbyant's (Ant Group) open VLA, released 2026-01-27, Apache-2.0.
- 4B parameters: a **π0-style flow-matching policy on a Qwen2.5-VL-3B backbone**. Same family as π0.5.
- Pre-trained on 20,000 h of real data from 9 dual-arm robots (AgileX, Agibot G1, Galaxea R1Pro, ...). It beats π0.5 on their GM-100 and RoboTwin benchmarks.
- Two checkpoints: `robbyant/lingbot-vla-4b` (RGB only) and `-4b-depth`.
- There are also RoboTwin post-trained checkpoints (`lingbot-vla-4b-posttrain-robotwin`) usable for sim.

## Fit with XLeRobot

- **Not in the XLeRobot docs or repo** (checked 2026-11-30, repo up to date). XLeRobot documents ACT, SmolVLA and π0.5 only. π0.5 is the closest analog: bimanual SO-101 via an openpi fork, plus a public XLeRobot dataset `xuweiwu/bimanual-toy-box-cleanup`.
- **The data format fits well:**
  - LingBot trains on **LeRobot v3.0 datasets**, which current `lerobot-record` produces.
  - Its default camera set is `camera_top`, `camera_wrist_left`, `camera_wrist_right`, which matches our head + two wrist cams exactly.
  - Joints are mapped via a YAML (`configs/robot_configs/<name>.yaml`) into padded slots (`arm.position` ≤14, `effector.position` ≤2). Bimanual SO-101 = 5+5 arm joints + 2 grippers, which fits.
- **It won't work zero-shot on our robot.** SO-101 isn't in the pre-training set, so it must be post-trained on data from this robot (or a similar XLeRobot). That's the intended workflow.

## Blockers / risks on Strix Halo (ROCm)

| Item | Issue | Likely fix |
|---|---|---|
| Install | Targets CUDA 12.8, torch 2.8, `flash-attn==2.8.3` (CUDA build). | ROCm torch wheel; ROCm flash-attention (Triton AMD backend), or patch attention to `sdpa`. |
| Model code | Hard-codes `_attn_implementation = 'flash_attention_2'` (`modeling_lingbot_vla.py` ~L1100). | Same as above. |
| `train.sh` | Counts GPUs with `nvidia-smi`. | Set `CUDA_VISIBLE_DEVICES=0` (skips that path). |
| `device='cuda'` strings | Fine: ROCm PyTorch uses the `cuda` device name. | None needed. |
| Versions | Pins lerobot 0.4.2, transformers 4.51.3, numpy 1.26.4. | Needs its **own venv**, separate from the robot's lerobot env. |
| Training compute | Recommended real-robot run: 40k steps × global batch 256 on 8 GPUs. Their smallest example is 4× A6000 at ~47 GB each. | Full schedule is far too slow on one Strix Halo (rough estimate: months). Train on datacenter GPUs (e.g., AMD Instinct MI300X); use Strix Halo for inference and small pipeline tests. |
| Inference | 4B model, 10 denoising steps per action chunk. Latency on Strix Halo unknown. | Measure. `--num_denoising_step 5` and `torch.compile` are supported. |

## Deployment shape

`python -m deploy.lingbot_vla_policy --model_path <ckpt> --use_length 25` starts a **websocket policy server**. The robot side sends observations (images + state) and gets back action chunks. There's no XLeRobot client, so we'd write a small bridge: read XLeRobot obs → send → execute the chunk.

## Plan

1. **Get it running on Strix Halo (no robot):** separate venv, ROCm torch, sort out flash-attn, download `lingbot-vla-4b` + Qwen2.5-VL-3B. Load the model, run inference on dataset samples, measure latency. `scripts/open_loop_eval.py` with the RoboTwin post-trained checkpoint is a ready-made test.
2. **Pipeline test on XLeRobot data (no robot):** write `configs/robot_configs/xlerobot.yaml` for `xuweiwu/bimanual-toy-box-cleanup` (convert to v3.0 if needed), compute norm stats, run a short post-training locally to prove the pipeline, and do the real run on datacenter GPUs. Then open-loop eval.
3. **Our robot:** record our own bimanual demos (leader arms, `lerobot-record --robot.type=bi_so101_follower`, our 3 cams), post-train, then deploy via the websocket server + bridge.

Ask the China team: their robot config YAML, training hardware/settings, and whether they've run LingBot on ROCm.
