"""Regenerates every hospital asset from scratch, in dependency order. build_all.py [--from <step>] [--list]
Needs the CC0 scans first (Tools/Assets/fetch_polyhaven.py). Stops at the first failing step; continue there with --from."""
import os, subprocess, sys, time

H = os.path.dirname(os.path.abspath(__file__))
STEPS = [("wall_common", "tex_wall.py common"), *[(f"wall_{k}", f"tex_wall.py {k}") for k in "ABCD"],
         ("surfaces", "tex_surfaces.py --force"), ("signs", "tex_signs.py --force"),
         ("arch", "mesh_arch.py"), ("ward", "mesh_ward.py"),          # arch reads the wall masks for the curled flakes
         ("materials", "materials.py"), ("layout", "layout_hospital.py"), ("dimensions", "write_dimensions.py"), ("validate", "validate_layout.py")]

if __name__ == "__main__":
    names = [n for n, _ in STEPS]
    if "--list" in sys.argv:
        sys.exit("\n".join(f"{n:12} {c}" for n, c in STEPS))
    first = names.index(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 0
    for n, c in STEPS[first:]:
        t = time.time()
        r = subprocess.run([sys.executable, *c.split()], cwd=H).returncode
        print(f"== {n}: {'ok' if r == 0 else 'FAILED'} {time.time() - t:.0f} s", flush=True)
        if r:
            sys.exit(f"continue with: build_all.py --from {n}")
