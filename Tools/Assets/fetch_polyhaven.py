"""Download CC0 assets from Poly Haven and record source, author and licence.

  python3 Tools/Assets/fetch_polyhaven.py --res 2k texture:peeling_painted_wall model:wheelchair_01 hdri:moonlit_golf
Output: SourceArt/ThirdParty/polyhaven/<id>/, licences: SourceArt/ThirdParty/licenses.json
"""
import argparse, concurrent.futures as cf, fcntl, hashlib, json, pathlib, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2] / "SourceArt/ThirdParty"
API = "https://api.polyhaven.com"
MAPS = ("Diffuse", "nor_dx", "arm", "Displacement", "AO", "Rough", "Metal", "Translucent", "Mask", "Alpha", "spec_ior")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def save(url, md5, path):
    if path.exists() and hashlib.md5(path.read_bytes()).hexdigest() == md5:
        return
    data = get(url)
    if md5 and hashlib.md5(data).hexdigest() != md5:
        raise RuntimeError(f"checksum mismatch: {url}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def pick(sizes, res):
    order = [res] + [r for r in ("2k", "1k", "4k") if r != res]
    return next((sizes[r] for r in order if r in sizes), None)


def jobs_for(kind, aid, res, out):
    files, jobs = json.loads(get(f"{API}/files/{aid}")), []
    if kind == "texture":
        for m in MAPS:
            s = pick(files.get(m, {}), res)
            f = s and (s.get("jpg") or s.get("png"))
            if f:
                jobs.append((f["url"], f["md5"], out / f["url"].rsplit("/", 1)[1]))
    elif kind == "model":
        s = pick(files["gltf"], res)["gltf"]
        jobs.append((s["url"], s["md5"], out / s["url"].rsplit("/", 1)[1]))
        for rel, f in s.get("include", {}).items():
            target = (out / rel).resolve()
            if out.resolve() not in target.parents:
                raise RuntimeError(f"unsafe path: {rel}")
            jobs.append((f["url"], f["md5"], target))
    else:
        f = pick(files["hdri"], res)["hdr"]
        jobs.append((f["url"], f["md5"], out / f["url"].rsplit("/", 1)[1]))
    return jobs


def main():
    p = argparse.ArgumentParser()
    p.add_argument("assets", nargs="+")
    p.add_argument("--res", default="2k", choices=("1k", "2k", "4k"))
    a = p.parse_args()
    lic, jobs = {}, []
    for spec in a.assets:
        kind, aid = spec.split(":")
        info = json.loads(get(f"{API}/info/{aid}"))
        jobs += jobs_for(kind, aid, a.res, ROOT / "polyhaven" / aid)
        lic[f"polyhaven/{aid}"] = {"name": info["name"], "type": kind, "authors": sorted(info.get("authors", {})),
                                   "source": f"https://polyhaven.com/a/{aid}", "license": "CC0-1.0", "resolution": a.res}
    with cf.ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda j: save(*j), jobs))
    db = ROOT / "licenses.json"
    ROOT.mkdir(parents=True, exist_ok=True)
    with open(db, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        old = json.loads(f.read() or "{}")
        old.update(lic)
        f.seek(0); f.truncate()
        f.write(json.dumps(old, indent=1, ensure_ascii=False, sort_keys=True))
    print(f"{len(lic)} assets, {len(jobs)} files")


if __name__ == "__main__":
    main()
