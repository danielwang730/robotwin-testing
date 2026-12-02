# Patches to third-party repos

## `xlerobot-local.patch` → XLeRobot

Base: `Vector-Wangel/XLeRobot` at `de51ed3` (2026-11-16).

- `config_xlerobot_2wheels.py`: head + left/right wrist cameras (by-path names tied to the robot laptop's USB ports). Wrist cams are `ROTATE_270`, so width/height are post-rotation (480x640).
- `4_xlerobot_2wheels_teleop_keyboard.py`:
  - One `get_observation()` per loop. It was 4, which lagged with cameras on.
  - Camera frames go to Rerun only every `RERUN_IMAGE_EVERY` loops.
  - `BASE_MAX_SPEED` 6.0 → 1.0. The 6× multiplier pinned both wheels at their speed limit, so they drifted apart and surged.
  - `n`/`m` now change the speed level (one step per tap). They were never wired up, so it stayed at the slowest level.
- `xlerobot_2wheels.py` + config: per-wheel trim (`left_wheel_scale`, `right_wheel_scale`) and a wheel speed cap (`max_wheel_raw` = 2400), for driving straight. Speed levels are now 0.08 / 0.13 / 0.18 m/s (30 / 45 / 60 deg/s), so they stay under the cap.

Apply on a fresh clone:
```bash
git clone https://github.com/Vector-Wangel/XLeRobot.git
cd XLeRobot && git checkout de51ed3 && git apply ../patches/xlerobot-local.patch
```
