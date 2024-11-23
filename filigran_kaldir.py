"""CapCut filigranini videodan silmeyi dene."""

import sys

import cv2
import numpy as np

# CapCut logosu sol ust kosede duruyor
KUTU = (20, 20, 340, 90)


def temizle(girdi, cikti):
    cap = cv2.VideoCapture(girdi)
    fps = cap.get(cv2.CAP_PROP_FPS)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    out = cv2.VideoWriter(cikti, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))

    maske = np.zeros((h, w), dtype=np.uint8)
    x, y, kw, kh = KUTU
    maske[y:y + kh, x:x + kw] = 255

    while True:
        ok, kare = cap.read()
        if not ok:
            break
        out.write(cv2.inpaint(kare, maske, 3, cv2.INPAINT_TELEA))

    cap.release()
    out.release()


if __name__ == "__main__":
    temizle(sys.argv[1], sys.argv[2])
