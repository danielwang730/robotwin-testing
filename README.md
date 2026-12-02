# robotwin-testing

CES 2027 robotics demo: XLeRobot (2-wheel) + LingBot-VLA-v2, with the AI running on Strix Halo.

| Folder | What |
|---|---|
| `bringup/` | Getting the robot moving: dev PC ↔ laptop connection (`CONNECT.md`), every-session startup, servo/camera helper scripts |
| `patches/` | Our changes to third-party repos (XLeRobot cameras + faster teleop) |
| `lingbot/` | Running LingBot-VLA-v2 on the Strix Halo laptop (ROCm Docker image, model download, server, benchmark) |
| `vla/` | Research notes and the draft XLeRobot → LingBot robot config |

## Machines

- **Dev PC** (Windows + WSL): edit here, push.
- **Robot laptop** (HP ZBook Ultra G1a, Strix Halo, Ubuntu 24.04, `amd-user`): `git pull` in `~/CES_2027/robotwin-testing`, run here. Reachable from the dev PC at `169.254.50.2` over the Ethernet cable (`bringup/CONNECT.md`).

Third-party repos are cloned next to this one, not inside it: `XLeRobot`, `lerobot` (robot env, `~/.venvs/lerobot`), and `~/lingbot/Robotwin-radeon-cloud` (LingBot image).
