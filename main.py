"""MP4 Filigran Kaldirici - GUI"""

import os
import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog, messagebox

from filigran_kaldir import FiligranHatasi, FiligranKaldirici, ffmpeg_var_mi


VIDEO_UZANTILARI = (".mp4", ".avi", ".mov", ".mkv", ".flv", ".wmv")
BUYUK_DOSYA_MB = 500


class FiligranKaldiriciGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("MP4 Filigran Kaldirici")
        self.root.geometry("650x600")
        self.root.resizable(False, False)

        self.input_video_path = tk.StringVar()
        self.output_folder_path = tk.StringVar()
        self.filigran_x = tk.StringVar()
        self.filigran_y = tk.StringVar()
        self.filigran_width = tk.StringVar()
        self.filigran_height = tk.StringVar()
        self.filigran_mode = tk.StringVar(value="auto")
        self.is_processing = False

        self.setup_ui()

        if not ffmpeg_var_mi():
            self.status_label.config(
                text="ffmpeg bulunamadi - cikti sessiz olacak",
                fg="#b45309",
            )

    def setup_ui(self):
        tk.Label(
            self.root,
            text="MP4 Filigran Kaldirici",
            font=("Arial", 18, "bold"),
            pady=10,
        ).pack()

        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        input_frame = ttk.LabelFrame(main_frame, text="Giris Video Dosyasi", padding="10")
        input_frame.pack(fill=tk.X, pady=5)
        ttk.Entry(input_frame, textvariable=self.input_video_path, width=50).pack(side=tk.LEFT, padx=5)
        ttk.Button(input_frame, text="Dosya Sec", command=self.select_input_file).pack(side=tk.LEFT, padx=5)

        output_frame = ttk.LabelFrame(main_frame, text="Cikis Klasoru", padding="10")
        output_frame.pack(fill=tk.X, pady=5)
        ttk.Entry(output_frame, textvariable=self.output_folder_path, width=50).pack(side=tk.LEFT, padx=5)
        ttk.Button(output_frame, text="Klasor Sec", command=self.select_output_folder).pack(side=tk.LEFT, padx=5)

        mode_frame = ttk.LabelFrame(main_frame, text="Filigran Tespit Modu", padding="10")
        mode_frame.pack(fill=tk.X, pady=5)
        for etiket, deger in (
            ("Otomatik tespit", "auto"),
            ("CapCut on ayari (sol ust kose)", "capcut"),
            ("Manuel giris", "manual"),
        ):
            ttk.Radiobutton(
                mode_frame,
                text=etiket,
                variable=self.filigran_mode,
                value=deger,
                command=self.on_mode_change,
            ).pack(anchor=tk.W, pady=2)

        konum_frame = ttk.LabelFrame(main_frame, text="Manuel Filigran Konumu", padding="10")
        konum_frame.pack(fill=tk.X, pady=5)
        grid = ttk.Frame(konum_frame)
        grid.pack()

        self.konum_alanlari = []
        alanlar = (
            ("X:", self.filigran_x, 0, 0),
            ("Y:", self.filigran_y, 0, 2),
            ("Genislik:", self.filigran_width, 1, 0),
            ("Yukseklik:", self.filigran_height, 1, 2),
        )
        for etiket, degisken, satir, sutun in alanlar:
            ttk.Label(grid, text=etiket).grid(row=satir, column=sutun, padx=5, pady=5)
            entry = ttk.Entry(grid, textvariable=degisken, width=10, state=tk.DISABLED)
            entry.grid(row=satir, column=sutun + 1, padx=5, pady=5)
            self.konum_alanlari.append(entry)

        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=20)
        self.process_button = ttk.Button(
            button_frame,
            text="Islemi Baslat",
            command=self.start_processing,
        )
        self.process_button.pack(pady=10)

        progress_frame = ttk.LabelFrame(main_frame, text="Ilerleme", padding="10")
        progress_frame.pack(fill=tk.X, pady=5)

        self.progress_var = tk.DoubleVar()
        ttk.Progressbar(
            progress_frame,
            variable=self.progress_var,
            maximum=100,
            length=500,
        ).pack(pady=5)

        self.status_label = tk.Label(progress_frame, text="Hazir", font=("Arial", 10))
        self.status_label.pack(pady=5)

    def select_input_file(self):
        filename = filedialog.askopenfilename(
            title="Video Dosyasi Sec",
            filetypes=[("Video dosyalari", "*.mp4 *.avi *.mov *.mkv"), ("Tum dosyalar", "*.*")],
        )
        if not filename:
            return
        self.input_video_path.set(filename)
        if not self.output_folder_path.get():
            self.output_folder_path.set(str(Path(filename).parent))

    def select_output_folder(self):
        folder = filedialog.askdirectory(title="Cikis Klasoru Sec")
        if folder:
            self.output_folder_path.set(folder)

    def on_mode_change(self):
        durum = tk.NORMAL if self.filigran_mode.get() == "manual" else tk.DISABLED
        for entry in self.konum_alanlari:
            entry.config(state=durum)
        if durum == tk.DISABLED:
            for degisken in (self.filigran_x, self.filigran_y, self.filigran_width, self.filigran_height):
                degisken.set("")

    def validate_inputs(self):
        girdi = self.input_video_path.get()
        if not girdi:
            messagebox.showerror("Hata", "Bir giris videosu secin.")
            return False
        if not os.path.exists(girdi):
            messagebox.showerror("Hata", "Secilen video bulunamadi.")
            return False
        if not girdi.lower().endswith(VIDEO_UZANTILARI):
            messagebox.showerror("Hata", "Desteklenmeyen dosya turu.")
            return False

        boyut_mb = os.path.getsize(girdi) / (1024 * 1024)
        if boyut_mb > BUYUK_DOSYA_MB:
            devam = messagebox.askyesno(
                "Uyari",
                f"Video {boyut_mb:.1f} MB. Islem uzun surebilir.\nDevam edilsin mi?",
            )
            if not devam:
                return False

        klasor = self.output_folder_path.get()
        if not klasor:
            messagebox.showerror("Hata", "Bir cikis klasoru secin.")
            return False
        try:
            os.makedirs(klasor, exist_ok=True)
            test_dosyasi = os.path.join(klasor, ".yazma_testi")
            with open(test_dosyasi, "w") as f:
                f.write("")
            os.remove(test_dosyasi)
        except OSError:
            messagebox.showerror("Hata", "Cikis klasorune yazilamiyor.")
            return False

        if self.filigran_mode.get() == "manual":
            return self.validate_manual_box()
        return True

    def validate_manual_box(self):
        degerler = [
            self.filigran_x.get(),
            self.filigran_y.get(),
            self.filigran_width.get(),
            self.filigran_height.get(),
        ]
        if not all(degerler):
            messagebox.showerror("Hata", "Manuel modda X, Y, genislik ve yukseklik zorunlu.")
            return False
        try:
            sayilar = [int(d) for d in degerler]
        except ValueError:
            messagebox.showerror("Hata", "Konum degerleri tam sayi olmali.")
            return False
        if any(s < 0 for s in sayilar) or sayilar[2] == 0 or sayilar[3] == 0:
            messagebox.showerror("Hata", "Genislik ve yukseklik sifirdan buyuk olmali.")
            return False
        return True

    def update_progress(self, value, message=""):
        # Isci thread'den cagriliyor, Tk'ye ana thread uzerinden donelim.
        self.root.after(0, self._apply_progress, value, message)

    def _apply_progress(self, value, message):
        self.progress_var.set(value)
        if message:
            self.status_label.config(text=message)

    def resolve_watermark_box(self):
        """Secili moda gore filigran kutusunu dondur. Otomatik modda None."""
        mode = self.filigran_mode.get()

        if mode == "manual":
            return (
                int(self.filigran_x.get()),
                int(self.filigran_y.get()),
                int(self.filigran_width.get()),
                int(self.filigran_height.get()),
            )

        if mode == "capcut":
            import cv2

            cap = cv2.VideoCapture(self.input_video_path.get())
            if not cap.isOpened():
                raise FiligranHatasi("Video acilamadi.")
            try:
                w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            finally:
                cap.release()
            if w <= 0 or h <= 0:
                raise FiligranHatasi("Video boyutlari okunamadi.")

            # CapCut logosu sol ust kosede, kabaca genisligin %18'i kadar.
            kutu_w = max(50, int(w * 0.18))
            kutu_h = max(30, int(h * 0.10))
            return (int(w * 0.02), int(h * 0.02), kutu_w, kutu_h)

        return None

    def run_job(self):
        try:
            girdi = self.input_video_path.get()
            hedef = Path(self.output_folder_path.get())
            cikti = hedef / f"{Path(girdi).stem}_filigransiz{Path(girdi).suffix}"

            kaldirici = FiligranKaldirici(
                input_video=girdi,
                output_video=str(cikti),
                filigran_konum=self.resolve_watermark_box(),
                kalite="high",
            )
            sonuc = kaldirici.process(ilerleme=self.update_progress)

            not_metni = "" if sonuc["sesli"] else "\n\nffmpeg bulunamadigi icin ses eklenemedi."
            self.root.after(
                0,
                messagebox.showinfo,
                "Tamamlandi",
                f"Video islendi.\n\n{sonuc['cikti']}\n{sonuc['boyut_mb']:.1f} MB{not_metni}",
            )
        except FiligranHatasi as exc:
            self.report_error(str(exc))
        except Exception as exc:
            import traceback

            traceback.print_exc()
            self.report_error(f"Beklenmeyen hata: {exc}")
        finally:
            self.root.after(0, self.job_finished)

    def report_error(self, mesaj):
        self.update_progress(0, "Hata")
        self.root.after(0, messagebox.showerror, "Hata", mesaj)

    def job_finished(self):
        self.is_processing = False
        self.process_button.config(text="Islemi Baslat", state=tk.NORMAL)

    def start_processing(self):
        if self.is_processing or not self.validate_inputs():
            return

        self.is_processing = True
        self.process_button.config(text="Isleniyor...", state=tk.DISABLED)
        self.progress_var.set(0)
        self.status_label.config(text="Baslatiliyor...", fg="black")

        threading.Thread(target=self.run_job, daemon=True).start()


def main():
    root = tk.Tk()
    FiligranKaldiriciGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
