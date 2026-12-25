"""1920x1080 screenshots from every layout camera -> Saved/BlindSpot/Screenshots/<Map>_<Camera>.png.

Lumen, streaming and shader compilation need rendered frames, so this is a state machine on the editor tick. It must run in a normal
editor (UnrealEditor.exe -ExecCmds="py ..."), not in a commandlet; it closes the editor when it is done.
In the preview the first camera is repeated in the states of bs_states: <Map>_<Camera>_FlashlightOn.png, _PowerCut, _Lightning.
BS_SETTLE = seconds per camera (default 12), BS_FIRST = seconds after opening a map (default 60);
after that it waits until no shader compiler is running."""
import os
import subprocess
import time

import bs_states
from bs_common import HAS_CPP, SCREENS, exists, log, map_path, set_prop, subsystem, unreal

W, H = 1920, 1080
MAX_COMPILE = 45 * 60


def compiling():
    """Shader workers exit shortly after their last job, so a running one means that materials are not final yet."""
    if os.name != "nt":
        return False
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq ShaderCompileWorker.exe", "/NH"], capture_output=True, text=True, errors="replace",
                             creationflags=0x08000000, timeout=20).stdout
        return "ShaderCompileWorker" in out
    except Exception:
        return False


class Shooter:
    def __init__(self, src, rep, quit_when_done=True):
        self.rep, self.quit = rep, quit_when_done
        self.jobs = [(m, c, "") for m, L in src.layouts.items() if exists(map_path(m)) for c in L.get("cameras", [])]
        if not HAS_CPP:
            for m, L in src.layouts.items():
                self.jobs += [(m, c, s) for c in L.get("cameras", [])[:1] for s in ("FlashlightOn", "PowerCut", "PowerCutFlashlight", "Lightning") if exists(map_path(m))]
            self.jobs.sort(key=lambda j: list(src.layouts).index(j[0]))
        self.switch = None
        self.map, self.task, self.until, self.i, self.deadline = None, None, 0, 0, 0
        self.next_check, self.compile_end, self.was_busy = 0, time.time() + MAX_COMPILE, False
        self.settle, self.first = float(os.environ.get("BS_SETTLE", 12)), float(os.environ.get("BS_FIRST", 60))
        SCREENS.mkdir(parents=True, exist_ok=True)
        with_settings = unreal.get_default_object(unreal.EditorPerformanceSettings) if hasattr(unreal, "EditorPerformanceSettings") else None
        if with_settings:  # keep rendering when the window is in the background
            set_prop(with_settings, False, "bThrottleCPUWhenNotForeground", "throttle_cpu_when_not_foreground")
        self.handle = unreal.register_slate_post_tick_callback(self.tick)
        log(f"{len(self.jobs)} screenshots queued")

    def aim(self, cam, state):
        world = subsystem("UnrealEditorSubsystem").get_editor_world()
        a = next((x for x in subsystem("EditorActorSubsystem").get_all_level_actors() if x.get_actor_label() == cam["id"]), None)
        if a is None:
            raise RuntimeError("camera is not in the map")
        subsystem("UnrealEditorSubsystem").set_level_viewport_camera_info(a.get_actor_location(), a.get_actor_rotation())
        les = subsystem("LevelEditorSubsystem")
        les.editor_set_game_view(True)
        if hasattr(les, "editor_set_viewport_realtime"):
            les.editor_set_viewport_realtime(True)
        for c in ("r.ScreenPercentage 100", "sg.ShadowQuality 3", "sg.GlobalIlluminationQuality 3", "sg.ReflectionQuality 3", "sg.TextureQuality 3", "r.MotionBlurQuality 0"):
            unreal.SystemLibrary.execute_console_command(world, c)
        if state or self.switch:
            if self.switch is None or self.switch.world != world:
                self.switch = bs_states.Switch(world)
            self.switch.aim(cam["loc"], cam["rot"])
            self.switch.set(**bs_states.NAMES.get(state, {}))
        return a

    def tick(self, _dt):
        try:
            self.step()
        except Exception as e:
            m, c, s = self.jobs[self.i] if self.i < len(self.jobs) else ("", {"id": "end"}, "")
            self.rep.error(f"{m}.{c['id']} {s}: {type(e).__name__}: {e}")
            self.next()

    def next(self):
        self.i, self.task, self.until = self.i + 1, None, 0

    def step(self):
        now = time.time()
        if self.i >= len(self.jobs):
            self.finish()
            return
        m, cam, state = self.jobs[self.i]
        if m != self.map:
            subsystem("LevelEditorSubsystem").load_level(map_path(m))
            self.map, self.until, self.switch = m, 0, None
            self.actor = self.aim(cam, state)
            self.until = now + self.first
            return
        if self.until == 0:
            self.actor = self.aim(cam, state)
            self.until = now + self.settle
            return
        if now < self.until:
            return
        if self.task is None and now < self.compile_end:
            if now < self.next_check:
                return
            self.next_check = now + 5
            if compiling():
                self.was_busy = True
                return
            if self.was_busy:  # let Lumen and temporal accumulation catch up with the final materials
                self.was_busy, self.until = False, now + self.settle
                return
        out = SCREENS / f"{m}_{cam['id']}{'_' + state if state else ''}.png"
        if self.task is None:
            out.unlink(missing_ok=True)
            self.task = unreal.AutomationLibrary.take_high_res_screenshot(W, H, str(out), camera=self.actor)
            if self.task is None or not self.task.is_valid_task():
                raise RuntimeError("screenshot task was refused")
            self.deadline = now + 60
        elif self.task.is_task_done() and out.exists():
            log(f"screenshot {out.name}")
            self.rep.count("screenshots")
            self.next()
        elif now > self.deadline:
            raise RuntimeError("no screenshot after 60 s")

    def finish(self):
        if self.switch:
            self.switch.set()
        unreal.unregister_slate_post_tick_callback(self.handle)
        self.rep.end()
        self.rep.data["finished"] = True
        self.rep.save()
        if self.quit:
            unreal.SystemLibrary.quit_editor()


_keep = None


def run(src, rep):
    global _keep
    _keep = Shooter(src, rep, os.environ.get("BS_KEEP_OPEN") != "1")
