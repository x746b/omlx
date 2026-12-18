# mistral_large5 convert.py (saved copy)

Converts an official Mistral-native NemoChonk / Mistral Large 5 release (`consolidated-*.safetensors`,
`params.json`, `tekken.json`) into an MLX directory that oMLX serves, **without oQ re-quantization**.

## Why it is kept here

- Source: jundot/omlx PR #6567 at commit `3f5a9865` (what was installed via the local rc2 patch on 2026-12-17).
  `convert.py` sha256 `36cf5f4486d00ed0b56f340e3e4c60715c0baad8943dafba6e6cdb203fadba6d`.
- The PR was merged on 2026-12-18 (`89611ae6`), but its last commit `e8041aff` **deleted convert.py**. Upstream now only
  builds these models through oQ/oQe/oQh, with levels capped at oQ4 (above that is refused because the experts are MXFP4).
  At oQ4 the always-active trunk is mostly 4-bit.
- What convert.py does instead:
  - Routed experts (most of the 95B): copied **bit-exact** MXFP4 (g32 E8M0 scales). Pure re-layout.
  - Trunk (attention, shared experts, router, MTP projections; about 6 GB, shipped as MXFP8 + BF16):
    - `--trunk-bits 8` (default): MLX affine 8-bit g64. Slightly lossy, fast. This is what the served
      `*-mxfp4-a8-mtp` builds use.
    - `--trunk-bits 16`: BF16, lossless (FP8 -> BF16 is exact). Bigger and slower.
  - Vision tower stays at release precision. MTP head is included unless `--no-mtp` is given.
  - 12 s and about 18 GB RAM for the 95B Nano; output 58.4 GB at trunk-bits 8.

## Files

| File | Purpose |
|---|---|
| `convert.py` | Unmodified copy from `3f5a9865`. Uses relative imports (`..deepseek_v41.sharding`, `.config`), so it must run as part of an installed `omlx` package. |
| `run_convert.sh` | Loads `convert.py` as `omlx.patches.mistral_large5.convert` inside the **installed** oMLX (Homebrew oMLX Python by default; set `OMLX_PY` to override), runs it, then runs `fix_quant_config.py` on the output. |
| `loadtest.py` | Strict lazy load check (see the end of this file). |
| `fix_quant_config.py` | Rewrites only `config.json` (backup `config.json.bak`) with one quantization spec per quantized module, read from the safetensors headers. Stdlib only, idempotent; `--check` reports without writing. |

## Why fix_quant_config.py is needed (loader change in the merge)

- The loader at `3f5a9865` worked out each tensor's format from its files: `.scales` plus `.biases` means affine, `.scales`
  alone means MXFP.
- The merged loader (main `89611ae6`+) reads per-module specs from `config["quantization"]` and falls back to the default
  (MXFP4 g32). The merged `config.py` also no longer adds that default.
- convert.py writes only the default, so on the merged loader the 209 affine-8 trunk modules would be mis-read as MXFP4,
  and the strict load fails on unexpected `.biases`.
- Verified 2026-12-18 with a strict lazy load (zero arrays built from the headers, nothing evaluated):

| Loader | config.json as convert.py wrote it | After `fix_quant_config.py` |
|---|---|---|
| merged main `21b25c40` | FAILS | loads (209 affine8 + 58 mxfp4 modules) |
| 0.8.6rc2 + backport `pr6567-merged-perf-on-0.8.6rc2.diff` | FAILS (same loader as main) | loads |
| 0.8.6rc2 + day-one `pr6567-mistral_large5-on-0.8.6rc2.diff` | loads | loads (the extra entries are harmless) |

- `convert.py` imports cleanly against both code bases.

## Usage

```sh
local-patches/mistral_large5-convert/run_convert.sh \
  --src <official Mistral release dir> \
  --dst <models dir>/<name>-mxfp4-a8-mtp --trunk-bits 8
```

## With the backport diff, or after a brew upgrade to a release that contains the merge

1. Run `fix_quant_config.py <dir>` (or `--check` first) on every existing convert.py build, e.g. `mistralai_NemoChonk-Nano-95B-A7B-Preview-mxfp4-a8-mtp`.
2. New builds: use `run_convert.sh`; it runs the fix automatically.
3. Not yet tested: a full conversion **run** on the merged code. Only import and load were checked. If the merged
   `config.py` or `deepseek_v41/sharding.py` change again, re-check.

`loadtest.py <omlx-root-on-sys.path> <model dir>` repeats the strict lazy load check (run with oMLX's Python, `-I`;
for merged code, point it at a `git worktree` of upstream/main). It never evaluates weights and never touches the server.
