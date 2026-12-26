import os, json, shutil, glob, datetime, tkinter as tk
from tkinter import filedialog, messagebox

root = tk.Tk()
root.withdraw()

duck_dir = os.path.expanduser("~/duck")
os.chdir(duck_dir)

media_dir = f"/media/{os.environ.get('USER', 'robot')}"
init_dir = media_dir if os.path.isdir(media_dir) else os.path.expanduser("~")

dest = filedialog.askdirectory(title="Select USB Drive or Folder for Robot Brains", initialdir=init_dir)
if not dest:
    exit(0)

stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
bundle = os.path.join(dest, f"OpenDuck_Brains_{stamp}")
os.makedirs(bundle, exist_ok=True)

skills = ["standing", "walking_flat", "walking_rough", "dock_return", "happy_dance"]
manifest = {"exported_at": stamp, "skills": {}}
summary = []

for s in skills:
    files = glob.glob(f"checkpoints/{s}/*.onnx")
    if files:
        best = max(files, key=lambda f: int(os.path.basename(f).replace(".onnx", "").split("_")[-1]))
        step = int(os.path.basename(best).replace(".onnx", "").split("_")[-1])
        shutil.copy2(best, os.path.join(bundle, f"{s}.onnx"))
        manifest["skills"][s] = {"file": f"{s}.onnx", "steps": step}
        summary.append(f"  ✓ {s}.onnx ({step:,} steps)")

if not summary:
    messagebox.showwarning("No Brains Yet", "No trained .onnx files found yet. Train a behavior first!")
    exit(0)

if os.path.exists("hardware_calibration.json"):
    shutil.copy2("hardware_calibration.json", os.path.join(bundle, "hardware_calibration.json"))
    summary.append("  ✓ hardware_calibration.json (IMU & Servo Offsets)")
with open(os.path.join(bundle, "manifest.json"), "w") as f:
    json.dump(manifest, f, indent=2)

with open(os.path.join(bundle, "install_to_robot.sh"), "w") as f:
    f.write('#!/bin/bash\nDIR="$(cd "$(dirname "$0")" && pwd)"\nTARGET="${1:-$HOME/Open_Duck_Mini/policies}"\nmkdir -p "$TARGET"\ncp -v "$DIR"/*.onnx "$TARGET/"\necho "Installed all brains to $TARGET"\n')
os.chmod(os.path.join(bundle, "install_to_robot.sh"), 0o755)

messagebox.showinfo("Export Complete!", f"Saved to:\n{bundle}\n\n" + "\n".join(summary))
