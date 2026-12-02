# Robot calibration backups

Copies of the files LeRobot loads from `~/.cache/huggingface/lerobot/calibration/robots/xlerobot_2wheels/` on the robot laptop:

| File | What | Made by |
|---|---|---|
| `xlerobot_01.json` | Arm + head joint ranges and offsets (16 servos) | First teleop run (calibration prompt). Redo only after replacing an arm/head servo. |
| `xlerobot_01_base.json` | Drive: wheel radius, left/right trim, speed cap, speed ramp | `bringup/base_calibrate.py` |

A trained VLA expects the robot to behave the way it did when its demos were recorded, so keep these stable. If a servo is replaced, recalibrate to the same behavior (speeds, straightness, arm poses), then back up again.

Current values (2026-12-02):
- Wheel radius 59.8 mm, trim left ×0.989 / right ×1.011, cap 3000 raw, ramp 10 (~2 s to reach 0.2 m/s).

```bash
calibration/sync.sh backup     # after any recalibration, then commit + push
calibration/sync.sh restore    # e.g. on a fresh laptop, or to undo a bad recalibration
```
