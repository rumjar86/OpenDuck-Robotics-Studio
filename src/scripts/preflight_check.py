import os, glob, tkinter as tk
from tkinter import ttk
import numpy as np
import onnxruntime as ort

duck_dir = os.path.expanduser("~/duck")
os.chdir(duck_dir)

SKILLS = [
    ("standing", "Standing & Balance", 85),
    ("walking_flat", "Walking (Flat Ground)", 101),
    ("walking_rough", "Walking (Rough Ground)", 101),
    ("dock_return", "Return to Charging Dock", 101),
    ("happy_dance", "Happy Dance & Sway", 101),
]

MOTORS = [
    ("0", "left_hip_yaw", "7", "head_yaw"),
    ("1", "left_hip_roll", "8", "head_roll"),
    ("2", "left_hip_pitch", "9", "right_hip_yaw"),
    ("3", "left_knee", "10", "right_hip_roll"),
    ("4", "left_ankle", "11", "right_hip_pitch"),
    ("5", "neck_pitch", "12", "right_knee"),
    ("6", "head_pitch", "13", "right_ankle"),
]

class PreflightWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("OpenDuck Sim-to-Real Pre-Flight Diagnostics")
        self.configure(bg="#181825")
        self.geometry("680x560")

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#181825")
        style.configure("Card.TFrame", background="#1e1e2e")
        style.configure("Header.TLabel", background="#181825", foreground="#89b4fa", font=("Sans", 14, "bold"))
        style.configure("Sub.TLabel", background="#181825", foreground="#a6adc8", font=("Sans", 9))
        style.configure("Sec.TLabel", background="#1e1e2e", foreground="#f9e2af", font=("Sans", 10, "bold"))
        style.configure("Row.TLabel", background="#1e1e2e", foreground="#cdd6f4", font=("Sans", 10))
        style.configure("Mono.TLabel", background="#1e1e2e", foreground="#94e2d5", font=("Monospace", 9))
        style.configure("TButton", font=("Sans", 10, "bold"), padding=8)

        # Header
        hdr = ttk.Frame(self, padding=(16, 14, 16, 6))
        hdr.pack(fill="x")
        ttk.Label(hdr, text="🛡️ Sim-to-Real Pre-Flight Diagnostics", style="Header.TLabel").pack(anchor="w")
        ttk.Label(hdr, text="Tests ONNX tensor shapes, NaN safety, and 100-step vibration jitter before deploying to real servos.", style="Sub.TLabel").pack(anchor="w", pady=(2, 0))

        # Skills Card
        card1 = ttk.Frame(self, style="Card.TFrame", padding=14)
        card1.pack(fill="x", padx=16, pady=8)
        ttk.Label(card1, text="Trained Brain Health & Anti-Spaz Jitter Test", style="Sec.TLabel").pack(anchor="w", pady=(0, 8))

        report_lines = ["=== OPEN DUCK SIM-TO-REAL PRE-FLIGHT REPORT ===\n"]

        for key, label, expected_dim in SKILLS:
            row = ttk.Frame(card1, style="Card.TFrame")
            row.pack(fill="x", pady=4)

            files = glob.glob(f"checkpoints/{key}/*.onnx")
            if not files:
                badge_txt, badge_bg, badge_fg = "NOT TRAINED", "#313244", "#a6adc8"
                detail_txt = "0 steps"
                report_lines.append(f"[ -- ] {key:<15} : Not trained yet")
            else:
                best = max(files, key=lambda f: int(os.path.basename(f).replace(".onnx", "").split("_")[-1]))
                step = int(os.path.basename(best).replace(".onnx", "").split("_")[-1])

                sess = ort.InferenceSession(best)
                in_name = sess.get_inputs()[0].name
                in_shape = sess.get_inputs()[0].shape[1]
                out_shape = sess.get_outputs()[0].shape[1]

                rng = np.random.default_rng(42)
                base_obs = np.zeros((1, expected_dim), dtype=np.float32)
                actions = [
                    sess.run(None, {in_name: base_obs + rng.normal(0, 0.015, size=base_obs.shape).astype(np.float32)})[0][0]
                    for _ in range(100)
                ]
                actions = np.array(actions)
                has_nan = np.isnan(actions).any() or np.isinf(actions).any()
                jitter = float(np.max(np.abs(np.diff(actions, axis=0))))

                if has_nan or in_shape != expected_dim or out_shape != 14:
                    pass
                if step < 40_000_000:
                    badge_txt, badge_bg, badge_fg = "EARLY", "#89b4fa", "#11111b"
                    detail_txt = f"{step:,} steps  |  Early stage (Aim for 80M+)"
                elif has_nan or in_shape != expected_dim or out_shape != 14:
                    badge_txt, badge_bg, badge_fg = "FAIL", "#f38ba8", "#11111b"
                    detail_txt = f"{step:,} steps  |  Shape/NaN Error"
                elif jitter > 0.45:
                    badge_txt, badge_bg, badge_fg = "WARN", "#f9e2af", "#11111b"
                    detail_txt = f"{step:,} steps  |  Jitter: {jitter:.2f} (Train more)"
                else:
                    badge_txt, badge_bg, badge_fg = "PASS", "#a6e3a1", "#11111b"
                    detail_txt = f"{step:,} steps  |  Smooth (Jitter: {jitter:.2f})"

                report_lines.append(f"[{badge_txt:^4}] {key:<15} | {detail_txt}")

            badge = tk.Label(row, text=badge_txt, bg=badge_bg, fg=badge_fg, font=("Sans", 8, "bold"), width=12, pady=2)
            badge.pack(side="left", padx=(0, 10))
            ttk.Label(row, text=label, style="Row.TLabel", width=24).pack(side="left")
            ttk.Label(row, text=detail_txt, style="Mono.TLabel").pack(side="right")

        # Motor Wiring Reference Card
        card2 = ttk.Frame(self, style="Card.TFrame", padding=14)
        card2.pack(fill="both", expand=True, padx=16, pady=(4, 8))
        ttk.Label(card2, text="Hardware Servo Wiring & Zero-Offset Order (14 Actuators)", style="Sec.TLabel").pack(anchor="w", pady=(0, 8))

        for id_l, name_l, id_r, name_r in MOTORS:
            mrow = ttk.Frame(card2, style="Card.TFrame")
            mrow.pack(fill="x", pady=2)
            ttk.Label(mrow, text=f"ID {id_l:>2} :  {name_l:<18}", style="Mono.TLabel").pack(side="left", expand=True, anchor="w")
            ttk.Label(mrow, text=f"ID {id_r:>2} :  {name_r:<18}", style="Mono.TLabel").pack(side="left", expand=True, anchor="w")

        with open(os.path.join(duck_dir, "PREFLIGHT_REPORT.txt"), "w") as f:
            f.write("\n".join(report_lines))

        # Close Button
        btn_frame = ttk.Frame(self, padding=(16, 4, 16, 14))
        btn_frame.pack(fill="x")
        ttk.Button(btn_frame, text="Close Diagnostics", command=self.destroy).pack(fill="x")

if __name__ == "__main__":
    app = PreflightWindow()
    app.mainloop()
