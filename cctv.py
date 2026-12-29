"""Local edge agent. Use only with an authorized video source and local helmet.onnx."""

import os, time, sys
import cv2
import vision


def warning(hits):
    return any(h["label"] == "Possible missing hardhat" for h in hits)


if __name__ == "__main__":
    source = os.environ.get("BUILDMIND_CAMERA", "0")
    cam = cv2.VideoCapture(int(source) if source.isdecimal() else source)
    last = -60
    try:
        while True:
            ok, frame = cam.read()
            if not ok:
                sys.exit("Camera disconnected. Monitoring stopped.")
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            hits = vision.helmets(rgb)
            if warning(hits) and time.monotonic() - last >= 10:
                print(
                    "\a",
                    time.strftime("%F %T"),
                    "Possible missing helmet. Check the site.",
                    flush=True,
                )
                last = time.monotonic()
    finally:
        cam.release()
