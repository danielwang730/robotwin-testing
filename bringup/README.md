# XLeRobot 2-Wheel Bring-Up (Ubuntu 24.04, Strix Halo laptop)

Goal: drive the robot and move the arms with the keyboard. No AI yet.

## Connecting from the dev PC

See [CONNECT.md](CONNECT.md). In short: on the laptop run `sudo nmcli con up robot-link`, then on the dev PC run `ssh amd-user@169.254.50.2`.

## Every session (after first-time setup)

1. Log in with **"Ubuntu on Xorg"**.
2. **Power first:** turn the Anker station on, make sure its output is on, and plug both servo boards into USB-C ports you know give 12 V.
3. **Then USB:** plug both board USB cables (and the cameras) into the laptop. Doing this before power can leave a board unresponsive (no IDs in the scan) until you unplug both and redo it in this order.
4. Open a terminal:
   ```bash
   source ~/.venvs/lerobot/bin/activate && cd ~/CES_2027
   cd robotwin-testing && git pull -q && cd ..
   python robotwin-testing/bringup/scan_buses.py
   ```
5. Both boards should show 8 IDs. Copy and run the teleop command the scan prints. Port names can swap between sessions, so don't reuse an old command.
6. Press **Enter** at the calibration prompt to reuse the saved calibration.
7. To stop: support the arms (they go limp), then press **Ctrl+C** in the terminal. (`b` doesn't quit in this script.)
8. Unplug power from the station, then the USB cables.

**If the scan or teleop says every ID is missing on one port:** unplug that board's power **and** USB, wait 10 seconds, plug in power first, then USB, and scan again. That fixes it most of the time. If not, check the station output, the power cable, and the board-to-first-servo cable.

## Drive calibration (driving straight, true speeds)

Stop teleop first. Clear floor space, mark a straight tape line, and start the robot on it.
```bash
python robotwin-testing/bringup/base_calibrate.py
```
1. **True speed:** at level 1, type `f 10`. It should cover 1.0 m. Measure the actual distance and type `d 0.93` (for example). This corrects the wheel radius, so 0.1 / 0.2 / 0.3 m/s are real speeds.
2. **Straight:** type `f 10` (or `b 10`) again. If it veered, type the robot's own direction (right-arm side = right):
   - `R1` / `L0.5`: it turned right / left by that many degrees
   - `R2cm` / `L3cm`: it ended up that many cm right / left of the line

   The tool speeds one wheel up and slows the other by the same amount, so the speed level doesn't change. Repeat until it tracks the line.
3. **Take-off veer:** if it swerves at the start of a run at levels 2/3 and then straightens, the wheels are ramping up unevenly. Lower the ramp with `a 30` (or `a 20`) and drive again. Lower means gentler starts and stops, and slightly longer stopping distance.
4. `save`, then `q`. Teleop (and later recording / the VLA bridge) loads it automatically from `~/.cache/huggingface/lerobot/calibration/robots/xlerobot_2wheels/xlerobot_01_base.json`.

`show` prints the current values and the raw wheel commands per level. A level marked "capped" can't reach its speed because the servos max out around 3000 raw; it stays straight, just slower.

`wheel_test.py` (wheels lifted) checks the motors themselves: commanded vs measured speed, left vs right.

## Wiring the code expects

| Board | Code name | Servos and IDs |
|---|---|---|
| Board A | `port1` | Left arm 1–6, head 7 (pan) and 8 (tilt) |
| Board B | `port2` | Right arm 1–6, left wheel 9, right wheel 10 |

## 0. One-time laptop setup

1. Boot into Ubuntu.
2. **At the login screen, pick "Ubuntu on Xorg"** (gear icon, bottom right). Ubuntu 24.04 defaults to Wayland, and the keyboard teleop (pynput) can't see key presses under Wayland.
3. Allow serial access, then log out and back in:
   ```bash
   sudo apt install -y git
   sudo usermod -aG dialout $USER
   ```

## 1. Install

```bash
mkdir -p ~/CES_2027 && cd ~/CES_2027
python3 -m venv ~/.venvs/lerobot && source ~/.venvs/lerobot/bin/activate

git clone https://github.com/huggingface/lerobot.git
pip install -e "./lerobot[feetech]"

git clone https://github.com/Vector-Wangel/XLeRobot.git
pip install -e XLeRobot/software/plugins/xlerobot_model
pip install -e XLeRobot/software/plugins/lerobot_robot_xlerobot_2wheels
```

Clone this repo into `~/CES_2027/robotwin-testing` (see the top-level README).

Check the install (should print a robot object):
```bash
python -c "from lerobot.utils.import_utils import register_third_party_plugins as r; r(); from lerobot.robots.config import RobotConfig; from lerobot.robots.utils import make_robot_from_config as m; print(m(RobotConfig.get_choice_class('xlerobot_2wheels')(id='test')))"
```

New terminal later? Run `source ~/.venvs/lerobot/bin/activate && cd ~/CES_2027` first.

## 2. Power up and scan

1. Power both boards from the power bank and plug both USB cables into the laptop.
2. `ls /dev/ttyACM*` should show two ports.
3. Run `python robotwin-testing/bringup/scan_buses.py` (from `~/CES_2027`).

Each board should report 8 IDs. If they do, the script prints the exact teleop command. If not, it lists which IDs are missing or unexpected. Fix those with https://bambot.org/feetech.js (works in Chrome on Ubuntu) before continuing.

## 3. First run and calibration (wheels off the ground)

Put the cart on a box so the wheels spin freely. Run the command the scan printed, for example:
```bash
python XLeRobot/software/examples/4_xlerobot_2wheels_teleop_keyboard.py \
  --robot.port1=/dev/ttyACM0 --robot.port2=/dev/ttyACM1 --robot.id=xlerobot_01
```

The first run walks you through calibration:
1. Move the left arm and head to the middle of their range, then press Enter.
2. Sweep every joint through its full range, then press Enter.
3. Repeat for the right arm. The wheels don't need calibrating.

Calibration is saved under the robot ID (`~/.cache/huggingface/lerobot/calibration/`). Later runs ask: Enter reuses it, `c` redoes it. Always use the same `--robot.id`.

## 4. Drive

At startup, both arms move to their zero pose, so give them room.

| What | Keys |
|---|---|
| Drive | `i`/`k` forward/back, `u`/`o` turn, `n`/`m` speed (0.1 / 0.2 / 0.3 m/s); quit with Ctrl+C in the terminal |
| Left arm | `q`/`e` pan, `w`/`s` and `a`/`d` move the end effector, `z`/`x` pitch, `r`/`f` wrist roll, `t`/`g` gripper, `c` reset |
| Right arm | Numpad `7`/`9`, `8`/`2`, `4`/`6`, `1`/`3`, `/` and `*`, `+` and `-`, `0` reset |
| Head | `<` and `>`, `,` and `.`, `?` reset |

Test the wheels in the air first. If `i` spins it in place, or a wheel runs backwards, swap the 9/10 IDs (or the wheel cables) instead of changing code. Then put it on the floor at the lowest speed.

## Troubleshooting

- **Keys do nothing:** you're on Wayland. Log out and pick "Ubuntu on Xorg". Check with `echo $XDG_SESSION_TYPE` (should say `x11`).
- **Permission denied on /dev/ttyACM\*:** you haven't logged out since adding `dialout`. Quick fix for this session: `sudo chmod 666 /dev/ttyACM*`.
- **Port shows up, then disappears:** `brltty` (braille daemon) grabbed it. Fix: `sudo apt remove brltty`.
- **"Missing motor IDs" listing every ID on one port:** that board isn't talking to its servos. Usually USB was plugged in before power: unplug both, then plug in power first, then USB. Otherwise it's power (station output off, a weak station port, a loose cable).
- **"need N motors, but M detected", or only some IDs missing:** ports are swapped, or a servo has the wrong ID. Run the scan.
- **Arm twitches or a servo goes limp under load:** the power bank is sagging. Try the 12 V bench supply to rule it out.
- **Wheels don't turn:** the scan didn't find IDs 9/10 on `port2`.
