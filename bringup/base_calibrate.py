"""Interactive drive calibration for the XLeRobot 2-wheel base.

Drive a short straight run, see where the robot ended up, and type what happened:
  R1 / L0.5      it turned right / left by that many degrees during the run
  R2cm / L3cm    it ended up that many cm right / left of the line
  d 2.43         it actually travelled 2.43 m (fixes the wheel radius, so speeds are true)
  a 40           wheel speed ramp; lower = gentler take-off (fixes veering when it starts)

Drift corrections speed one wheel up and slow the other down by the same amount, so the
average (the speed level) doesn't change. "Right/left" are the robot's own right/left,
the right-arm side being right, for both forward and backward runs.

Saves <id>_base.json next to the arm calibration
(~/.cache/huggingface/lerobot/calibration/robots/xlerobot_2wheels/). Teleop, recording
and the VLA bridge load it automatically through the XLeRobot driver.

Teleop must not be running (it holds the ports). Clear floor space in front and behind.
Usage: python base_calibrate.py [--robot-id xlerobot_01] [--port /dev/ttyACMx]
"""

import argparse
import json
import math
import re
import time
from pathlib import Path
from types import SimpleNamespace

from lerobot.motors.feetech import FeetechMotorsBus
from lerobot.utils.constants import HF_LEROBOT_CALIBRATION, ROBOTS
from lerobot_robot_xlerobot_2wheels import XLerobot2Wheels, XLerobot2WheelsConfig
from wheel_test import LEFT, RIGHT, WHEELS, find_wheel_port, prepare_wheels, release_wheels, stop_wheels

KEYS = ("wheel_radius", "left_wheel_scale", "right_wheel_scale", "max_wheel_raw", "wheel_acceleration")
LEVELS = [0.1, 0.2, 0.3]  # m/s, same as the driver's speed levels

HELP = """Commands:
  f [s] / b [s]       drive forward / backward for s seconds (default 3) at the current level
  1 / 2 / 3           speed level (0.1 / 0.2 / 0.3 m/s)
  R<deg> / L<deg>     last run turned right / left by that many degrees, e.g. R1, L0.5
  R<n>cm / L<n>cm     last run ended n cm right / left of the line, e.g. R2cm
  d <m>               last run actually travelled this many meters (fixes true speed)
  a <1-254>           wheel speed ramp in 100 raw/s^2; lower = gentler start/stop (default 40)
  show | save | reset | help | q"""


def wheel_raw(cal, wheelbase, v):
    # Same kinematics as the robot driver, with the calibration being tuned
    fake = SimpleNamespace(config=SimpleNamespace(wheelbase=wheelbase, **cal),
                           _degps_to_raw=XLerobot2Wheels._degps_to_raw)
    return XLerobot2Wheels._body_to_wheel_raw(fake, v, 0.0)


def show(cal, wheelbase, fpath):
    print(f"\n  file: {fpath}")
    print(f"  wheel_radius {cal['wheel_radius']:.4f} m | trim left x{cal['left_wheel_scale']:.4f} "
          f"right x{cal['right_wheel_scale']:.4f} | cap {cal['max_wheel_raw']} raw | "
          f"ramp {cal['wheel_acceleration']} (~{2000 / (cal['wheel_acceleration'] * 100 or 1e9):.2f} s to 2000 raw)")
    for i, v in enumerate(LEVELS, 1):
        raw = wheel_raw(cal, wheelbase, v)
        unc = max(abs(v / cal["wheel_radius"] * 180 / math.pi * 4096 / 360 * s)
                  for s in (cal["left_wheel_scale"], cal["right_wheel_scale"]))
        note = "" if unc <= cal["max_wheel_raw"] else \
            f"  <- capped: needs {unc:.0f} raw, actual ~{v * cal['max_wheel_raw'] / unc:.2f} m/s"
        print(f"  level {i}: {v:.1f} m/s -> left {raw[LEFT]:>6} right {raw[RIGHT]:>6} raw{note}")
    print()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--robot-id", default="xlerobot_01")
    ap.add_argument("--port")
    args = ap.parse_args()

    defaults = XLerobot2WheelsConfig(id=args.robot_id)
    fpath = Path(HF_LEROBOT_CALIBRATION) / ROBOTS / XLerobot2Wheels.name / f"{args.robot_id}_base.json"
    cal = {k: getattr(defaults, k) for k in KEYS}
    if fpath.is_file():
        cal.update({k: v for k, v in json.loads(fpath.read_text()).items() if k in KEYS})
    wheelbase = defaults.wheelbase

    port = args.port or find_wheel_port()
    bus = FeetechMotorsBus(port=port, motors=WHEELS)
    bus.connect()
    prepare_wheels(bus, cal["wheel_acceleration"])  # zero stored speed before torque on, verify still

    level, last = 0, None  # last run: (direction, seconds, expected meters)
    print(f"Wheel board: {port} (wheels verified stopped)")
    show(cal, wheelbase, fpath)
    print(HELP)
    try:
        while True:
            try:
                cmd = input(f"[level {level + 1} {LEVELS[level]:.1f} m/s] > ").strip()
            except (KeyboardInterrupt, EOFError):
                print()
                break
            if not cmd:
                continue
            if cmd in ("q", "quit", "exit"):
                break
            if cmd in ("1", "2", "3"):
                level = int(cmd) - 1
            elif cmd[0] in "fb" and re.fullmatch(r"[fb](\s+[\d.]+)?", cmd):
                secs = float(cmd.split()[1]) if len(cmd.split()) > 1 else 3.0
                v = LEVELS[level] * (1 if cmd[0] == "f" else -1)
                raw = wheel_raw(cal, wheelbase, v)
                print(f"  driving {'forward' if v > 0 else 'backward'} {secs:.1f} s (Ctrl+C stops the run)...")
                end = time.time() + secs
                try:
                    while time.time() < end:
                        bus.sync_write("Goal_Velocity", raw)  # resend: robust to a dropped packet
                        time.sleep(0.05)
                except KeyboardInterrupt:
                    stop_wheels(bus)
                    last = None
                    print("\n  run stopped early (not used for calibration)")
                    continue
                if not stop_wheels(bus):
                    print("  WARNING: a wheel didn't stop; quit (q) and rerun the tool")
                last = (cmd[0], secs, abs(v) * secs)
                print(f"  done: should have travelled {last[2]:.2f} m")
            elif m := re.fullmatch(r"([RrLl])\s*([\d.]+)\s*(cm)?", cmd):
                if not last:
                    print("  drive a run first (f or b)")
                    continue
                dist = last[2]
                amount = float(m.group(2))
                if m.group(3):  # sideways offset y after distance D: y = eps * D^2 / (2 b)
                    eps = 2 * wheelbase * (amount / 100) / dist**2
                else:           # heading change: theta = eps * D / b
                    eps = math.radians(amount) * wheelbase / dist
                # Veering right means the right wheel is slower: speed it up, slow the left
                sign = 1 if m.group(1) in "Rr" else -1
                cal["right_wheel_scale"] *= 1 + sign * eps / 2
                cal["left_wheel_scale"] *= 1 - sign * eps / 2
                mean = (cal["left_wheel_scale"] + cal["right_wheel_scale"]) / 2
                cal["left_wheel_scale"] /= mean
                cal["right_wheel_scale"] /= mean
                print(f"  wheel difference {eps * 100:.2f}% -> trim left x{cal['left_wheel_scale']:.4f} "
                      f"right x{cal['right_wheel_scale']:.4f} (not saved yet)")
            elif m := re.fullmatch(r"d\s+([\d.]+)", cmd):
                if not last:
                    print("  drive a run first (f or b)")
                    continue
                actual = float(m.group(1))
                cal["wheel_radius"] *= actual / last[2]
                last = (last[0], last[1], actual)
                print(f"  wheel radius -> {cal['wheel_radius'] * 1000:.1f} mm (not saved yet)")
                show(cal, wheelbase, fpath)
            elif m := re.fullmatch(r"a\s+(\d+)", cmd):
                cal["wheel_acceleration"] = min(max(int(m.group(1)), 1), 254)
                for w in WHEELS:
                    bus.write("Acceleration", w, cal["wheel_acceleration"])
                print(f"  ramp -> {cal['wheel_acceleration']} (applied now; not saved yet)")
            elif cmd == "show":
                show(cal, wheelbase, fpath)
            elif cmd == "save":
                fpath.parent.mkdir(parents=True, exist_ok=True)
                fpath.write_text(json.dumps(cal, indent=2) + "\n")
                print(f"  saved {fpath}")
            elif cmd == "reset":
                cal.update({k: getattr(defaults, k) for k in KEYS})
                print("  reset to defaults (not saved yet)")
                show(cal, wheelbase, fpath)
            else:
                print(HELP)
    finally:
        release_wheels(bus)  # stop + verify, torque off, zero speed stored for the next program
        print("Wheels stopped and released. Unsaved changes were discarded.")


if __name__ == "__main__":
    main()
