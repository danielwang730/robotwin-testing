"""Ping every Feetech servo on every serial port and say which port is which.

XLeRobot 2-wheel expects two buses:
  port1: left arm IDs 1-6 + head IDs 7, 8
  port2: right arm IDs 1-6 + wheels IDs 9, 10

Usage:
  python scan_buses.py                      # scan all serial ports found
  python scan_buses.py /dev/ttyACM0 COM5    # scan specific ports
"""

import sys

import scservo_sdk as scs
from serial import SerialException
from serial.tools import list_ports

BAUD = 1_000_000
SCAN_IDS = range(0, 21)
PORT1_IDS = {1, 2, 3, 4, 5, 6, 7, 8}
PORT2_IDS = {1, 2, 3, 4, 5, 6, 9, 10}


def scan(port):
    ph = scs.PortHandler(port)
    try:
        if not ph.openPort():
            return None
    except (SerialException, OSError):
        return None
    try:
        if not ph.setBaudRate(BAUD):
            return None
        pk = scs.PacketHandler(0)
        found = {}
        for sid in SCAN_IDS:
            model, result, _ = pk.ping(ph, sid)
            if result == scs.COMM_SUCCESS:
                found[sid] = model
        return found
    finally:
        ph.closePort()


def main():
    # Only USB serial adapters; skips built-in /dev/ttyS* ports with nothing attached
    ports = sys.argv[1:] or [p.device for p in list_ports.comports() if p.vid is not None]
    if not ports:
        print("No USB serial ports found. Are both boards plugged in over USB?")
        return

    roles = {}
    for port in ports:
        found = scan(port)
        if found is None:
            print(f"{port}: could not open (permissions? in use by FD / another script?)")
            continue
        ids = set(found)
        print(f"{port}: IDs {sorted(ids) or 'none'}")
        if ids == PORT1_IDS:
            roles["port1"] = port
            print("  -> port1 (left arm + head) - all 8 present")
        elif ids == PORT2_IDS:
            roles["port2"] = port
            print("  -> port2 (right arm + wheels) - all 8 present")
        elif ids:
            best, want = min(
                (("port1", PORT1_IDS), ("port2", PORT2_IDS)),
                key=lambda r: len(r[1] ^ ids),
            )
            print(f"  -> looks like {best}, but missing {sorted(want - ids)} / unexpected {sorted(ids - want)}")

    if len(roles) == 2:
        print("\nBoth buses look good. Run:")
        print(
            "  python XLeRobot/software/examples/4_xlerobot_2wheels_teleop_keyboard.py "
            f"--robot.port1={roles['port1']} --robot.port2={roles['port2']} --robot.id=xlerobot_01"
        )


if __name__ == "__main__":
    main()
