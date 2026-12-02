# Connecting the Dev PC to the Robot Laptop

How to get a terminal on the robot laptop (Strix Halo ZBook, Ubuntu) from the dev PC (Windows + WSL), and copy files to it. No flash drive needed.

## How it works

The two machines are joined by **one Ethernet cable**, which makes a private two-computer network. Wifi doesn't work for this: the guest network (and hotspot) block devices from talking to each other.

There's no router on the cable, so nothing hands out addresses:
- **Dev PC:** Windows gives its port an automatic `169.254.x.x` address when it finds no router. No setup and no admin rights needed.
- **Robot laptop:** we give it a fixed address in the same range, `169.254.50.2`, so the PC always knows where to find it.

Neither side gets a gateway on this link, so both keep using wifi for the internet. The cable only carries traffic between the two machines. Once they can reach each other, **SSH** gives you the laptop's terminal and **scp** copies files.

```
 Dev PC (Windows/WSL)                          Robot laptop (Ubuntu)
 built-in "Ethernet" port                      USB Ethernet adapter (enx00e04c6838e9)
 169.254.x.x (automatic)  ◄── Ethernet ──►     169.254.50.2 (fixed, "robot-link")
```

## One-time setup (already done)

Only needed again if the laptop is reinstalled or the USB Ethernet adapter is replaced.

**Robot laptop: SSH server**
```bash
sudo apt install -y openssh-server
sudo systemctl enable --now ssh
```

**Robot laptop: fixed address on the wired port**
```bash
nmcli device    # find the ethernet interface name, e.g. enx00e04c6838e9
sudo nmcli con add type ethernet ifname enx00e04c6838e9 con-name robot-link \
  ipv4.method manual ipv4.addresses 169.254.50.2/16 ipv6.method disabled
```
`robot-link` is a saved connection profile. It stays on the laptop across reboots. A new adapter has a different `enx...` name, so you'd need a new profile.

**Dev PC:** nothing. Plug the cable into the PC's **built-in Ethernet port** (Windows calls it "Ethernet", Realtek PCIe).

## Every time

1. Plug the cable into the dev PC's built-in Ethernet port and the laptop's USB Ethernet adapter.
2. **Laptop:** turn on the link.
   ```bash
   sudo nmcli con up robot-link
   ```
   This is needed after each reconnect, because Ubuntu doesn't switch to `robot-link` on its own when the cable comes back.
3. **Dev PC (WSL terminal):** log in. The password is the laptop login (`amd1234`).
   ```bash
   ssh amd-user@169.254.50.2
   ```
   Type `exit` to come back.

**Moving files:** commit and push from the dev PC, then pull on the laptop (`cd ~/CES_2027/robotwin-testing && git pull`). For a one-off file outside the repo, use `scp` from the dev PC (not inside the SSH session):
```bash
scp somefile amd-user@169.254.50.2:~/CES_2027/
```

**What runs where:** keyboard teleop must run on the laptop's own keyboard and screen. The key listener and the Rerun viewer need the laptop's display, which SSH doesn't have. Everything else works over SSH: scans, camera checks, editing configs, training.

## Optional: no password, and let Claude run commands

With key login, Claude can copy files and run checks on the laptop for you (each command still needs your approval). Run on the dev PC once:
```bash
ls ~/.ssh/id_ed25519.pub || ssh-keygen -t ed25519 -N "" -f ~/.ssh/id_ed25519
ssh-copy-id amd-user@169.254.50.2
```
Optionally, add a short name so you can type `ssh robot`:
```bash
printf 'Host robot\n    HostName 169.254.50.2\n    User amd-user\n' >> ~/.ssh/config && chmod 600 ~/.ssh/config
```

## Troubleshooting

- **Don't use `Test-NetConnection` (or ping) to test.** The work PC blocks outgoing ping, so it fails even when the link is fine. Test with `ssh`.
- **`ssh` times out or says "no route":**
  1. Laptop: `sudo nmcli con up robot-link`, then `ip -br addr show enx00e04c6838e9`. It should say `UP` and `169.254.50.2/16`.
  2. Laptop: `ip link show enx00e04c6838e9` should include `LOWER_UP`, which means the cable has a live link. If not, reseat the cable and adapter.
  3. Windows PowerShell: `Get-NetAdapter`. "Ethernet" (Realtek PCIe) should be **Up**.
  4. If the GlobalProtect VPN is connected on the dev PC, it may block the link. Disconnect it and try again.
- **"Connection refused":** the link works, but the SSH server isn't running. On the laptop, run `sudo systemctl enable --now ssh`.
- **To see whether packets reach the laptop:** on the laptop run `sudo tcpdump -ni enx00e04c6838e9 'not port 137'`, then try `ssh` from the PC. Lines ending in `.22: Flags [S]` mean the attempts are arriving.
