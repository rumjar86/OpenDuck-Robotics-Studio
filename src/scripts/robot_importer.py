import os, glob, json, shutil, subprocess, threading, tkinter as tk
from tkinter import ttk, filedialog, messagebox
import mujoco

duck_dir = os.path.expanduser("~/duck")
os.chdir(duck_dir)

GITHUB_CATALOG = {
    "Open MicroDuck (Bipedal Micro Robot)": ("https://github.com", "", "open_microduck"),
    "Unitree Go2 Quadruped (MuJoCo Menagerie)": ("https://github.com", "unitree_go2", "unitree_go2"),
    "Unitree G1 Humanoid (MuJoCo Menagerie)": ("https://github.com", "unitree_g1", "unitree_g1"),
    "Unitree H1 Humanoid (MuJoCo Menagerie)": ("https://github.com", "unitree_h1", "unitree_h1"),
    "Booster T1 Humanoid (MuJoCo Menagerie)": ("https://github.com", "booster_t1", "booster_t1"),
    "Berkeley Humanoid (MuJoCo Menagerie)": ("https://github.com", "berkeley_humanoid", "berkeley_humanoid"),
    "Boston Dynamics Spot (MuJoCo Menagerie)": ("https://github.com", "boston_dynamics_spot", "bd_spot"),
    "Franka Emika Panda Arm (MuJoCo Menagerie)": ("https://github.com", "franka_emika_panda", "franka_panda"),
}

class RobotImporter(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("OpenDuck Studio — Multi-Robot Import Wizard")
        self.configure(bg="#181825")
        self.geometry("650x550")

        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("TFrame", background="#181825")
        s.configure("Card.TFrame", background="#1e1e2e")
        s.configure("TLabel", background="#181825", foreground="#cdd6f4", font=("Sans", 10))
        s.configure("Card.TLabel", background="#1e1e2e", foreground="#cdd6f4", font=("Sans", 10))
        s.configure("Header.TLabel", font=("Sans", 14, "bold"), foreground="#89b4fa")
        s.configure("TButton", font=("Sans", 10, "bold"), padding=8)
        s.configure("TNotebook", background="#181825", borderwidth=0)
        s.configure("TNotebook.Tab", padding=[12, 6], font=("Sans", 10, "bold"))

        hdr = ttk.Frame(self, padding=(16, 14, 16, 6))
        hdr.pack(fill="x")
        ttk.Label(hdr, text="🤖 Multi-Robot Import Wizard", style="Header.TLabel").pack(anchor="w")
        ttk.Label(hdr, text="Download community robots directly from GitHub or import local .xml / .urdf folders.").pack(anchor="w", pady=(2, 0))

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=16, pady=8)

        tab_gh = ttk.Frame(nb, padding=12)
        nb.add(tab_gh, text="  🌐 Download From GitHub  ")
        gh_card = ttk.Frame(tab_gh, style="Card.TFrame", padding=12)
        gh_card.pack(fill="both", expand=True)

        ttk.Label(gh_card, text="1. Choose a Community Robot Project:", style="Card.TLabel").pack(anchor="w", pady=(0, 4))
        self.gh_choice = tk.StringVar(value=list(GITHUB_CATALOG.keys())[0])
        gh_box = ttk.Combobox(gh_card, textvariable=self.gh_choice, values=list(GITHUB_CATALOG.keys()), state="readonly")
        gh_box.pack(fill="x", pady=(0, 10))
        gh_box.bind("<<ComboboxSelected>>", self.on_gh_select)

        ttk.Label(gh_card, text="Or Paste Any Custom GitHub Repo URL (.git):", style="Card.TLabel").pack(anchor="w", pady=(0, 4))
        self.custom_url = tk.StringVar(value=GITHUB_CATALOG[self.gh_choice.get()][0])
        ttk.Entry(gh_card, textvariable=self.custom_url).pack(fill="x", pady=(0, 10))

        r_sub = ttk.Frame(gh_card, style="Card.TFrame")
        r_sub.pack(fill="x", pady=(0, 10))
        ttk.Label(r_sub, text="Subfolder (optional):", style="Card.TLabel", width=18).pack(side="left")
        self.sub_var = tk.StringVar(value=GITHUB_CATALOG[self.gh_choice.get()][1])
        ttk.Entry(r_sub, textvariable=self.sub_var, width=22).pack(side="left", padx=(0, 10))
        ttk.Label(r_sub, text="Save As:", style="Card.TLabel").pack(side="left")
        self.gh_name_var = tk.StringVar(value=GITHUB_CATALOG[self.gh_choice.get()][2])
        ttk.Entry(r_sub, textvariable=self.gh_name_var, width=18).pack(side="left", fill="x", expand=True, padx=(4, 0))

        self.gh_log = tk.Text(gh_card, bg="#181825", fg="#a6e3a1", font=("Monospace", 9), height=9, relief="flat")
        self.gh_log.pack(fill="both", expand=True, pady=(4, 8))
        self.gh_log.insert("1.0", "Select a robot above and click 'Download & Import Into Studio'!")

        self.dl_btn = ttk.Button(gh_card, text="⬇️ Download & Auto-Import Into Studio", command=self.start_gh_download)
        self.dl_btn.pack(fill="x")

        tab_loc = ttk.Frame(nb, padding=12)
        nb.add(tab_loc, text="  📁 Local File / Folder  ")
        card = ttk.Frame(tab_loc, style="Card.TFrame", padding=12)
        card.pack(fill="both", expand=True)

        r1 = ttk.Frame(card, style="Card.TFrame")
        r1.pack(fill="x", pady=4)
        ttk.Label(r1, text="Robot Name (ID):", style="Card.TLabel", width=18).pack(side="left")
        self.name_var = tk.StringVar(value="custom_robot_v1")
        ttk.Entry(r1, textvariable=self.name_var).pack(side="left", fill="x", expand=True)

        r2 = ttk.Frame(card, style="Card.TFrame")
        r2.pack(fill="x", pady=6)
        ttk.Button(r2, text="📄 Browse Model File (.xml / .urdf)", command=self.browse_file).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(r2, text="📁 Browse Robot Folder (With Meshes)", command=self.browse_folder).pack(side="left", fill="x", expand=True, padx=(4, 0))

        self.path_var = tk.StringVar(value="No file or folder selected yet.")
        ttk.Label(card, textvariable=self.path_var, style="Card.TLabel", foreground="#94e2d5").pack(anchor="w", pady=4)

        self.info_box = tk.Text(card, bg="#181825", fg="#a6e3a1", font=("Monospace", 9), height=10, relief="flat")
        self.info_box.pack(fill="both", expand=True, pady=6)
        self.info_box.insert("1.0", "Select a local robot .xml/.urdf file or folder above to inspect its joints and actuators.")

        ttk.Button(card, text="✅ Import Local Robot Into Studio", command=self.import_robot).pack(fill="x")
        self.selected_xml = None
        self.selected_folder = None

    def on_gh_select(self, _=None):
        url, sub, rname = GITHUB_CATALOG[self.gh_choice.get()]
        self.custom_url.set(url)
        self.sub_var.set(sub)
        self.gh_name_var.set(rname)

    def log_gh(self, msg):
        self.after(0, lambda: (self.gh_log.insert("end", msg + "\n"), self.gh_log.see("end")))

    def start_gh_download(self):
        self.dl_btn.configure(state="disabled")
        self.gh_log.delete("1.0", "end")
        threading.Thread(target=self._download_worker, daemon=True).start()

    def _download_worker(self):
        url = self.custom_url.get().strip()
        sub = self.sub_var.get().strip()
        rname = "".join(c for c in self.gh_name_var.get().strip() if c.isalnum() or c in ("_", "-"))
        tmp_dir = "/tmp/openduck_gh_import"
        shutil.rmtree(tmp_dir, ignore_errors=True)
        try:
            self.log_gh(f"[1/3] Downloading from {url}...")
            if sub:
                subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse", url, tmp_dir], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(["git", "-C", tmp_dir, "sparse-checkout", "set", sub], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                src_folder = os.path.join(tmp_dir, sub)
            else:
                subprocess.run(["git", "clone", "--depth", "1", url, tmp_dir], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                src_folder = tmp_dir
            self.log_gh("[2/3] Scanning for MuJoCo XML / URDF robot models...")
            dest_dir = os.path.join(duck_dir, "playground", rname)
            xmls_dir = os.path.join(dest_dir, "xmls")
            os.makedirs(xmls_dir, exist_ok=True)
            if os.path.isdir(src_folder):
                for item in os.listdir(src_folder):
                    if item == ".git":
                        continue
                    s = os.path.join(src_folder, item)
                    d = os.path.join(xmls_dir, item)
                    shutil.copytree(s, d, dirs_exist_ok=True) if os.path.isdir(s) else shutil.copy2(s, d)
            cands = glob.glob(os.path.join(xmls_dir, "**/*.xml"), recursive=True) + glob.glob(os.path.join(xmls_dir, "**/*.urdf"), recursive=True)
            scene_cands = [c for c in cands if "scene" in os.path.basename(c).lower()] or cands
            entry_xml = os.path.basename(scene_cands[0]) if scene_cands else "unknown.xml"
            with open(os.path.join(dest_dir, "robot_profile.json"), "w") as f:
                json.dump({"robot_name": rname, "source_url": url, "entry_xml": entry_xml}, f, indent=2)
            self.log_gh(f"[3/3] ✓ Imported [{rname}] successfully! (Entry: {entry_xml})")
            self.after(0, lambda: messagebox.showinfo("Import Complete!", f"[{rname}] was downloaded and added to your Studio!"))
        except Exception as e:
            self.log_gh(f"[ERROR] Download failed: {e}")
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            self.after(0, lambda: self.dl_btn.configure(state="normal"))

    def browse_file(self):
        fpath = filedialog.askopenfilename(title="Select Robot MJCF (.xml) or URDF (.urdf)", filetypes=[("Robot Models", "*.xml *.urdf"), ("All Files", "*.*")])
        if fpath:
            self.selected_xml = fpath
            self.selected_folder = os.path.dirname(fpath)
            self.name_var.set(os.path.splitext(os.path.basename(fpath))[0].replace(" ", "_").lower())
            self.inspect_model(fpath)

    def browse_folder(self):
        dpath = filedialog.askdirectory(title="Select Robot Folder Containing XML/URDF & Meshes")
        if dpath:
            self.selected_folder = dpath
            self.name_var.set(os.path.basename(dpath).replace(" ", "_").lower())
            cands = glob.glob(os.path.join(dpath, "**/*.xml"), recursive=True) + glob.glob(os.path.join(dpath, "**/*.urdf"), recursive=True)
            scene_cands = [c for c in cands if "scene" in os.path.basename(c).lower()] or cands
            if not scene_cands:
                messagebox.showwarning("No Model Found", "No .xml or .urdf files were found inside that folder.")
                return
            self.selected_xml = scene_cands[0]
            self.inspect_model(self.selected_xml)

    def inspect_model(self, xml_path):
        self.path_var.set(f"Selected: {xml_path}")
        self.info_box.delete("1.0", "end")
        try:
            m = mujoco.MjModel.from_xml_path(xml_path)
            act_names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i) or f"act_{i}" for i in range(m.nu)]
            self.info_box.insert("1.0", f"✓ MuJoCo Validation Passed!\n  • Actuators ({m.nu}): {act_names}\n  • Joints ({m.njnt}) | Sensors ({m.nsensor})\n\nReady to import into playground/{self.name_var.get()}/")
        except Exception as e:
            self.info_box.insert("1.0", f"⚠ Model Warning: {e}")

    def import_robot(self):
        if not self.selected_xml:
            messagebox.showwarning("Select a Model", "Please browse to a robot .xml/.urdf file or folder first.")
            return
        rname = "".join(c for c in self.name_var.get().strip() if c.isalnum() or c in ("_", "-"))
        dest_dir = os.path.join(duck_dir, "playground", rname)
        xmls_dir = os.path.join(dest_dir, "xmls")
        os.makedirs(xmls_dir, exist_ok=True)
        if self.selected_folder and os.path.isdir(self.selected_folder):
            for item in os.listdir(self.selected_folder):
                s = os.path.join(self.selected_folder, item)
                d = os.path.join(xmls_dir, item)
                shutil.copytree(s, d, dirs_exist_ok=True) if os.path.isdir(s) else shutil.copy2(s, d)
        with open(os.path.join(dest_dir, "robot_profile.json"), "w") as f:
            json.dump({"robot_name": rname, "entry_xml": os.path.basename(self.selected_xml)}, f, indent=2)
        messagebox.showinfo("Robot Imported!", f"[{rname}] has been added to your Studio's Robot Platform dropdown!")
        self.destroy()

if __name__ == "__main__":
    RobotImporter().mainloop()
