#!/usr/bin/env python3
"""Writes ASSET_LICENSES.md from SourceArt/ThirdParty/licenses.json and SourceArt/Manifests.   python3 Tools/Editor/make_licenses.py"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bs_source import Source  # noqa: E402

OK = {"CC0-1.0": "CC0 1.0 (kamu malı, ticari kullanım serbest, atıf gerekmez)", "CC-BY-4.0": "CC BY 4.0 (ticari kullanım serbest, ATIF ZORUNLU)", "OFL-1.1": "SIL OFL 1.1"}


def main():
    f = ROOT / "SourceArt/ThirdParty/licenses.json"
    third = json.loads(f.read_text("utf-8")) if f.exists() else {}
    code = "\n".join(p.read_text("utf-8", errors="replace") for p in (ROOT / "Tools/Blender").rglob("*.py"))
    bad = [f"{k}: {v.get('license')}" for k, v in third.items() if v.get("license") not in OK]
    folder = ROOT / "SourceArt/ThirdParty/polyhaven"
    bad += [f"polyhaven/{d.name}: licenses.json içinde kaydı yok" for d in sorted(folder.iterdir()) if d.is_dir() and f"polyhaven/{d.name}" not in third] if folder.exists() else []
    s = Source()
    ph = sorted(k for k, v in {**s.meshes, **s.materials, **s.audio}.items() if v.get("status") == "placeholder")
    out = ["# Varlık lisansları", "", "Bu dosya `python3 Tools/Editor/make_licenses.py` ile üretilir; elle düzenlemeyin.", "",
           "## Üçüncü taraf varlıklar", "",
           "Ham dosyalar `SourceArt/ThirdParty/` altındadır ve oyuna doğrudan girmez; yalnızca işlenmiş `SM_` ve `T_` dosyaları Unreal'a aktarılır.", "",
           "| Varlık | Tür | Yazar | Lisans | Kaynak | Üretim betiklerinde geçiyor |", "|---|---|---|---|---|---|"]
    for k, v in sorted(third.items()):
        short = k.rsplit("/", 1)[-1]
        used = "evet" if re.search(rf"\b{re.escape(short)}\b", code) else "hayır"
        out.append(f"| {v.get('name', short)} | {v.get('type', '')} | {', '.join(v.get('authors', []))} | {v.get('license')} | {v.get('source')} | {used} |")
    out += ["", *(f"- {k}: {OK[k]}" for k in sorted({v.get("license") for v in third.values()} & set(OK))), "",
            "## Proje için üretilenler", "",
            f"- **Modeller:** {len(s.meshes)} adet, `Tools/Blender` betikleriyle; bir bölümü yukarıdaki CC0 varlıklardan türetilmiş olabilir.",
            f"- **Dokular:** {len(s.texture_files())} adet, betiklerle üretilmiş ya da yukarıdaki CC0 taramalardan türetilmiş.",
            f"- **Sesler:** {sum(len(a['files']) for a in s.audio.values())} dosya, `Tools/Audio` içindeki sentez betikleriyle; kayıt veya hazır örnek kullanılmadı.",
            "- **El feneri ışık profili:** `Tools/Editor/data/flashlight.ies`, projeye özgü sentetik veri.", "",
            "## Üretimde kullanılan araçlar", "",
            "- **espeak-ng** (GPL-3.0): `Vo_*` geçici seslendirmeleri. Program dağıtılmaz, yalnızca ses çıktısı kullanılır. Yayından önce gerçek seslendirmeyle değiştirilmelidir.",
            "- **Liberation yazı tipleri** (SIL OFL 1.1): tabela ve evrak dokularına işlenmiş yazılar. Yazı tipi dosyası oyunla dağıtılmaz.",
            "- **Blender** (GPL), **NumPy**, **SciPy**, **Pillow**: yalnızca üretim aracıdır, dağıtılmaz.",
            "- **Unreal Engine**: Epic Games EULA. Toz parçacıkları motorun `BasicShapes/Plane` modelini kullanır.", "",
            f"## Geçici (placeholder) varlıklar: {len(ph)}", "", ", ".join(f"`{p}`" for p in ph) or "yok", ""]
    if bad:
        out += ["## DENETLENMESİ GEREKEN LİSANSLAR", "", *(f"- {b}" for b in bad), ""]
    (ROOT / "ASSET_LICENSES.md").write_text("\n".join(out), "utf-8")
    print(f"{len(third)} third-party assets, {len(ph)} placeholders, {len(bad)} licences to check")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
