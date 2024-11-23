"""CapCut filigranini videodan silmeyi dene."""

import sys

import cv2
import numpy as np

# inpaint yaricapi. 3'un altinda iz kaliyor, 10'un ustunde lekeli duruyor.
INPAINT_RADIUS = 6
MASK_PADDING = 4


def capcut_kutusu(w, h):
    """CapCut logosu sol ust kosede, kabaca genisligin %18'i kadar."""
    return (int(w * 0.02), int(h * 0.02), max(50, int(w * 0.18)), max(30, int(h * 0.10)))


def temizle(girdi, cikti):
    cap = cv2.VideoCapture(girdi)
    fps = cap.get(cv2.CAP_PROP_FPS)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    out = cv2.VideoWriter(cikti, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))

    maske = np.zeros((h, w), dtype=np.uint8)
    x, y, kw, kh = capcut_kutusu(w, h)
    x = max(0, x - MASK_PADDING)
    y = max(0, y - MASK_PADDING)
    maske[y:y + kh + MASK_PADDING * 2, x:x + kw + MASK_PADDING * 2] = 255

    while True:
        ok, kare = cap.read()
        if not ok:
            break
        out.write(cv2.inpaint(kare, maske, INPAINT_RADIUS, cv2.INPAINT_TELEA))

    cap.release()
    out.release()


if __name__ == "__main__":
    temizle(sys.argv[1], sys.argv[2])
