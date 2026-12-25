#!/usr/bin/env python3
"""Builds all Unreal assets and maps of BLIND SPOT from SourceArt/ and Content/BlindSpot/Data.

In the editor:   run by Tools/setup.ps1, or  Tools > Execute Python Script...  > this file.
Without editor:  python3 Tools/Editor/bs_setup.py --dry-run     checks manifests, layouts, tables against the C++ headers.
Options: --steps textures,materials,...   --force (ignore the up-to-date check)   --maps L_Hospital,...
The same through the environment: BS_STEPS, BS_FORCE=1, BS_MAPS. Safe to run again: unchanged assets are skipped.
Result: Saved/BlindSpot/setup_report.json. The dry run exits with 1 when it found errors."""
import argparse
import importlib
import os
import sys
from pathlib import Path

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import bs_common  # noqa: E402
import bs_source  # noqa: E402

STEPS = ["textures", "materials", "meshes", "characters", "audio", "data", "fx", "maps", "validate"]
EXTRA = ["screenshots"]


def parse(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--steps", default=os.environ.get("BS_STEPS", ""))
    ap.add_argument("--maps", default=os.environ.get("BS_MAPS", ""))
    ap.add_argument("--only-map-assets", action="store_true", default=os.environ.get("BS_ONLY_MAP_ASSETS") == "1", help="import only what --maps needs")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    a.steps = [s.strip() for s in a.steps.split(",") if s.strip()] or list(STEPS)
    unknown = [s for s in a.steps if s not in STEPS + EXTRA]
    if unknown:
        ap.error(f"unknown steps {unknown}; known: {STEPS + EXTRA}")
    if a.force:
        os.environ["BS_FORCE"] = "1"
    return a


def source(a):
    """Source data, reduced to --maps. A list like L_Test_Corridor|L_Hospital means the first one that exists."""
    src = bs_source.Source()
    if a.maps:
        keep = {next((x for x in m.strip().split("|") if x in src.layouts), m.strip()) for m in a.maps.split(",")}
        for m in sorted(keep - set(src.layouts)):
            src.err(f"layout {m} does not exist")
        if a.only_map_assets:
            src.restrict(keep)
        else:
            for m in [m for m in src.layouts if m not in keep]:
                del src.layouts[m]
    return src.check()


def dry_run(a):
    src = source(a)
    print("\n".join(src.summary()))
    for w in src.warnings:
        print("WARN ", w)
    for e in src.errors:
        print("ERROR", e)
    print(f"dry run: {len(src.errors)} errors, {len(src.warnings)} warnings")
    return 1 if src.errors else 0


def main(argv=None):
    a = parse(sys.argv[1:] if argv is None else argv)
    if a.dry_run or bs_common.unreal is None:
        if not a.dry_run:
            print("No `unreal` module: running the dry run. The build itself needs the editor (Tools/setup.ps1).")
        return dry_run(a)
    unreal = bs_common.unreal
    for m in [m for m in sys.modules if m.startswith("bs_") and m not in ("bs_setup", "bs_common", "bs_source")]:
        del sys.modules[m]  # the editor keeps modules between runs
    # A screenshot run has its own report and leaves the one of the build alone.
    rep = bs_common.Report(bs_common.SAVED / "screenshots_report.json" if a.steps == EXTRA and "BS_REPORT" not in os.environ else None)
    rep.begin("source check")
    src = source(a)
    for e in src.errors:
        rep.error(e)
    for w in src.warnings:
        rep.warn(w)
    for i in src.summary():
        rep.info(i)
    rep.end()
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    reg.search_all_assets(True)
    for s in a.steps:
        rep.begin(s)
        try:
            importlib.import_module(f"bs_{s}").run(src, rep)
        except Exception:
            rep.exception(s)
        if s == "screenshots":
            return 0  # continues on the editor tick and finishes the report itself
        rep.end()
        bs_common.collect_garbage()
    rep.data["finished"] = True
    rep.save()
    bs_common.log(f"SETUP {'FINISHED' if rep.data['errors'] == 0 else 'FINISHED WITH ERRORS'}: {rep.data['errors']} errors, {rep.data['warnings']} warnings, see {rep.path}")
    return 1 if rep.data["errors"] else 0


if __name__ == "__main__":
    code = main()
    if bs_common.unreal is None:
        sys.exit(code)
    if code:  # the editor process has no exit code of its own; setup.ps1 reads setup_report.json
        bs_common.unreal.log_error("[BlindSpot] setup reported errors")
