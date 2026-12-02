"""Read voltage, temperature, torque and error flags from every servo on the given ports.

Usage (teleop must not be running - it holds the ports):
  python servo_health.py /dev/ttyACM0 /dev/ttyACM1
"""

import sys

import scservo_sdk as scs

BAUD = 1_000_000
IDS = range(1, 11)

# STS3215 control table addresses
ADDR_MIN_VOLTAGE = 15  # 0.1 V units
ADDR_TORQUE_ENABLE = 40
ADDR_PRESENT_POSITION = 56
ADDR_PRESENT_VOLTAGE = 62  # 0.1 V units
ADDR_PRESENT_TEMPERATURE = 63
ADDR_STATUS = 65

ERROR_BITS = {0: "voltage", 1: "sensor", 2: "temperature", 3: "current", 5: "overload"}


def flags(byte):
    return ",".join(name for bit, name in ERROR_BITS.items() if byte & (1 << bit)) or "-"


def check(port):
    ph = scs.PortHandler(port)
    if not ph.openPort() or not ph.setBaudRate(BAUD):
        print(f"{port}: could not open")
        return
    pk = scs.PacketHandler(0)
    print(f"\n{port}")
    print("  ID  volts  min_v  temp  torque  position  status_flags")
    try:
        for sid in IDS:
            volts, result, _ = pk.read1ByteTxRx(ph, sid, ADDR_PRESENT_VOLTAGE)
            if result != scs.COMM_SUCCESS:
                continue
            min_v, _, _ = pk.read1ByteTxRx(ph, sid, ADDR_MIN_VOLTAGE)
            temp, _, _ = pk.read1ByteTxRx(ph, sid, ADDR_PRESENT_TEMPERATURE)
            torque, _, _ = pk.read1ByteTxRx(ph, sid, ADDR_TORQUE_ENABLE)
            pos, _, _ = pk.read2ByteTxRx(ph, sid, ADDR_PRESENT_POSITION)
            status, _, _ = pk.read1ByteTxRx(ph, sid, ADDR_STATUS)
            print(
                f"  {sid:>2}  {volts / 10:>5.1f}  {min_v / 10:>5.1f}  {temp:>3}C  "
                f"{torque:>6}  {pos:>8}  {flags(status)}"
            )
    finally:
        ph.closePort()


if __name__ == "__main__":
    for p in sys.argv[1:] or ["/dev/ttyACM0", "/dev/ttyACM1"]:
        check(p)
