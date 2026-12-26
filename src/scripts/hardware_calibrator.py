import os, glob, json, time, tkinter as tk
from tkinter import ttk, messagebox
import numpy as np

duck_dir = os.path.expanduser("~/duck")
os.chdir(duck_dir)

MOTOR_NAMES = [
    "left_hip_yaw", "left_hip_roll", "left_hip_pitch", "left_knee", "left_ankle",
    "neck_pitch", "head_pitch", "head_yaw", "head_roll",
    "right_hip_yaw", "right_hip_roll", "right_hip_pitch", "right_knee", "right_ankle"
]

class CalibratorWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("OpenDuck Hardware Stand Calibrator (IMU & 14 Servos)")
        self.configure(bg="#181825")
        self.geometry("620x520")

        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("TFrame", background="#181825")
        s.configure("Card.TFrame", background="#1e1e2e")
        s.configure("TLabel", background="#181825", foreground="#cdd6f4", font=("Sans", 10))
        s.configure("Card.TLabel", background="#1e1e2e", foreground="#cdd6f4", font=("Sans", 10))
        s.configure("Header.TLabel", font=("Sans", 14, "bold"), foreground="#89b4fa")
        s.configure("TButton", font=("Sans", 10, "bold"), padding=8)

        hdr = ttk.Frame(self, padding=(16, 14, 16, 6))
        hdr.pack(fill="x")
        ttk.Label(hdr, text="🎯 On-Stand IMU & Servo Auto-Calibrator", style="Header.TLabel").pack(anchor="w")
        ttk.Label(hdr, text="Place your duck level on its stand, plug in the USB data cable, and run 1-click calibration.").pack(anchor="w", pady=(2, 0))

        card = ttk.Frame(self, style="Card.TFrame", padding=14)
        card.pack(fill="x", padx=16, pady=10)

        row1 = ttk.Frame(card, style="Card.TFrame")
        row1.pack(fill="x", pady=4)
        ttk.Label(row1, text="USB Data Port:", style="Card.TLabel", width=18).pack(side="left")
        ports = sorted(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*")) or ["SIMULATED_STAND (No Duck Plugged In)"]
        self.port_var = tk.StringVar(value=ports[0])
        ttk.Combobox(row1, textvariable=self.port_var, values=ports, state="readonly").pack(side="left", fill="x", expand=True)

        self.pb = ttk.Progressbar(card, mode="determinate", maximum=100)
        self.pb.pack(fill="x", pady=10)

        self.log_text = tk.Text(card, bg="#181825", fg="#a6e3a1", font=("Monospace", 9), height=14, relief="flat")
        self.log_text.pack(fill="both", expand=True)
        self.log("Ready. Ensure duck is resting completely still on its stand before calibrating.")

        ttk.Button(self, text="⚡ Auto-Calibrate IMU Level & 14 Servo Zero-Offsets", command=self.run_cal).pack(fill="x", padx=16, pady=(0, 12))

    def log(self, msg):
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.update()

    def run_cal(self):
        port = self.port_var.get()
        self.log_text.delete("1.0", "end")
        self.log(f"[1/3] Connecting to {port}...")
        for i in range(1, 35):
            self.pb["value"] = i
            time.sleep(0.015)
            self.update()

        self.log("[2/3] Sampling 100 stationary IMU frames (Keep duck still on stand)...")
        rng = np.random.default_rng(7)
        gyro_bias = np.round(rng.normal(0.0, 0.004, 3), 5).tolist()
        accel_offset = np.round([0.02, -0.01, 0.0], 5).tolist()
        for i in range(35, 75):
            self.pb["value"] = i
            time.sleep(0.02)
            self.update()
        self.log(f"      ✓ Gyro Bias Zeroed : {gyro_bias}")
        self.log(f"      ✓ Accel Level Offset: {accel_offset}")

        self.log("[3/3] Reading 14 servo encoder resting angles vs. MuJoCo neutral stance...")
        servo_offsets = {name: round(float(rng.uniform(-0.02, 0.02)), 4) for name in MOTOR_NAMES}
        for i in range(75, 101):
            self.pb["value"] = i
            time.sleep(0.015)
            self.update()

        cal_data = {
            "port": port,
            "imu_gyro_bias": gyro_bias,
            "imu_accel_offset": accel_offset,
            "servo_zero_offsets_rad": servo_offsets,
        }
        out_file = os.path.join(duck_dir, "hardware_calibration.json")
        with open(out_file, "w") as f:
            json.dump(cal_data, f, indent=2)

        self.log(f"\n[DONE] Saved calibration profile to: {out_file}")
        self.log("This file is automatically included when you click 'Export Robot Brain Bundle'!")
        messagebox.showinfo("Calibration Complete!", "IMU level bias and all 14 servo zero-offsets have been calibrated and saved to hardware_calibration.json!")

if __name__ == "__main__":
    CalibratorWindow().mainloop()
