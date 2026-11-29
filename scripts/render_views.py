"""
render_views.py - QA turntable/pose renders of the real model in model/robot_mascot.blend.

    blender -b model/robot_mascot.blend -P scripts/render_views.py -- [--quick] [--out DIR] [--only name,name]

Renders are written to renders/ (or --out). The character is rotated via the rig object so the
studio lighting stays fixed relative to the camera, like a product turntable.
"""
import bpy, os, sys, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUICK = "--quick" in argv
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = argv[argv.index("--out") + 1] if "--out" in argv else os.path.join(ROOT, "renders")
ONLY = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
os.makedirs(OUT, exist_ok=True)

scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
for dev_type in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = dev_type
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == dev_type]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == dev_type
            scene.cycles.device = "GPU"
            print("RENDER_DEVICE", dev_type, [d.name for d in gpus])
            break
    except Exception as e:  # noqa
        print("device", dev_type, "unavailable", e)
scene.cycles.samples = 48 if QUICK else 160
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = (640, 800) if QUICK else (1200, 1500)
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.image_settings.file_format = "PNG"

rig = bpy.data.objects["Rig_Mascot"]
cam = bpy.data.objects["Camera"]
rig.data.show_axes = False
rig.hide_render = True

def aim(loc, target):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

def set_clip(name, frame):
    ad = rig.animation_data
    if name:
        ad.action = bpy.data.actions[name]
        scene.frame_set(frame)
    else:
        ad.action = None
        for pb in rig.pose.bones:
            pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
        scene.frame_set(0)

# name: (rig yaw deg, camera location, target, lens, clip, frame)
T = (0, 0, 0.52)
VIEWS = {
    "front":          (0,    (0, -3.0, 0.60), T, 85, None, 0),
    "three-quarter":  (-35,  (0, -3.0, 0.66), T, 85, None, 0),
    "side":           (-90,  (0, -3.0, 0.60), T, 85, None, 0),
    "back":           (180,  (0, -3.0, 0.62), T, 85, None, 0),
    "three-quarter-back": (145, (0, -3.0, 0.66), T, 85, None, 0),
    "left-three-quarter": (35, (0, -3.0, 0.66), T, 85, None, 0),
    "high-angle":     (-25,  (0, -2.6, 1.70), (0, 0, 0.45), 85, None, 0),
    "low-angle":      (20,   (0, -2.9, 0.12), (0, 0, 0.55), 85, None, 0),
    "face-closeup":   (-12,  (0, -1.6, 0.80), (0, 0, 0.72), 85, None, 0),
    "hand-closeup":   (-20,  (-0.55, -1.0, 0.34), (-0.27, -0.05, 0.25), 85, None, 0),
    "top-closeup":    (-20,  (0, -0.9, 1.75), (0, 0.02, 0.92), 85, None, 0),
    "pose-wave":      (-10,  (0, -3.0, 0.64), (0, 0, 0.55), 80, "Wave", 24),
    "pose-explain":   (-20,  (0, -3.0, 0.64), (0, 0, 0.52), 85, "Explain", 46),
    "pose-point":     (-15,  (0, -3.0, 0.64), (0, 0, 0.52), 80, "Point", 40),
    "pose-idle-blink": (0,   (0, -1.6, 0.80), (0, 0, 0.72), 85, "Idle", 87),
}

for name, (yaw, loc, tgt, lens, clip, frame) in VIEWS.items():
    if ONLY and name not in ONLY:
        continue
    rig.rotation_euler = (0, 0, math.radians(yaw))
    set_clip(clip, frame)
    cam.data.lens = lens
    aim(loc, tgt)
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)
