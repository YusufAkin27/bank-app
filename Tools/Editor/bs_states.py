"""Flashlight, power cut and lightning in the content-only preview, without C++ (the game itself has classes for them).

bs_maps builds hidden lights and tags the mains lamps; this module switches them, in the editor viewport for screenshots and during Play.
Play: the editor's own Python polls the keys of the running game, F flashlight, P power, L lightning. So it works in the editor's Play
mode only, not in a packaged build. Preview/Content/Python/init_unreal.py calls install() when the editor opens.
VERIFY-UE58: reading keys through a constructed unreal.Key, and light changes on the play world from an editor callback."""
import math
import re
import time

from bs_common import load, log, set_prop, subsystem, unreal

FLASH, BOLT, MAINS, GLOW, BASE = "BS.State.Flashlight", "BS.State.Lightning", "BS.State.Mains", "BS.State.MainsGlow", "BS.Base:"
NAMES = {"FlashlightOn": {"flash": True}, "PowerCut": {"power": False}, "Lightning": {"bolt": 1.0}, "PowerCutFlashlight": {"power": False, "flash": True}}
# Offset from the eye (forward, right, up) and tilt as in Tools/Blender/hospital/preview.py and BSFlashlightComponent
FLASH_LIGHTS = (("Core", 95, 4, 15), ("Spill", 10, 12, 40))
FLASH_AT, FLASH_ROT = (26, 15, -17), (2, -2, 0)
REFERENCE_EV = -1          # BSLogic::ExposureModel: C++ light numbers belong to this EV100 and grow with the darkest exposure of the map
BOLT_LUX = 4000            # only for maps without a BSWeatherController that names its LightningLux
BOLT_CURVE = ((0, 1), (.07, .15), (.13, .85), (.28, .08), (.40, .45), (.95, 0))


def on_mains(e):
    """Lamps that die with the mains: a Circuit tag other than Emergency; without a tag every interior light that is not sky, moon or a plain fill."""
    text = " ".join([e["id"], *map(str, e.get("tags") or []), *([f"Circuit.{e['circuit']}"] if e.get("circuit") else [])])
    if e.get("type") in ("directional", "sky") or re.search(r"Circuit\.Emergency|Window|Moon|Sky|Lightning|Preview_", text):
        return False
    return "Circuit." in text or e.get("specular", 1) != 0


def glows(asset):
    return bool(re.search(r"Lamp|Fluoro|Bulb", asset)) and "Emergency" not in asset


def tagged(actor, prefix):
    return next((str(t)[len(prefix):] for t in actor.get_editor_property("tags") if str(t).startswith(prefix)), None)


def turn(r, v):
    """Vector v from the frame of rotator r (pitch, yaw, roll) to world space."""
    from bs_maps import axes
    A = axes(r)
    return [sum(v[i] * A[i][k] for i in range(3)) for k in range(3)]


class Switch:
    """The switchable actors of one world."""

    def __init__(self, world):
        self.world, self.power, self.flash, self.bolt, self.old = world, True, False, 0.0, []
        self.items = {k: [] for k in (FLASH, BOLT, MAINS, GLOW)}
        for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
            for k, l in self.items.items():
                if a and a.actor_has_tag(k):
                    l.append(a)
        self.found = any(self.items.values())
        self.mpc = load("/Game/BlindSpot/Materials/MPC_Weather")

    def light(self, a, share):
        c = a.get_component_by_class(unreal.LightComponent)
        c.set_intensity(float(tagged(a, BASE) or 0) * share)
        c.set_visibility(share > 0)

    def set(self, power=True, flash=False, bolt=0.0):
        if power != self.power:
            for a in self.items[MAINS]:
                self.light(a, float(power))
            for a in self.items[GLOW]:
                c = a.get_component_by_class(unreal.StaticMeshComponent)
                if power:
                    for i, m in [(i, m) for x, i, m in self.old if x == c]:
                        c.set_material(i, m)
                    self.old = [o for o in self.old if o[0] != c]
                    continue
                for i in range(c.get_num_materials()):
                    self.old.append((c, i, c.get_material(i)))
                    mid = c.create_dynamic_material_instance(i)
                    if mid:
                        mid.set_scalar_parameter_value("EmissiveScale", 0.0)
        if flash != self.flash:
            for a in self.items[FLASH]:
                self.light(a, float(flash))
        if bolt != self.bolt:
            for a in self.items[BOLT]:
                self.light(a, bolt)
            if self.mpc and hasattr(unreal, "MaterialLibrary"):  # rain streaks light up too
                unreal.MaterialLibrary.set_scalar_parameter_value(self.world, self.mpc, "LightningFlash", bolt)
        self.power, self.flash, self.bolt = power, flash, bolt

    def aim(self, loc, r):
        """Flashlight in the hand of a viewer at loc looking along r = (pitch, yaw, roll)."""
        o = turn(r, FLASH_AT)
        where = unreal.Vector(*[a + b for a, b in zip(loc, o)])
        for a in self.items[FLASH]:
            a.set_actor_location_and_rotation(where, unreal.Rotator(pitch=r[0] + FLASH_ROT[0], yaw=r[1] + FLASH_ROT[1], roll=0), False, True)


def curve(t):
    for (a, x), (b, y) in zip(BOLT_CURVE, BOLT_CURVE[1:]):
        if a <= t <= b:
            return x + (y - x) * (t - a) / (b - a)
    return 0.0


class Play:
    """Editor tick: follows the play world and reads F, P, L."""
    KEYS = ("F", "P", "L")

    def __init__(self):
        self.world, self.switch, self.down, self.bolt_at, self.keys, self.broken = None, None, {}, None, {}, False
        for k in self.KEYS:
            key = unreal.Key()
            set_prop(key, k, "KeyName")
            self.keys[k] = key
        self.handle = unreal.register_slate_post_tick_callback(self.tick)

    def tick(self, _dt):
        if self.broken:
            return
        try:
            self.step()
        except Exception as e:
            self.broken = True
            unreal.log_warning(f"[BlindSpot] preview keys are off: {type(e).__name__}: {e}")

    def step(self):
        w = subsystem("UnrealEditorSubsystem").get_game_world()
        if w is None:
            self.world = self.switch = None
            return
        if w != self.world:
            self.world, self.switch, self.down, self.bolt_at = w, Switch(w), {}, None
            if self.switch.found and hasattr(unreal.SystemLibrary, "print_string"):
                unreal.SystemLibrary.print_string(w, "F: el feneri   P: elektrik   L: şimşek", True, False, unreal.LinearColor(.9, .9, .8, 1), 12.0)
        s = self.switch
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        if not s.found or pc is None:
            return
        hit = set()
        for k, key in self.keys.items():
            d = pc.is_input_key_down(key)
            if d and not self.down.get(k):
                hit.add(k)
            self.down[k] = d
        if "L" in hit:
            self.bolt_at = time.time()
        t = time.time() - self.bolt_at if self.bolt_at else 99
        s.set(s.power != ("P" in hit), s.flash != ("F" in hit), curve(t) if t < BOLT_CURVE[-1][0] else 0.0)
        if s.flash:
            cm = unreal.GameplayStatics.get_player_camera_manager(w, 0)
            l, r = cm.get_camera_location(), cm.get_camera_rotation()
            s.aim((l.x, l.y, l.z), (r.pitch, r.yaw, r.roll))


_play = None


def install():
    global _play
    if _play is None:
        _play = Play()
        log("preview keys ready: Play, then F flashlight, P power, L lightning")


def build(b):
    """Hidden lights of the states, called by bs_maps.Builder for the preview."""
    L = b.L
    lum = 2 ** (float(L.get("post", {}).get("exposure_min", REFERENCE_EV)) - REFERENCE_EV)
    cam = (L.get("cameras") or [{"loc": [0, 0, 160], "rot": [0, 0, 0]}])[0]
    for n, cd, inner, outer in FLASH_LIGHTS:
        b.light({"id": f"Preview_Flash_{n}", "type": "spot", "loc": cam["loc"], "rot": cam["rot"], "intensity": 0, "unit": "cd", "temperature": 4300, "radius": 3000, "inner": inner,
                 "outer": outer, "source_radius": 1.2, "shadows": n == "Core", "volumetric": .6, "tags": [FLASH, f"{BASE}{cd * lum:.1f}"]}, False)
    moon = next((e for e in L.get("lights", []) if e["type"] == "directional"), None)
    if moon:
        p, y, _ = moon.get("rot") or (-35, 0, 0)
        lux = float(next((e["props"]["LightningLux"] for e in L.get("actors", []) if "LightningLux" in e.get("props", {})), BOLT_LUX))
        b.light({"id": "Preview_Lightning", "type": "directional", "loc": moon.get("loc") or [0, 0, 400], "rot": [p - 6, y + 14, 0], "intensity": 0, "unit": "lux", "temperature": 6500,
                 "color": [.72, .82, 1], "source_angle": 1.5, "volumetric": .5, "tags": [BOLT, f"{BASE}{lux:.1f}"]}, False)


def self_test():
    assert abs(curve(0) - 1) < 1e-9 and curve(2) == 0 and all(0 <= curve(i / 100) <= 1 for i in range(100))
    v = turn((0, 90, 0), (1, 0, 0))
    assert math.dist(v, (0, 1, 0)) < 1e-9
