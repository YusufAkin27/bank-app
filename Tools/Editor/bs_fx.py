"""Niagara. Python can duplicate a system but not edit its emitters, so nothing is faked here: the step checks which systems the
C++ code expects and lists what has to be made by hand. The game runs without them (each reference is optional)."""
from bs_common import P_FX, exists, guard, unreal

WANTED = {
    "NS_Rain": ("BSWeatherController.RainSystem", "GPU sprites around the camera, velocity aligned, 2 x 60 cm streaks, 3000-9000 alive. User parameters (float): "
                "RainIntensity 0..1 scales the spawn rate, WindX / WindY in cm/s, Covered 1 stops spawning above the camera."),
    "NS_WaterRipple": ("Project Settings > BLIND SPOT > WaterRippleEffect and BSWaterVolume.RippleSystem", "small splash crown, 6-20 sprites, 0.4 s. User parameter Strength 0..1. "
                       "The rings themselves are already in M_Water."),
    "NS_Dust": ("ceiling dust of the Dust_Fall event (optional)", "30 soft sprites falling 3 m in 2.5 s, alpha below 0.08."),
}


def run(src, rep):
    with guard(rep, "Niagara templates"):
        reg = unreal.AssetRegistryHelpers.get_asset_registry()
        t = [str(a.package_name) for a in reg.get_assets_by_path("/Niagara/DefaultAssets/Templates", recursive=True)]
        good = [x.rsplit("/", 1)[-1] for x in t if any(k in x for k in ("Fountain", "Burst", "Hanging", "Blowing"))][:8]
        rep.info(f"{len(t)} Niagara templates in the engine; starting points: {good}")
    for n, (user, recipe) in WANTED.items():
        if exists(f"{P_FX}/{n}"):
            rep.count("present")
        else:
            rep.count("to be made by hand")
            rep.manual(f"Niagara {P_FX}/{n} for {user}: {recipe}")
