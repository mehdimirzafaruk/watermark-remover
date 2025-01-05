"""Video karelerinden filigran temizleme."""

import os
import shutil
import subprocess
import tempfile

import cv2
import numpy as np


KALITE_AYARLARI = {
    "high": {"crf": "18", "preset": "slow"},
    "medium": {"crf": "23", "preset": "medium"},
    "low": {"crf": "28", "preset": "veryfast"},
}

# inpaint yaricapi. 3'un altinda iz kaliyor, 10'un ustunde lekeli duruyor.
INPAINT_RADIUS = 6
MASK_PADDING = 4


class FiligranHatasi(Exception):
    pass


def ffmpeg_var_mi():
    return shutil.which("ffmpeg") is not None


class FiligranKaldirici:
    def __init__(self, input_video, output_video, filigran_konum=None, kalite="high"):
        self.input_video = input_video
        self.output_video = output_video
        self.filigran_konum = filigran_konum
        self.kalite = kalite if kalite in KALITE_AYARLARI else "high"

    # --- tespit ---

    def detect_watermark_region(self, frame, ornek_kareler=None):
        """Filigran kutusunu tahmin et. Bulamazsa None doner.

        Iki asamali: birden fazla kare verilirse once zamansal fark bakilir
        (filigran sabit durur, arka plan oynar). Tek kare varsa kose kose
        kenar yogunlugu olcup en yuklu koseye bakariz.
        """
        if ornek_kareler:
            konum = self._sabit_bolge_bul(ornek_kareler)
            if konum:
                return konum
        return self._kose_tara(frame)

    def _sabit_bolge_bul(self, kareler):
        gri = [cv2.cvtColor(k, cv2.COLOR_BGR2GRAY).astype(np.float32) for k in kareler]
        yigin = np.stack(gri)
        oynaklik = yigin.std(axis=0)

        # Sahne degisimlerinde her yer oynar, esigi goruntunun kendi
        # dagilimindan turetmek sabit bir sayidan daha saglam calisiyor.
        esik = max(2.0, float(np.percentile(oynaklik, 35)))
        sabit = (oynaklik < esik).astype(np.uint8) * 255

        kenar = cv2.Canny(cv2.convertScaleAbs(gri[0]), 60, 180)
        aday = cv2.bitwise_and(sabit, kenar)
        aday = cv2.dilate(aday, np.ones((7, 7), np.uint8), iterations=2)

        return self._en_iyi_kontur(aday, kareler[0].shape[:2])

    def _kose_tara(self, frame):
        h, w = frame.shape[:2]
        kh, kw = int(h * 0.22), int(w * 0.30)
        kenar = cv2.Canny(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), 60, 180)

        koseler = {
            "sol_ust": (0, 0),
            "sag_ust": (w - kw, 0),
            "sol_alt": (0, h - kh),
            "sag_alt": (w - kw, h - kh),
        }

        en_iyi = None
        en_yuksek = 0.0
        for x, y in koseler.values():
            parca = kenar[y:y + kh, x:x + kw]
            yogunluk = float(parca.mean())
            if yogunluk > en_yuksek:
                en_yuksek = yogunluk
                en_iyi = (x, y, kw, kh)

        # Bos bir kosede de biraz kenar cikar; cok dusukse tahmin etmeyelim.
        if en_yuksek < 4.0:
            return None
        return en_iyi

    def _en_iyi_kontur(self, maske, boyut):
        h, w = boyut
        konturlar, _ = cv2.findContours(maske, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not konturlar:
            return None

        en_buyuk_alan = h * w * 0.15
        en_kucuk_alan = h * w * 0.0004

        adaylar = []
        for kontur in konturlar:
            x, y, kw, kh = cv2.boundingRect(kontur)
            alan = kw * kh
            if alan < en_kucuk_alan or alan > en_buyuk_alan:
                continue
            # Filigranlar neredeyse her zaman kenara yapisik durur.
            kenara_yakin = x < w * 0.25 or y < h * 0.25 or x + kw > w * 0.75 or y + kh > h * 0.75
            if not kenara_yakin:
                continue
            adaylar.append((alan, (x, y, kw, kh)))

        if not adaylar:
            return None
        return max(adaylar)[1]

    # --- temizleme ---

    def build_mask(self, frame, konum):
        h, w = frame.shape[:2]
        maske = np.zeros((h, w), dtype=np.uint8)
        if not konum:
            return maske

        x, y, kw, kh = konum
        x = max(0, x - MASK_PADDING)
        y = max(0, y - MASK_PADDING)
        kw = min(w - x, kw + MASK_PADDING * 2)
        kh = min(h - y, kh + MASK_PADDING * 2)
        maske[y:y + kh, x:x + kw] = 255
        return maske

    def clean_frame(self, frame, maske):
        if maske is None or not maske.any():
            return frame
        return cv2.inpaint(frame, maske, INPAINT_RADIUS, cv2.INPAINT_TELEA)

    # --- ses ---

    def mux_audio(self, kaynak_video):
        """Isledigimiz sessiz videoya orijinal sesi geri koy.

        ffmpeg yoksa sessiz dosyayi oldugu gibi birakip False doneriz;
        kullanici en azindan goruntuyu kaybetmesin.
        """
        if not ffmpeg_var_mi():
            return False

        ayar = KALITE_AYARLARI[self.kalite]
        gecici = tempfile.mktemp(suffix=os.path.splitext(self.output_video)[1] or ".mp4")

        komut = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", self.output_video,
            "-i", kaynak_video,
            "-map", "0:v:0", "-map", "1:a:0?",
            "-c:v", "libx264", "-crf", ayar["crf"], "-preset", ayar["preset"],
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            gecici,
        ]

        try:
            subprocess.run(komut, check=True, capture_output=True)
        except (subprocess.CalledProcessError, OSError):
            if os.path.exists(gecici):
                os.remove(gecici)
            return False

        os.replace(gecici, self.output_video)
        return True

    # --- tam akis ---

    def process(self, ilerleme=None):
        """Videoyu bastan sona isle. ilerleme(yuzde, mesaj) seklinde cagrilir."""

        def bildir(yuzde, mesaj):
            if ilerleme:
                ilerleme(yuzde, mesaj)

        cap = cv2.VideoCapture(self.input_video)
        if not cap.isOpened():
            raise FiligranHatasi(f"Video acilamadi: {self.input_video}")

        try:
            fps = cap.get(cv2.CAP_PROP_FPS)
            w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            toplam = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

            if fps <= 0 or w <= 0 or h <= 0:
                raise FiligranHatasi("Video formati okunamadi, dosya bozuk olabilir.")
            if toplam <= 0:
                raise FiligranHatasi("Videoda islenecek kare yok.")

            konum = self.filigran_konum
            if konum is None:
                bildir(3, "Filigran araniyor...")
                konum = self.detect_watermark_region(
                    self._ilk_kare(cap),
                    self._ornek_kareler(cap, toplam),
                )
                if konum:
                    bildir(8, f"Filigran bulundu: {konum}")
                else:
                    bildir(8, "Filigran bulunamadi, video oldugu gibi kopyalanacak.")
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            out = cv2.VideoWriter(self.output_video, fourcc, fps, (w, h))
            if not out.isOpened():
                raise FiligranHatasi(f"Cikis dosyasi olusturulamadi: {self.output_video}")

            try:
                maske = None
                sayac = 0
                while True:
                    ok, kare = cap.read()
                    if not ok or kare is None:
                        break
                    if maske is None:
                        maske = self.build_mask(kare, konum)
                    out.write(self.clean_frame(kare, maske))

                    sayac += 1
                    if sayac % 15 == 0 or sayac == toplam:
                        yuzde = 10 + (sayac / toplam) * 75
                        bildir(yuzde, f"Kareler isleniyor: {sayac}/{toplam}")
            finally:
                out.release()
        finally:
            cap.release()

        if not os.path.exists(self.output_video):
            raise FiligranHatasi("Cikis dosyasi yazilamadi.")

        bildir(88, "Ses geri ekleniyor...")
        sesli = self.mux_audio(self.input_video)

        boyut_mb = os.path.getsize(self.output_video) / (1024 * 1024)
        if sesli:
            bildir(100, f"Bitti - {boyut_mb:.1f} MB")
        else:
            bildir(100, f"Bitti - {boyut_mb:.1f} MB (ffmpeg yok, ses eklenemedi)")

        return {"cikti": self.output_video, "boyut_mb": boyut_mb, "sesli": sesli}

    def _ilk_kare(self, cap):
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ok, kare = cap.read()
        if not ok or kare is None:
            raise FiligranHatasi("Ilk kare okunamadi.")
        return kare

    def _ornek_kareler(self, cap, toplam, adet=8):
        """Video boyunca esit araliklarla kare ornekle."""
        kareler = []
        adim = max(1, toplam // (adet + 1))
        for i in range(1, adet + 1):
            cap.set(cv2.CAP_PROP_POS_FRAMES, min(i * adim, toplam - 1))
            ok, kare = cap.read()
            if ok and kare is not None:
                kareler.append(kare)
        return kareler
