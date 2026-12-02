"""Find USB cameras, save a snapshot from each, and print config lines for the XLeRobot.

Uses /dev/v4l/by-path names, which stay the same as long as each camera stays in the
same USB port (unlike /dev/videoN, which can change on every boot or replug).

Usage:
  python find_cameras.py
Then open bringup/camera_snapshots/ to see which camera is which.
"""

import glob
import os

import cv2

WIDTH, HEIGHT, FPS = 640, 480, 30
SNAP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "camera_snapshots")


def try_camera(path):
    cap = cv2.VideoCapture(path, cv2.CAP_V4L2)
    if not cap.isOpened():
        return None
    try:
        # Same settings LeRobot's OpenCVCamera requests, so what works here works there
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
        cap.set(cv2.CAP_PROP_FPS, FPS)
        frame = None
        for _ in range(10):  # let auto-exposure settle
            ok, f = cap.read()
            if ok:
                frame = f
        if frame is None:
            return None
        h, w = frame.shape[:2]
        return frame, w, h, cap.get(cv2.CAP_PROP_FPS)
    finally:
        cap.release()


def main():
    # index0 is the video stream; each UVC camera also exposes a metadata node we skip
    # USB cameras only (skips the laptop's built-in webcam). udev makes both "usb-" and
    # "usbv2-" names for each camera; the glob keeps "usb-", and the dedupe is a safety net.
    by_dev = {}
    for path in sorted(glob.glob("/dev/v4l/by-path/*-usb-*video-index0")):
        by_dev.setdefault(os.path.realpath(path), path)
    paths = list(by_dev.values())
    if not paths:
        print("No USB cameras found under /dev/v4l/by-path. Are they plugged in? Try: ls /dev/video*")
        return

    os.makedirs(SNAP_DIR, exist_ok=True)
    working = []
    for i, path in enumerate(paths):
        dev = os.path.realpath(path)
        result = try_camera(path)
        if result is None:
            print(f"[{i}] {dev}  ({path})\n    could not read a frame (busy, or not a real camera)")
            continue
        frame, w, h, fps = result
        snap = os.path.join(SNAP_DIR, f"cam{i}.jpg")
        cv2.imwrite(snap, frame)
        print(f"[{i}] {dev}  {w}x{h} @ {fps:.0f} fps\n    path: {path}\n    snapshot: {snap}")
        working.append((i, path, w, h, round(fps) or FPS))

    if not working:
        return

    print("\nOpen the snapshots to see which camera is the left wrist and which is the right.")
    print("Then paste these into xlerobot_2wheels_cameras_config() in config_xlerobot_2wheels.py,")
    print("renaming each to left_wrist / right_wrist to match the snapshots:\n")
    for i, path, w, h, fps in working:
        print(
            f'        "cam{i}": OpenCVCameraConfig(\n'
            f'            index_or_path="{path}", fps={fps}, width={w}, height={h}, rotation=Cv2Rotation.NO_ROTATION\n'
            f"        ),"
        )


if __name__ == "__main__":
    main()
