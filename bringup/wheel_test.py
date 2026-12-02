"""Spin both drive wheels at a range of speeds and compare commanded vs measured.

WHEELS MUST BE OFF THE GROUND. Teleop must not be running (it holds the ports).

For each speed, both wheels are commanded the same raw speed (the left one mirrored,
as the driver does for "drive straight"), held for a few seconds, and sampled:
measured speed, voltage, load and current. This shows the top speed each wheel can
actually hold and whether left and right match.

Usage (on the laptop, robot env):
  python wheel_test.py                 # auto-finds the wheel board
  python wheel_test.py --port /dev/ttyACM0 --speeds 400 800 1200 1600 2000 2400 2800 3000
"""

import argparse
import statistics
import time

import scservo_sdk as scs
from lerobot.motors import Motor, MotorNormMode
from lerobot.motors.feetech import FeetechMotorsBus, OperatingMode
from serial.tools import list_ports

LEFT, RIGHT = "base_left_wheel", "base_right_wheel"
WHEELS = {LEFT: Motor(9, "sts3215", MotorNormMode.RANGE_M100_100), RIGHT: Motor(10, "sts3215", MotorNormMode.RANGE_M100_100)}


def find_wheel_port():
    busy = []
    for p in list_ports.comports():
        if p.vid is None:
            continue
        ph = scs.PortHandler(p.device)
        try:
            if not ph.openPort() or not ph.setBaudRate(1_000_000):
                busy.append(p.device)
                continue
            _, result, _ = scs.PacketHandler(0).ping(ph, 9)
            if result == scs.COMM_SUCCESS:
                return p.device
        except Exception:
            busy.append(p.device)
        finally:
            if ph.ser is not None:
                ph.closePort()
    if busy:
        raise SystemExit(f"Couldn't open {', '.join(busy)}: stop teleop (or anything else using the robot) first.")
    raise SystemExit("No board with wheel servo ID 9 found. Is the robot powered (power first, then USB)?")


NAN = {LEFT: float("nan"), RIGHT: float("nan")}


def read_optional(bus, name):
    # Voltage/load/current are diagnostics only; skip them if this LeRobot version lacks the register
    try:
        return bus.sync_read(name, [LEFT, RIGHT])
    except Exception:
        return NAN


ZERO = {LEFT: 0, RIGHT: 0}


def stop_wheels(bus, tries=10):
    """Command zero speed until both wheels actually read ~0. Returns True if they did.

    Sync writes get no reply, so a lost packet would leave a wheel running; check and resend.
    """
    for _ in range(tries):
        bus.sync_write("Goal_Velocity", ZERO, num_retry=3)
        time.sleep(0.1)
        vel = bus.sync_read("Present_Velocity", [LEFT, RIGHT], num_retry=3)
        if all(abs(v) < 30 for v in vel.values()):
            return True
    return False


def prepare_wheels(bus, acceleration=None):
    """Velocity mode with a zero goal speed stored BEFORE torque is enabled.

    A servo keeps its last goal speed in RAM, so enabling torque would otherwise resume
    whatever the previous program last sent (e.g. a lost stop command).
    acceleration: servo speed ramp (100 raw/s^2 units, 0 = none); None leaves it as is.
    """
    bus.disable_torque()
    for m in WHEELS:
        bus.write("Operating_Mode", m, OperatingMode.VELOCITY.value)
        if acceleration is not None:
            bus.write("Acceleration", m, acceleration)
    bus.sync_write("Goal_Velocity", ZERO, num_retry=3)
    bus.enable_torque()
    if not stop_wheels(bus):
        release_wheels(bus)
        raise SystemExit("A wheel won't stop: check the wheel board, then rerun.")


def release_wheels(bus):
    """Stop, verify, torque off, and leave a zero goal speed stored for the next program."""
    try:
        stopped = stop_wheels(bus)
    finally:
        bus.disable_torque()
        bus.sync_write("Goal_Velocity", ZERO, num_retry=3)
        bus.disconnect(disable_torque=False)
    if not stopped:
        print("WARNING: a wheel didn't read zero speed before release; torque is off, so it will coast to a stop.")


def sample(bus, seconds):
    rows = []
    end = time.time() + seconds
    while time.time() < end:
        vel = bus.sync_read("Present_Velocity", [LEFT, RIGHT])
        rows.append((vel, read_optional(bus, "Present_Voltage"), read_optional(bus, "Present_Load"),
                     read_optional(bus, "Present_Current")))
        time.sleep(0.05)
    return rows


def stats(rows, idx, name):
    vals = [r[idx][name] for r in rows]
    return statistics.mean(vals), (statistics.pstdev(vals) if len(vals) > 1 else 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port")
    ap.add_argument("--speeds", type=int, nargs="+", default=[400, 800, 1200, 1600, 2000, 2400, 2800, 3000])
    ap.add_argument("--hold", type=float, default=3.0, help="seconds per speed (first 1 s is ramp-up, not sampled)")
    args = ap.parse_args()

    port = args.port or find_wheel_port()
    bus = FeetechMotorsBus(port=port, motors=WHEELS)
    bus.connect()
    try:
        prepare_wheels(bus)

        print(f"Wheel board: {port}. Raw speed units: 4096 per wheel revolution per second (~11.4 per deg/s).")
        print(f"{'cmd':>5} | {'left meas (sd)':>15} {'right meas (sd)':>15} {'R/L':>5} | "
              f"{'volt L/R':>9} | {'load L/R':>11} | {'curr L/R':>11}")
        for direction in (1, -1):
            for s in args.speeds:
                # Driving straight: right gets +s, left gets -s (mirrored mount)
                bus.sync_write("Goal_Velocity", {LEFT: -s * direction, RIGHT: s * direction})
                time.sleep(1.0)
                rows = sample(bus, args.hold - 1.0)
                lm, lsd = stats(rows, 0, LEFT)
                rm, rsd = stats(rows, 0, RIGHT)
                lv, _ = stats(rows, 1, LEFT)
                rv, _ = stats(rows, 1, RIGHT)
                ll, _ = stats(rows, 2, LEFT)
                rl, _ = stats(rows, 2, RIGHT)
                lc, _ = stats(rows, 3, LEFT)
                rc, _ = stats(rows, 3, RIGHT)
                ratio = abs(rm) / abs(lm) if lm else float("nan")
                print(f"{s * direction:>5} | {-lm:>8.0f} ({lsd:>4.0f}) {rm:>8.0f} ({rsd:>4.0f}) {ratio:>5.2f} | "
                      f"{lv / 10:>4.1f}/{rv / 10:<4.1f} | {ll:>5.0f}/{rl:<5.0f} | {lc:>5.0f}/{rc:<5.0f}")
            stop_wheels(bus)
            time.sleep(1.0)
        print("\nleft meas is sign-flipped to match the right wheel. R/L = right speed / left speed (1.00 = matched).")
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        release_wheels(bus)


if __name__ == "__main__":
    main()
