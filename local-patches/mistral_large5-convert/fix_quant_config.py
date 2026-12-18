#!/usr/bin/env python3
"""Make a convert.py-built Mistral Large 5 (NemoChonk) MLX dir loadable by the merged oMLX loader.

convert.py (PR jundot/omlx#6567 @ 3f5a9865) writes affine-8 (g64) trunk tensors and MXFP4 (g32) experts,
but config.json only carries a default {"group_size": 32, "bits": 4, "mode": "mxfp4"}. The loader of that
commit inferred each tensor's format from its .scales/.biases; the merged loader (main 89611ae6+) reads
per-module specs from config["quantization"] and falls back to the default, so the affine trunk would be
mis-read as MXFP4. This script rewrites ONLY config.json (backup: config.json.bak), adding one spec per
quantized module, derived from the safetensors headers exactly as the old loader inferred them.
Weights are not touched. Idempotent. Stdlib only:  python3 -I fix_quant_config.py <converted_dir> [--check]
"""
import json, struct, sys, shutil
from pathlib import Path

DEFAULT = {"group_size": 32, "bits": 4, "mode": "mxfp4"}

def headers(d):
    out = {}
    for f in sorted(d.glob("*.safetensors")):
        with open(f, "rb") as fh:
            n = struct.unpack("<Q", fh.read(8))[0]
            h = json.loads(fh.read(n))
        h.pop("__metadata__", None)
        out.update({k: v["shape"] for k, v in h.items()})
    return out

def specs(shapes):
    res = {}
    for k, s in shapes.items():
        if not k.endswith(".scales"):
            continue
        stem = k[: -len(".scales")]
        w = shapes.get(stem + ".weight")
        if w is None:
            continue
        if stem + ".biases" in shapes:   # affine: uint32-packed weight, group 64
            res[stem] = {"group_size": 64, "bits": (w[-1] * 32) // (s[-1] * 64), "mode": "affine"}
        else:                              # mxfp: uint32-packed weight, group 32
            bits = w[-1] // s[-1]
            res[stem] = {"group_size": 32, "bits": bits, "mode": f"mxfp{bits}"}
    return res

def main():
    d = Path(sys.argv[1]); check = "--check" in sys.argv
    cfg_p = d / "config.json"; cfg = json.loads(cfg_p.read_text())
    assert cfg.get("model_type") == "mistral_large5", "not a mistral_large5 dir"
    sp = specs(headers(d))
    q = dict(cfg.get("quantization") or {})
    default = {k: q.get(k, DEFAULT[k]) for k in DEFAULT}
    want = dict(default)
    want.update({stem: v for stem, v in sp.items() if v != default})
    modes = {}
    for v in sp.values():
        modes[(v["mode"], v["bits"], v["group_size"])] = modes.get((v["mode"], v["bits"], v["group_size"]), 0) + 1
    print(f"{d.name}: {len(sp)} quantized modules {modes}; per-module entries needed: {len(want) - 3}")
    if q == want:
        print("config.json already OK"); return 0
    if check:
        print("config.json NEEDS FIX"); return 1
    if not (d / "config.json.bak").exists():
        shutil.copy2(cfg_p, d / "config.json.bak")
    cfg["quantization"] = want
    if "text_config" in cfg and isinstance(cfg["text_config"], dict) and "quantization" in cfg["text_config"]:
        cfg["text_config"]["quantization"] = want
    cfg_p.write_text(json.dumps(cfg, indent=2) + "\n")
    print("config.json updated (backup config.json.bak)"); return 0

if __name__ == "__main__":
    sys.exit(main())
