import sys, os, glob, time
import numpy as np
import mujoco
import onnxruntime as ort

skill = sys.argv[1] if len(sys.argv) > 1 else "standing"
W = int(sys.argv[2]) if len(sys.argv) > 2 else 340
H = int(sys.argv[3]) if len(sys.argv) > 3 else 200
duck_dir = os.path.expanduser("~/duck")

def get_best_onnx(sk):
    files = glob.glob(os.path.join(duck_dir, f"checkpoints/{sk}/*.onnx"))
    if not files:
        return None
    return max(files, key=lambda f: int(os.path.basename(f).replace(".onnx", "").split("_")[-1]))

xml_name = "scene_mjx_rough_terrain.xml" if "rough" in skill else ("scene_dock.xml" if "dock" in skill else "scene_flat_terrain.xml")
xml_path = os.path.join(duck_dir, "playground/open_duck_mini_v2/xmls", xml_name)
model = mujoco.MjModel.from_xml_path(xml_path)
data = mujoco.MjData(model)
renderer = mujoco.Renderer(model, height=H, width=W)

loaded_onnx = None
sess = None
last_act = np.zeros(14, dtype=np.float32)
last_last_act = np.zeros(14, dtype=np.float32)
last_last_last_act = np.zeros(14, dtype=np.float32)
default_act = np.array([0.002, 0.053, -0.63, 1.368, -0.784, 0.0, 0.0, 0.0, 0.0, -0.003, -0.065, 0.635, -1.379, 0.796], dtype=np.float32)
motor_targets = default_act.copy()
ppm_header = f"P6\n{W} {H}\n255\n".encode("ascii")
step_cnt = 0

while True:
    onnx_path = get_best_onnx(skill)
    if onnx_path and onnx_path != loaded_onnx:
        sess = ort.InferenceSession(onnx_path, providers=["CPUExecutionProvider"])
        loaded_onnx = onnx_path

    for _ in range(10):
        mujoco.mj_step(model, data)
        if data.qpos[2] < 0.14:
            mujoco.mj_resetData(model, data)
            last_act[:] = 0
            last_last_act[:] = 0
            last_last_last_act[:] = 0
            motor_targets = default_act.copy()

        if sess is not None and step_cnt % 10 == 0:
            in_name = sess.get_inputs()[0].name
            expected_dim = sess.get_inputs()[0].shape[1]
            gyro = data.sensor("gyro").data.copy()
            acc = data.sensor("accelerometer").data.copy()
            acc[0] += 1.3
            qpos = data.qpos[7:21] - default_act
            qvel = data.qvel[6:20] * 0.05

            if expected_dim == 85:
                grav = data.site_xmat[0].reshape(3, 3).T @ np.array([0, 0, -1])
                obs = np.concatenate([gyro, acc, grav, np.zeros(3), qpos, qvel, last_act, last_last_act, last_last_last_act, np.zeros(2)]).astype(np.float32)
            else:
                cmd = np.array([0.12, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], dtype=np.float32)
                phase = np.array([np.cos(step_cnt * 0.02), np.sin(step_cnt * 0.02)], dtype=np.float32)
                obs = np.concatenate([gyro, acc, cmd, qpos, qvel, last_act, last_last_act, last_last_last_act, motor_targets, np.zeros(2), phase]).astype(np.float32)

            if obs.shape[0] == expected_dim:
                act = sess.run(None, {in_name: obs[None, :]})[0][0]
                last_last_last_act = last_last_act.copy()
                last_last_act = last_act.copy()
                last_act = act.copy()
                motor_targets = default_act + act * 0.25
                data.ctrl[:] = motor_targets
        step_cnt += 1

    renderer.update_scene(data)
    rgb = renderer.render()
    frame = ppm_header + rgb.tobytes()
    sys.stdout.buffer.write(f"{len(frame)}\n".encode("ascii"))
    sys.stdout.buffer.write(frame)
    sys.stdout.buffer.flush()
    time.sleep(0.05)
