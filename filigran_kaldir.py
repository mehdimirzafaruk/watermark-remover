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


def kose_tara(frame):
    """Kenar yogunlugu en yuksek koseyi filigran say. Kaba ama isi goruyor."""
    h, w = frame.shape[:2]
    kh, kw = int(h * 0.22), int(w * 0.30)
    kenar = cv2.Canny(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), 60, 180)

    en_iyi, en_yuksek = None, 0.0
    for x, y in ((0, 0), (w - kw, 0), (0, h - kh), (w - kw, h - kh)):
        yogunluk = float(kenar[y:y + kh, x:x + kw].mean())
        if yogunluk > en_yuksek:
            en_iyi, en_yuksek = (x, y, kw, kh), yogunluk

    # Bos bir kosede de biraz kenar cikar, cok dusukse tahmin etme.
    return en_iyi if en_yuksek >= 4.0 else None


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
