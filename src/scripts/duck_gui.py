import webbrowser
from mini_preview import LiveMiniPreview
import os, json, subprocess, glob, tkinter as tk
from tkinter import ttk, messagebox

DUCK_DIR = os.path.expanduser("~/duck")
CONFIG_PATH = os.path.join(DUCK_DIR, "studio_config.json")
os.chdir(DUCK_DIR)

BEHAVIORS = [
    ("standing", "1. Standing & Balance (Core Foundation)"),
    ("walking_flat", "2. Walking & Steering (Flat Ground)"),
    ("walking_rough", "3. Uneven / Rough Terrain Walking"),
    ("dock_return", "4. Return to Charging Dock (Auto-Homing)"),
    ("happy_dance", "5. Expressive Happy Dance & Sway"),
]

def get_best_step(folder):
    files = glob.glob(f"{folder}/*.onnx")
    if not files:
        return 0, None
    best = max(files, key=lambda f: int(os.path.basename(f).replace(".onnx", "").split("_")[-1]))
    step = int(os.path.basename(best).replace(".onnx", "").split("_")[-1])
    return step, best

def get_latest_reward(folder):
    rfile = os.path.join(folder, "latest_reward.txt")
    if os.path.exists(rfile):
        try:
            with open(rfile) as f:
                parts = f.read().strip().split(":")
                if len(parts) == 2:
                    return f"Reward: {float(parts[1]):>6.1f}"
        except Exception:
            pass
    return "Reward:   --  "

def get_gpu_telemetry():
    try:
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=temperature.gpu,utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=1
        )
        if res.returncode == 0:
            temp, util, mem_u, mem_t = [x.strip() for x in res.stdout.strip().split(",")]
            return f"MX130 GPU: {temp}°C  |  Load: {util}%  |  VRAM: {mem_u}/{mem_t} MB"
    except Exception:
        pass
    return "MX130 GPU: Telemetry Active"

class RoboticsStudio(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("OpenDuck Robotics Studio v3.0")
        self.configure(bg="#181825")
        self.load_cfg()

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#181825")
        style.configure("Card.TFrame", background="#1e1e2e", relief="flat")
        style.configure("TLabel", background="#181825", foreground="#cdd6f4", font=("Sans", 10))
        style.configure("Card.TLabel", background="#1e1e2e", foreground="#cdd6f4", font=("Sans", 10))
        style.configure("Header.TLabel", font=("Sans", 14, "bold"), foreground="#89b4fa", background="#181825")
        style.configure("TButton", font=("Sans", 10, "bold"), padding=7)
        style.configure("Accent.TButton", font=("Sans", 10, "bold"), padding=8, background="#89b4fa", foreground="#11111b")
        style.configure("TCheckbutton", background="#1e1e2e", foreground="#cdd6f4", font=("Sans", 10))
        style.configure("TNotebook", background="#181825", borderwidth=0)
        style.configure("TNotebook.Tab", padding=[12, 6], font=("Sans", 10, "bold"))

        top = ttk.Frame(self, padding=(16, 12, 16, 6))
        top.pack(fill="x")
        ttk.Label(top, text="🦆 OpenDuck Robotics Studio v3.0", style="Header.TLabel").pack(anchor="w")

        self.status_var = tk.StringVar(value="Status: Checking...")
        self.status_lbl = ttk.Label(top, textvariable=self.status_var, font=("Sans", 10, "bold"))
        self.status_lbl.pack(anchor="w", pady=(4, 0))

        self.gpu_var = tk.StringVar(value="MX130 GPU: Checking...")
        ttk.Label(top, textvariable=self.gpu_var, foreground="#94e2d5", font=("Monospace", 9)).pack(anchor="w", pady=(2, 0))

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=14, pady=8)

        tab_train = ttk.Frame(nb, padding=12)
        nb.add(tab_train, text="  Training & 3D Lab  ")

        row_rob = ttk.Frame(tab_train)
        row_rob.pack(fill="x", pady=(0, 8))
        ttk.Label(row_rob, text="Robot Platform:", width=16).pack(side="left")
        robots = [d for d in os.listdir("playground") if os.path.isdir(f"playground/{d}") and d != "common"]
        self.robot_var = tk.StringVar(value=self.cfg.get("robot", "open_duck_mini_v2"))
        self.robot_box = ttk.Combobox(row_rob, textvariable=self.robot_var, values=robots, state="readonly")
        self.robot_box.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ttk.Button(row_rob, text="➕ Import Robot", command=lambda: subprocess.Popen(["/home/robot/duck/.venv/bin/python", "/home/robot/duck/scripts/robot_importer.py"])).pack(side="right")

        row_beh = ttk.Frame(tab_train)
        row_beh.pack(fill="x", pady=(0, 10))
        ttk.Label(row_beh, text="Behavior Skill:", width=16).pack(side="left")
        beh_labels = [b[1] for b in BEHAVIORS]
        cur_beh = next((b[1] for b in BEHAVIORS if b[0] == self.cfg.get("behavior", "standing")), beh_labels[0])
        self.beh_var = tk.StringVar(value=cur_beh)
        ttk.Combobox(row_beh, textvariable=self.beh_var, values=beh_labels, state="readonly").pack(side="left", fill="x", expand=True)

        ttk.Button(tab_train, text="▶ Start / Resume Selected Behavior Training", style="Accent.TButton", command=self.start_selected).pack(fill="x", pady=3)
        ttk.Button(tab_train, text="🧬 Seed Selected Skill From Best Walking Brain", command=self.seed_selected).pack(fill="x", pady=3)
        ttk.Button(tab_train, text="🦆 Watch Selected Behavior in 3D MuJoCo", command=self.watch_selected).pack(fill="x", pady=3)
        ttk.Button(tab_train, text="📦 Export Robot Brain Bundle (USB / Robot)", command=lambda: subprocess.Popen(["/usr/bin/python3", "/home/robot/duck/scripts/export_bundle.py"])).pack(fill="x", pady=3)
        ttk.Button(tab_train, text="🛡️ Real-World Pre-Flight Check (Anti-Spaz Test)", command=lambda: subprocess.Popen(["/home/robot/duck/.venv/bin/python", "/home/robot/duck/scripts/preflight_check.py"])).pack(fill="x", pady=3)
        ttk.Button(tab_train, text="🌙 Overnight Curriculum Auto-Sequencer", command=lambda: subprocess.Popen(["/usr/bin/python3", "/home/robot/duck/scripts/curriculum_queue.py"])).pack(fill="x", pady=3)
        ttk.Button(tab_train, text="🎯 On-Stand IMU & Servo Auto-Calibrator", command=lambda: subprocess.Popen(["/home/robot/duck/.venv/bin/python", "/home/robot/duck/scripts/hardware_calibrator.py"])).pack(fill="x", pady=3)
        ttk.Button(tab_train, text="⏹ Stop Training Safely (Keeps Top 3 Checkpoints)", command=self.stop_train).pack(fill="x", pady=3)

        ttk.Separator(tab_train, orient="horizontal").pack(fill="x", pady=8)

        # Live Mini-Preview Viewport with Low-RAM Toggle
        prev_bar = ttk.Frame(tab_train)
        prev_bar.pack(fill="x", pady=(2, 4))
        self.chk_prev = tk.BooleanVar(value=self.cfg.get("enable_mini_preview", False))
        ttk.Checkbutton(prev_bar, text="🎥 Live 3D Mini-Preview (Uncheck for Low-RAM / Max Speed Mode)", variable=self.chk_prev, command=self.toggle_preview).pack(side="left")

        self.previewer = LiveMiniPreview(tab_train, width=340, height=200)
        if self.chk_prev.get():
            self.previewer.set_skill(self.get_selected_key())
            self.previewer.start()

        self.prog_var = tk.StringVar()
        ttk.Label(tab_train, textvariable=self.prog_var, foreground="#f9e2af", font=("Monospace", 9)).pack(anchor="w")

        tab_env = ttk.Frame(nb, padding=12)
        nb.add(tab_env, text="  Environment & Accessories  ")

        card = ttk.Frame(tab_env, style="Card.TFrame", padding=12)
        card.pack(fill="both", expand=True)

        self.chk_pushes = tk.BooleanVar(value=self.cfg.get("enable_pushes", True))
        ttk.Checkbutton(card, text="Enable Random Shoves & Balance Disturbances", variable=self.chk_pushes).pack(anchor="w", pady=3)

        row_push = ttk.Frame(card, style="Card.TFrame")
        row_push.pack(fill="x", padx=20, pady=(0, 8))
        ttk.Label(row_push, text="Push Force Multiplier:", style="Card.TLabel").pack(side="left")
        self.sld_push = tk.Scale(row_push, from_=0.2, to=2.0, resolution=0.1, orient="horizontal", bg="#1e1e2e", fg="#cdd6f4", highlightthickness=0)
        self.sld_push.set(self.cfg.get("push_strength", 1.0))
        self.sld_push.pack(side="right", fill="x", expand=True, padx=(10, 0))

        self.chk_fric = tk.BooleanVar(value=self.cfg.get("enable_friction_rand", True))
        ttk.Checkbutton(card, text="Carpet-to-Tiles Floor Grip Randomization (0.45 – 1.0)", variable=self.chk_fric).pack(anchor="w", pady=3)

        self.chk_noise = tk.BooleanVar(value=self.cfg.get("enable_sensor_noise", True))
        ttk.Checkbutton(card, text="Real-World IMU Sensor Noise & Joint Jitter", variable=self.chk_noise).pack(anchor="w", pady=3)

        self.chk_backlash = tk.BooleanVar(value=self.cfg.get("enable_backlash", True))
        ttk.Checkbutton(card, text="Servo Gear Backlash Simulation (Anti-Spaz Sim-to-Real)", variable=self.chk_backlash).pack(anchor="w", pady=3)

        self.chk_autoreset = tk.BooleanVar(value=self.cfg.get("auto_reset_viewer", True))
        ttk.Checkbutton(card, text="Auto-Reset Duck Upright on Fall (3D Viewer)", variable=self.chk_autoreset).pack(anchor="w", pady=3)

        row_pay = ttk.Frame(card, style="Card.TFrame")
        row_pay.pack(fill="x", pady=(8, 8))
        ttk.Label(row_pay, text="Accessory / Battery Payload (kg):", style="Card.TLabel").pack(side="left")
        self.sld_payload = tk.Scale(row_pay, from_=0.0, to=0.5, resolution=0.05, orient="horizontal", bg="#1e1e2e", fg="#cdd6f4", highlightthickness=0)
        self.sld_payload.set(self.cfg.get("accessory_payload_kg", 0.0))
        self.sld_payload.pack(side="right", fill="x", expand=True, padx=(10, 0))

        ttk.Button(card, text="💾 Save Environment & Accessory Settings", command=self.save_cfg_ui).pack(fill="x", pady=(8, 0))

        # TAB 3: Community Robotics Projects Hub
        tab_hub = ttk.Frame(nb, padding=12)
        nb.add(tab_hub, text="  🌐 Community Robotics Hub  ")
        hub_card = ttk.Frame(tab_hub, style="Card.TFrame", padding=12)
        hub_card.pack(fill="both", expand=True)
        ttk.Label(hub_card, text="Open-Source Robot Platforms & MuJoCo Model Libraries", foreground="#89b4fa", background="#1e1e2e", font=("Sans", 11, "bold")).pack(anchor="w", pady=(0, 8))

        projects = [
            ("🦆 Open Duck Mini v2 (Official Hardware & Runtime)", "https://github.com"),
            ("🐣 Open MicroDuck (Compact Palm-Sized Bipedal Duck)", "https://github.com"),
            ("🎮 Open Duck Playground (MJX RL Training Environments)", "https://github.com"),
            ("🤖 Google DeepMind MuJoCo Playground (Go1, Go2, Humanoids, Arms)", "https://github.com"),
            ("🤗 Hugging Face LeRobot (Open-Source Arms & Mobile Bots)", "https://github.com"),
            ("📦 MuJoCo Menagerie (50+ Ready-to-Import Robot XML Models)", "https://github.com"),
        ]
        for title, url in projects:
            prow = ttk.Frame(hub_card, style="Card.TFrame")
            prow.pack(fill="x", pady=4)
            ttk.Label(prow, text=title, style="Card.TLabel").pack(side="left")
            ttk.Button(prow, text="Open Page ↗", command=lambda u=url: webbrowser.open(u)).pack(side="right")

        self.refresh_stats()

    def load_cfg(self):
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r") as f:
                self.cfg = json.load(f)
        else:
            self.cfg = {}

    def save_cfg_ui(self):
        beh_key = self.get_selected_key()
        self.cfg.update({
            "robot": self.robot_var.get(),
            "behavior": beh_key,
            "enable_pushes": self.chk_pushes.get(),
            "push_strength": float(self.sld_push.get()),
            "enable_friction_rand": self.chk_fric.get(),
            "enable_sensor_noise": self.chk_noise.get(),
            "enable_backlash": self.chk_backlash.get(),
            "auto_reset_viewer": self.chk_autoreset.get(),
            "accessory_payload_kg": float(self.sld_payload.get()),
        })
        with open(CONFIG_PATH, "w") as f:
            json.dump(self.cfg, f, indent=2)
        messagebox.showinfo("Saved", "Studio settings saved! New training runs will use these exact physics & accessory settings.")

    def toggle_preview(self):
        self.cfg["enable_mini_preview"] = self.chk_prev.get()
        with open(CONFIG_PATH, "w") as f:
            json.dump(self.cfg, f, indent=2)
        if self.chk_prev.get():
            self.previewer.set_skill(self.get_selected_key())
            self.previewer.start()
        else:
            self.previewer.stop()

    def get_selected_key(self):
        return next((b[0] for b in BEHAVIORS if b[1] == self.beh_var.get()), "standing")

    def start_selected(self):
        self.save_cfg_ui()
        beh_key = self.get_selected_key()
        self.stop_train()
        cmd = ["xfce4-terminal", "-e", f"{os.path.expanduser('~/duck/scripts/train_studio.sh')} {beh_key}"]
        subprocess.Popen(cmd)

    def seed_selected(self):
        env = os.environ.copy()
        env["SEED_TARGET_SKILL"] = self.get_selected_key()
        subprocess.Popen(["/usr/bin/python3", "/home/robot/duck/scripts/seed_brain.py"], env=env)

    def watch_selected(self):
        beh_key = self.get_selected_key()
        folder = f"checkpoints/{beh_key}"
        subprocess.Popen(["xfce4-terminal", "-e", f"{os.path.expanduser('~/duck/scripts/watch_duck.sh')} {folder}"])

    def stop_train(self):
        subprocess.run(["pkill", "-f", "runner.py"], stderr=subprocess.DEVNULL)
        subprocess.run(["pkill", "-f", "train_studio.sh"], stderr=subprocess.DEVNULL)
        subprocess.run(["pkill", "-f", "train_standing.sh"], stderr=subprocess.DEVNULL)
        subprocess.run(["pkill", "-f", "train_walking.sh"], stderr=subprocess.DEVNULL)

    def refresh_stats(self):
        lines = ["Saved Skill Progress (Auto-keeps Top 3 Checkpoints):"]
        for key, label in BEHAVIORS:
            step, _ = get_best_step(f"checkpoints/{key}")
            rew = get_latest_reward(f"checkpoints/{key}")
            short_name = label.split(". ")[1].split(" (")[0]
            lines.append(f"  • {short_name:<25}: {step:>10,} steps  |  {rew}")
        self.prog_var.set("\n".join(lines))
        if hasattr(self, "previewer") and self.chk_prev.get():
            self.previewer.set_skill(self.get_selected_key())
        self.gpu_var.set(get_gpu_telemetry())
        self.robot_box["values"] = [d for d in os.listdir("playground") if os.path.isdir(f"playground/{d}") and d != "common"]

        res = subprocess.run(["pgrep", "-af", "runner.py"], capture_output=True, text=True)
        if res.returncode == 0:
            active = "RUNNING"
            for key, _ in BEHAVIORS:
                if key in res.stdout:
                    active = f"RUNNING — {key.upper()}"
                    break
            self.status_var.set(f"Status: {active} (Auto-Resume Active)")
            self.status_lbl.configure(foreground="#a6e3a1")
        else:
            self.status_var.set("Status: Idle (Ready)")
            self.status_lbl.configure(foreground="#f9e2af")

        self.after(2000, self.refresh_stats)

if __name__ == "__main__":
    app = RoboticsStudio()
    app.mainloop()
