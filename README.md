# 🦆 OpenDuck Robotics Studio (v0.1.0-alpha)

**A local GPU reinforcement-learning workstation, MuJoCo 3D simulator, sim-to-real pre-flight tester, and hardware calibration suite for [Open Duck Mini v2](https://github.com) and custom MuJoCo/URDF robots.**

![OpenDuck Robotics Studio](screenshots/studio_overview.png)

---

## ✨ Key Features

| Module | What It Does |
| :--- | :--- |
| **🎮 Multi-Skill RL Training & Auto-Resume** | Train **Standing**, **Flat Walking**, **Rough Terrain**, **Return to Charging Dock (+ Low Squat)**, and **Happy Dance (Feet + Head/Neck)** with automatic checkpoint recovery and SSD cleanup (keeps top 3 checkpoints per skill). |
| **🌙 Overnight Curriculum Auto-Sequencer** | One-click quality presets (**Standard**, **Polished**, **Ultra-Polished**) that train Walking to target steps, clone the walking brain into new skills (`🧬 Seed From Best Walking Brain`), and advance automatically while you sleep. |
| **🎥 Embedded Live 3D Mini-Preview (Low-RAM Mode)** | Real-time `340x200` MuJoCo viewport that hot-reloads new `.onnx` brains as they train—with a 1-click toggle to disable on low-RAM laptops. |
| **⚙️ Sim-to-Real Environment & Accessories** | Checkboxes and sliders for **Servo Gear Backlash** (`flat_terrain_backlash`), **Random Shoves**, **Carpet-to-Tiles Floor Grip**, **IMU Sensor Noise**, and **Battery/Camera Payload Mass (kg)**. |
| **🛡️ Real-World Pre-Flight Diagnostics** | Runs a 100-step vibration noise stress test on every exported `.onnx` brain to catch high-frequency servo jitter ("spazzing") and verify 14-motor tensor shapes before hardware deployment. |
| **🎯 On-Stand IMU & Servo Auto-Calibrator** | Drone-style 1-click stationary level bias and 14-servo zero-offset calibration over USB (`hardware_calibration.json`). |
| **🤖 Multi-Robot Import Wizard** | Download community robots directly from GitHub (**Open MicroDuck**, **Unitree Go2/G1/H1**, **Boston Dynamics Spot**, **Booster T1**, **Franka Panda**) or import local `.xml` / `.urdf` folders. |
| **📦 1-Click USB Robot Brain Bundler** | Exports all highest-step `.onnx` policies, calibration offsets, and a 1-command `install_to_robot.sh` script straight to a USB flash drive. |

---

## 🚀 Quick Installation (Alpha Release)

### Option A: Ubuntu / Xubuntu / Debian Linux (`.deb` Installer)
1. Download `openduck-studio_0.1.0-alpha_all.deb` from the **[Releases](releases/)** folder.
2. Double-click the `.deb` file (or install via terminal):
   ```bash
   sudo apt install ./openduck-studio_0.1.0-alpha_all.deb
   ```
3. Launch **OpenDuck Robotics Studio** from your Applications menu. On first launch, it automatically installs `uv`, Python 3.12, MuJoCo, JAX (CUDA 12 or CPU), and ONNX Runtime.

### Option B: Windows 10 / 11 (`.zip` Installer)
1. Download and extract `OpenDuck-Studio-Windows-0.1.0-alpha.zip` from the **[Releases](releases/)** folder.
2. Double-click **`Install_and_Run_OpenDuck_Studio.bat`**.
3. It will automatically install Git, `uv`, Python 3.12, MuJoCo, JAX, and ONNX Runtime, then open the Studio GUI.

---

## 🛠️ Hardware Deployment Workflow
1. Train your skills using **OpenDuck Robotics Studio** (or the **Overnight Curriculum Auto-Sequencer**).
2. Run **🛡️ Real-World Pre-Flight Check** to verify all `.onnx` policies pass the anti-spaz jitter test.
3. Place your physical robot on its level stand, plug in USB, and run **🎯 On-Stand IMU & Servo Auto-Calibrator**.
4. Click **📦 Export Robot Brain Bundle (USB / Robot)** to save all `.onnx` files + `hardware_calibration.json` + `install_to_robot.sh` to a USB drive.
5. Plug the USB drive into your robot's onboard computer and run:
   ```bash
   bash install_to_robot.sh
   ```

---

## 🙏 Acknowledgments
Built on top of the open-source **[Open Duck Mini](https://github.com)** and **[Open Duck Playground](https://github.com)** projects by Antoine Pirrone & contributors, powered by **Google DeepMind MuJoCo / MJX** and **Brax**.

## 📄 License
Released under the [MIT License](LICENSE).
