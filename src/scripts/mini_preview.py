import os, sys, glob, time, threading, subprocess
import tkinter as tk

class LiveMiniPreview:
    def __init__(self, parent_widget, width=340, height=200):
        self.width = width
        self.height = height
        self.canvas = tk.Canvas(parent_widget, width=width, height=height, bg="#11111b", highlightthickness=1, highlightbackground="#313244")
        self.canvas.pack(pady=(0, 8))
        self.enabled = False
        self.skill = "standing"
        self.proc = None
        self._photo = None
        self._draw_idle()

    def _draw_idle(self):
        self.canvas.delete("all")
        self.canvas.create_text(
            self.width // 2, self.height // 2,
            text="Live Mini-Preview: OFF (Low-RAM Mode)\nCheck the box above to watch a live 3D feed.",
            fill="#a6adc8", font=("Sans", 9), justify="center"
        )

    def set_skill(self, skill):
        if skill != self.skill:
            self.skill = skill
            if self.enabled:
                self.stop()
                self.start()

    def start(self):
        if self.enabled:
            return
        self.enabled = True
        self.canvas.delete("all")
        self.canvas.create_text(self.width // 2, self.height // 2, text=f"Loading 3D feed for [{self.skill}]...", fill="#89b4fa", font=("Sans", 9))
        venv_py = os.path.expanduser("~/duck/.venv/bin/python")
        worker = os.path.expanduser("~/duck/scripts/preview_worker.py")
        self.proc = subprocess.Popen(
            [venv_py, worker, self.skill, str(self.width), str(self.height)],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
        )
        threading.Thread(target=self._read_frames, daemon=True).start()

    def stop(self):
        self.enabled = False
        if self.proc:
            self.proc.terminate()
            self.proc = None
        self._draw_idle()

    def _read_frames(self):
        while self.enabled and self.proc and self.proc.poll() is None:
            hdr = self.proc.stdout.readline()
            if not hdr:
                break
            try:
                size = int(hdr.strip())
                ppm_bytes = self.proc.stdout.read(size)
                if len(ppm_bytes) == size and self.enabled:
                    self.canvas.after(0, self._paint, ppm_bytes)
            except Exception:
                break

    def _paint(self, ppm_bytes):
        if not self.enabled:
            return
        try:
            self._photo = tk.PhotoImage(data=ppm_bytes)
            self.canvas.delete("all")
            self.canvas.create_image(0, 0, anchor="nw", image=self._photo)
        except Exception:
            pass
