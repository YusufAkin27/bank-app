#!/usr/bin/env python3
"""Compile the HLSL of bs_masters.py with DXC (development check, not needed by users).
python3 Tools/Editor/check_shaders.py /path/to/dxc"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bs_masters import MASTERS, symbols  # noqa: E402


def main():
    dxc = sys.argv[1] if len(sys.argv) > 1 else "dxc"
    bad = 0
    for name, spec in MASTERS.items():
        known, src, body = symbols(spec), [], []
        for node in spec["nodes"]:
            if node[0] == "sample":
                _, var, tex, uv = node
                assert tex in spec["textures"], f"{name}: texture {tex}"
                assert known[uv] == "float2", f"{name}: {uv} is not a float2"
                known[var] = "float4"
                body.append(f"float4 {var} = Tex.SampleLevel(Smp, {uv}, 0);")
                continue
            var, typ, code = node
            args = [k for k in known if re.search(rf"(?<![\w.]){k}\b", code)]
            src.append(f"{typ} F_{var}({', '.join(f'{known[a]} {a}' for a in args)})\n{{\n{code}\n}}")
            body.append(f"{typ} {var} = F_{var}({', '.join(args)});")
            known[var] = typ
        outs = list(spec["out"].values()) + list(spec.get("water", {}).values())
        for o in outs:
            assert o in known, f"{name}: output {o}"
        local = "\n".join(f"{t} {k} = ({t})Data[{i}].{'xyzw'[:1 if t == 'float' else int(t[-1])]};" for i, (k, t) in enumerate(symbols(spec).items()))
        total = " + ".join(f"dot(({known[o]})1, {o})" if known[o] != "float" else o for o in outs)
        hlsl = ("Texture2D Tex : register(t0); SamplerState Smp : register(s0); StructuredBuffer<float4> Data : register(t1);\n"
                + "\n".join(src) + "\nfloat4 main() : SV_Target\n{\n" + local + "\n" + "\n".join(body) + f"\nreturn {total};\n}}\n")
        with tempfile.NamedTemporaryFile("w", suffix=".hlsl", delete=False) as f:
            f.write(hlsl)
        r = subprocess.run([dxc, "-T", "ps_6_6", "-E", "main", f.name, "-Fc", f.name + ".txt"], capture_output=True, text=True)
        n = len(re.findall(r"^\s+%?.*= (?:call|f|and|or|sel)", Path(f.name + ".txt").read_text() if r.returncode == 0 else "", re.M))
        print(f"{name:11s} {'ok ' if r.returncode == 0 else 'FAIL'} {len(spec['nodes']):2d} nodes, {len(spec['scalars'])} scalars, ~{n} DXIL instructions")
        if r.returncode or r.stderr.strip():
            print(r.stderr[:3000])
            bad += r.returncode != 0
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
