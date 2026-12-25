"""Contact sheet of the corridor from every review camera. review.py <version> [cams ...] [--only-sheet]
Each camera is rendered in its own process and cached in .cache/review_<version>_<cam>.png, so a stopped run can be continued."""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

H = os.path.dirname(os.path.abspath(__file__))
CAMS = {"Cam_REF1": [], "Cam_Back": [], "Cam_Mid": [], "Cam_WallClose": [], "Cam_FloorLow": [], "Cam_Flashlight": ["--flash"]}
EXP = {"Cam_Mid": "0.65", "Cam_WallClose": "0.65"}                 # inside the auto exposure range of the map (EV100 4.7-5.2)
SPP, W, FOG = "24", "800", "0.0014"

if __name__ == "__main__":
    v = sys.argv[1]
    want = [a for a in sys.argv[2:] if a in CAMS] or list(CAMS)
    out = lambda c: os.path.join(H, ".cache", f"review_{v}_{c}.png")
    if "--only-sheet" not in sys.argv:
        for c in want:
            if not os.path.exists(out(c)):
                subprocess.run([sys.executable, os.path.join(H, "preview.py"), "L_Hospital", c, out(c), SPP, "--exp", EXP.get(c, "0.3"), "--fog", FOG, "--w", W, *CAMS[c]],
                               stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
                print(c, os.path.exists(out(c)), flush=True)
    w, h = 800, 450
    S = Image.new("RGB", (w * 2 + 6, (h + 4) * 3), (12, 12, 12))
    d = ImageDraw.Draw(S)
    f = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 15)
    for i, c in enumerate(CAMS):
        if os.path.exists(out(c)):
            p = (i % 2 * (w + 6), i // 2 * (h + 4))
            S.paste(Image.open(out(c)).convert("RGB").resize((w, h), Image.LANCZOS), p)
            d.text((p[0] + 9, p[1] + 7), c, fill=(230, 230, 220), font=f)
    p = os.path.join(H, "..", "..", "..", "SourceArt", "Previews", f"hospital_corridor_{v}_review.png")
    S.save(p)
    print(os.path.abspath(p))
