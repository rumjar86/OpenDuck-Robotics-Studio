import os, glob, shutil, datetime, tkinter as tk
from tkinter import messagebox

root = tk.Tk()
root.withdraw()

duck_dir = os.path.expanduser("~/duck")
os.chdir(duck_dir)

target_skill = os.environ.get("SEED_TARGET_SKILL", "")
if not target_skill or target_skill in ("standing", "walking_flat"):
    messagebox.showinfo("Select a Target Skill", "First select '3. Rough Terrain', '4. Return to Charging Dock', or '5. Happy Dance' in the Behavior dropdown, then click Seed!")
    exit(0)

walk_dirs = [d for d in glob.glob("checkpoints/walking_flat/*_*") if os.path.isdir(d)]
if not walk_dirs:
    messagebox.showwarning("No Walking Brain Yet", "Train '2. Walking & Steering (Flat Ground)' first (at least 40M+ steps) so there is a walking brain to clone!")
    exit(0)

best_dir = max(walk_dirs, key=lambda d: int(os.path.basename(d).split("_")[-1]))
step = int(os.path.basename(best_dir).split("_")[-1])
best_onnx = best_dir + ".onnx"

out_dir = f"checkpoints/{target_skill}"
os.makedirs(out_dir, exist_ok=True)

# Clean any early 0-step checkpoints in target folder before seeding
for old in glob.glob(f"{out_dir}/*_*"):
    if os.path.isdir(old):
        shutil.rmtree(old, ignore_errors=True)
    else:
        os.remove(old)

stamp = datetime.datetime.now().strftime("%Y_%m_%d_%H%M%S")
new_base = os.path.join(out_dir, f"{stamp}_{step}")
shutil.copytree(best_dir, new_base)
if os.path.exists(best_onnx):
    shutil.copy2(best_onnx, new_base + ".onnx")

messagebox.showinfo(
    "Brain Cloned Successfully!",
    f"Cloned your {step:,}-step Walking brain into [{target_skill}]!\n\n"
    f"Click '▶ Start / Resume Selected Behavior Training' now—your duck will start out already knowing how to walk!"
)
