# Patches to third-party repos

## `xlerobot-local.patch` → XLeRobot

Base: `Vector-Wangel/XLeRobot` at `de51ed3` (2026-11-16).

- `config_xlerobot_2wheels.py`: head + left/right wrist cameras (by-path names tied to the robot laptop's USB ports). Wrist cams are `ROTATE_270`, so width/height are post-rotation (480x640).
- `4_xlerobot_2wheels_teleop_keyboard.py`:
  - One `get_observation()` per loop. It was 4, which lagged with cameras on.
  - Camera frames go to Rerun only every `RERUN_IMAGE_EVERY` loops.
  - `BASE_MAX_SPEED` 6.0 → 1.0. The 6× multiplier pinned both wheels at their speed limit, so they drifted apart and surged.
  - `n`/`m` now change the speed level (one step per tap). They were never wired up, so it stayed at the slowest level.
- `xlerobot_2wheels.py` + config:
  - Per-wheel trim (`left_wheel_scale`, `right_wheel_scale`) and a wheel speed cap (`max_wheel_raw`, default 3000).
  - Loads `<id>_base.json` (from `bringup/base_calibrate.py`) at startup to override `wheel_radius`, the trims and the cap.
  - Wheel speed ramp (`wheel_acceleration`, default 40) written to both wheel servos at startup, plus a zero goal speed, so they speed up in lockstep instead of veering on take-off.
  - Speed levels stay 0.1 / 0.2 / 0.3 m/s. A level faster than the cap is scaled down on both wheels equally.

Apply on a fresh clone:
```bash
git clone https://github.com/Vector-Wangel/XLeRobot.git
cd XLeRobot && git checkout de51ed3 && git apply ../patches/xlerobot-local.patch
```
