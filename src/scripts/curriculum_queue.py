import os, glob, shutil, datetime, subprocess, tkinter as tk
from tkinter import ttk, messagebox

duck_dir = os.path.expanduser("~/duck")
os.chdir(duck_dir)

PRESETS = {
    "default": ("100000000", "120000000", "160000000", "200000000", "160000000"),
    "polished": ("140000000", "180000000", "230000000", "260000000", "220000000"),
    "ultra": ("180000000", "250000000", "300000000", "300000000", "280000000"),
}

def get_best_step(skill):
    files = glob.glob(f"checkpoints/{skill}/*.onnx")
    if not files:
        return 0
    return max(int(os.path.basename(f).replace(".onnx", "").split("_")[-1]) for f in files)

def seed_from_walk(target):
    walk_dirs = [d for d in glob.glob("checkpoints/walking_flat/*_*") if os.path.isdir(d)]
    if not walk_dirs:
        return False
    best_dir = max(walk_dirs, key=lambda d: int(os.path.basename(d).split("_")[-1]))
    step = int(os.path.basename(best_dir).split("_")[-1])
    out_dir = f"checkpoints/{target}"
    os.makedirs(out_dir, exist_ok=True)
    if get_best_step(target) >= step:
        return True
    for old in glob.glob(f"{out_dir}/*_*"):
        shutil.rmtree(old, ignore_errors=True) if os.path.isdir(old) else os.remove(old)
    stamp = datetime.datetime.now().strftime("%Y_%m_%d_%H%M%S")
    new_base = os.path.join(out_dir, f"{stamp}_{step}")
    shutil.copytree(best_dir, new_base)
    if os.path.exists(best_dir + ".onnx"):
        shutil.copy2(best_dir + ".onnx", new_base + ".onnx")
    return True

class QueueWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Overnight Curriculum Auto-Sequencer")
        self.configure(bg="#181825")
        self.geometry("600x510")
        self.running = False

        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("TFrame", background="#181825")
        s.configure("TLabel", background="#181825", foreground="#cdd6f4", font=("Sans", 10))
        s.configure("Header.TLabel", font=("Sans", 13, "bold"), foreground="#89b4fa")
        s.configure("TButton", font=("Sans", 9, "bold"), padding=7)

        f = ttk.Frame(self, padding=16)
        f.pack(fill="both", expand=True)
        ttk.Label(f, text="🌙 Overnight Curriculum Auto-Sequencer", style="Header.TLabel").pack(anchor="w")
        ttk.Label(f, text="Pick a quality preset below, then start—it trains, clones, and advances automatically!").pack(anchor="w", pady=(2, 10))

        # 3 Preset Buttons Row
        prow = ttk.Frame(f)
        prow.pack(fill="x", pady=(0, 10))
        ttk.Button(prow, text="1. Standard Default", command=lambda: self.apply_preset("default")).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(prow, text="2. Polished (Above Optimum)", command=lambda: self.apply_preset("polished")).pack(side="left", fill="x", expand=True, padx=4)
        ttk.Button(prow, text="3. Ultra-Polished (Best)", command=lambda: self.apply_preset("ultra")).pack(side="left", fill="x", expand=True, padx=(4, 0))

        self.targets = {}
        stages = [
            ("standing", "Stage 0: Finish Standing & Balance:", "100000000"),
            ("walking_flat", "Stage 1: Flat Walking Goal (Steps):", "120000000"),
            ("dock_return", "Stage 2: Auto-Seed & Train Dock Return:", "160000000"),
            ("walking_rough", "Stage 3: Auto-Seed & Train Rough Terrain:", "200000000"),
            ("happy_dance", "Stage 4: Auto-Seed & Train Happy Dance:", "160000000"),
        ]
        for key, label, default_val in stages:
            row = ttk.Frame(f)
            row.pack(fill="x", pady=4)
            ttk.Label(row, text=label, width=38).pack(side="left")
            var = tk.StringVar(value=default_val)
            ttk.Entry(row, textvariable=var, width=14).pack(side="right")
            self.targets[key] = var

        self.status_var = tk.StringVar(value="Status: Ready (Choose preset & click Start)")
        ttk.Label(f, textvariable=self.status_var, foreground="#a6e3a1", font=("Sans", 10, "bold")).pack(anchor="w", pady=12)

        ttk.Button(f, text="▶ Start Overnight Auto-Queue", command=self.start_queue).pack(fill="x", pady=4)
        ttk.Button(f, text="⏹ Stop Auto-Queue", command=self.stop_queue).pack(fill="x", pady=4)

    def apply_preset(self, name):
        vals = PRESETS[name]
        keys = ["standing", "walking_flat", "dock_return", "walking_rough", "happy_dance"]
        for k, v in zip(keys, vals):
            self.targets[k].set(v)
        self.status_var.set(f"Preset Loaded: {name.upper()} — Click Start Overnight Auto-Queue")

    def start_queue(self):
        self.running = True
        self.tick()

    def stop_queue(self):
        self.running = False
        subprocess.run(["pkill", "-f", "runner.py"], stderr=subprocess.DEVNULL)
        subprocess.run(["pkill", "-f", "train_studio.sh"], stderr=subprocess.DEVNULL)
        self.status_var.set("Status: Queue Stopped Safely")

    def tick(self):
        if not self.running:
            return
        order = ["standing", "walking_flat", "dock_return", "walking_rough", "happy_dance"]
        active_stage = None
        for skill in order:
            goal = int(self.targets[skill].get())
            cur = get_best_step(skill)
            if cur < goal:
                active_stage = (skill, cur, goal)
                break

        if not active_stage:
            self.stop_queue()
            messagebox.showinfo("Curriculum Complete!", "All overnight training stages reached their target step goals!")
            return

        skill, cur, goal = active_stage
        self.status_var.set(f"Active: [{skill}] — {cur:,} / {goal:,} steps")

        res = subprocess.run(["pgrep", "-af", "runner.py"], capture_output=True, text=True)
        if res.returncode != 0 or skill not in res.stdout:
            subprocess.run(["pkill", "-f", "runner.py"], stderr=subprocess.DEVNULL)
            subprocess.run(["pkill", "-f", "train_studio.sh"], stderr=subprocess.DEVNULL)
            if skill not in ("standing", "walking_flat"):
                seed_from_walk(skill)
            subprocess.Popen(["xfce4-terminal", "-e", f"{os.path.expanduser('~/duck/scripts/train_studio.sh')} {skill}"])

        self.after(10000, self.tick)

if __name__ == "__main__":
    QueueWindow().mainloop()
