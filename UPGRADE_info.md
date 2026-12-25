# Homebrew oMLX with this fork's pull requests

Updated 25 December 2026 (oMLX 0.8.9). Machine: M5 Max, 128 GB unified memory.

**Current (since 25 Dec 2026): oMLX 0.8.9, unpinned, patched with two local diffs** for Hy4.1 Flash and its built-in DFly2.1 drafter. Both PRs are open upstream; the diffs pin them to the tested commits.

| Diff in `local-patches/` | Upstream PR | Commit | Purpose |
|---|---|---|---|
| `pr7000-hy41-dfly21-on-0.8.9.diff` | [#7000](https://github.com/jundot/omlx/pull/7000) | `e1c00847` | loads and runs the DFly2.1 drafter |
| `pr7038-oq-keep-dfly21-bf16-on-0.8.9.diff` | [#7038](https://github.com/jundot/omlx/pull/7038) | `d77ef717` | keeps that drafter in BF16 when quantizing; needed **before** an oQ build, or #7000 refuses the drafter |

Tested on 0.8.9 plus both diffs: the Hy4 and oQ tests pass (851 passed), and the real drafter's tensor layout fits the loader. Not tested yet: a full quantization or generation with real weights.

**No longer needed (all in 0.8.9):** `c:46a31ded` and [#5930](https://github.com/jundot/omlx/pull/5930) (Trust Remote Code for oQ/oQe, used on 0.8.5) and [#6567](https://github.com/jundot/omlx/pull/6567) (Mistral 5 Nano, used on 0.8.6rc2). Don't apply them again: `--check c:46a31ded` reports FAIL on 0.8.9 instead of "already in", because that code has changed since. Models whose tokenizer ships custom code still need *Trust Remote Code* turned on for the source model (Model Settings, then Save).

## Setup

| | Where | Managed by |
|---|---|---|
| oMLX runtime | Homebrew `omlx` (tap `jundot/omlx`, built `--with-grammar`: xgrammar + torch for constrained JSON/schema output), `/opt/homebrew/opt/omlx/libexec` | `brew upgrade` (keeps the install options) |
| Fork patches | applied on top of Homebrew's files by [`scripts/brew-apply-prs.sh`](scripts/brew-apply-prs.sh) | this repo |
| Native kernels | copied from the official release wheel by `~/AI/tools/omlx-kernels/omlx-wheel-kernels.sh` | rerun after every upgrade |
| Development | `~/opt/omlx` (fork `x746b/omlx`, remote `upstream` = `jundot/omlx`) | git |
| Splash (GGUF engine) | Homebrew `splash` (tap `incoai/tap`) | `brew upgrade`, independent of oMLX |
| Settings, logs, models | `~/.omlx`, `~/AI/models` | untouched by all of the above |

Ripple/MiMo pull requests applied up to oMLX 0.8.4 (history):

| PR | Patch | Branch | State (26 Nov 2026) |
|---|---|---|---|
| [#5436](https://github.com/jundot/omlx/pull/5436) | Ripple-65B Preview serving + oQ calibration | `feat/ripple-65b` | open |
| [#5437](https://github.com/jundot/omlx/pull/5437) | Ripple single-request DFlash2 (stacked on #5436) | `feat/ripple-dflash2` | draft |
| [#5455](https://github.com/jundot/omlx/pull/5455) | MiMo V2 SSD expert offload + Flash Lightning MTP | `feat/mimo-expert-offload` | open, **no longer applied** (dropped 28 Nov 2026) |

#5437 contains #5436's commit, so the script applies only #5437 for both.

Since 28 Nov 2026 only the Ripple PRs (#5436/#5437) are re-applied after upgrades. #5455 stays open upstream but is no longer needed locally (the resident MiMo REAP25 runs with MTP off and needs no SSD offload).

## The patch script

```sh
P=~/opt/omlx/local-patches
PATCHES=(file:$P/pr7000-hy41-dfly21-on-0.8.9.diff file:$P/pr7038-oq-keep-dfly21-bf16-on-0.8.9.diff)
scripts/brew-apply-prs.sh --check "${PATCHES[@]}"  # test only, changes nothing
scripts/brew-apply-prs.sh "${PATCHES[@]}"          # apply (server stopped)
scripts/brew-apply-prs.sh --status                 # what is applied; warns if an upgrade wiped it
scripts/brew-apply-prs.sh --revert                 # restore Homebrew's original files
```

What it does:

1. Finds Homebrew's oMLX (`brew --prefix omlx`) and its version.
2. Downloads each PR's metadata, commit list and diff from GitHub (`GITHUB_TOKEN` optional, for the API rate limit). An argument `c:<sha>` stands for a single upstream commit (a fix on main without a PR); arguments are applied in the order given. `file:<path>` uses a local diff instead of downloading one.
3. Skips a PR whose commits are all inside another listed PR (stacked branches).
4. Applies the diffs, in order, to a scratch copy of the `omlx` package. Only `omlx/*` paths; tests and docs are left out. A diff that is already present is skipped. If any diff fails, it stops and changes nothing.
5. Backs up every file it will touch to `libexec/.omlx-prs/backup`, copies the patched files in, clears `__pycache__`, and checks that `omlx.cli` still imports.
6. Records what it applied inside the Cellar (removed by an upgrade, together with the patched files) and in `~/.config/omlx-prs/last-applied` (kept), so `--status` can tell when an upgrade wiped the patches.

It needs only Homebrew oMLX, git, curl and macOS's stock bash; it uses Homebrew oMLX's own Python for JSON. Anyone with Homebrew oMLX can run it with their own PR numbers, or with `--repo` for another fork.

Verified on 21 Nov 2026 against v0.8.2: applying the GitHub diffs of #5437 and #5455 to stock v0.8.2 gives a tree byte-identical to `v0.8.2` + the 4 cherry-picked commits, on which the Ripple, DFlash, MoE offload, DeepSeek V4.1 offload, Inkling and Hy4 tests passed (262 passed, 9 skipped, 1 failed). The failure, `test_hy_v4.py::test_nax_paths_match_their_references`, fails the same on stock v0.8.2: it needs the optional custom Metal kernels, which the Homebrew build does not include. Hy4's indexer then uses the plain MLX path (slower, not broken).

Verified on 26 Nov 2026 against v0.8.4: #5436/#5437 applied unchanged. #5455 conflicted, because 0.8.4 added Ling (#5634) and Inkling 2 (#5657) to the same expert-offload model-type lists; the branch was rebased onto v0.8.4 keeping both sides' entries, and force-pushed. The GitHub diffs of #5437 and the rebased #5455 touch no common files, and applied to stock v0.8.4 they give `omlx/*` files byte-identical to the tested tree. Offload, MiMo, Ripple, DFlash and Inkling tests: 353 passed, 16 skipped, 0 failed. In the full suite (stopped at 45%), only `test_glm5_next_mtp.py::test_split_k_batched_decode_matches_rows_alone` (2 cases) failed, and it fails the same on stock v0.8.4.

## Upgrading oMLX

```sh
# 1. Stop the oMLX server.
brew services stop omlx
cd ~/opt/omlx
brew update
brew info omlx | head -2                           # new stable version?
gh release list -R jundot/omlx -L 3                # release notes: did #7000 / #7038 land?

# 2. Upgrade, keeping the old version's folder as a fallback.
HOMEBREW_NO_INSTALL_CLEANUP=1 brew upgrade omlx   # oMLX is unpinned since 0.8.5

# 3. Put the native kernels back.
~/AI/tools/omlx-kernels/omlx-wheel-kernels.sh --check
~/AI/tools/omlx-kernels/omlx-wheel-kernels.sh

# 4. Re-apply the patches the new release does not include yet.
P=~/opt/omlx/local-patches
PATCHES=(file:$P/pr7000-hy41-dfly21-on-0.8.9.diff file:$P/pr7038-oq-keep-dfly21-bf16-on-0.8.9.diff)
scripts/brew-apply-prs.sh --check "${PATCHES[@]}"
scripts/brew-apply-prs.sh "${PATCHES[@]}"
scripts/brew-apply-prs.sh --status

# 5. Start the server and run the checks below.
brew services start omlx
```

- A PR merged upstream and included in the release: the script reports "already in oMLX X" and skips it. Drop it from the command afterwards. If the code changed again after the merge, it can report FAIL instead, so check the PR on GitHub before rebasing.
- A PR that no longer applies: the script stops with the failing hunks and nothing changes. For this fork's own PRs, rebase the branch onto the release in `~/opt/omlx`, push it (the PR diff updates), and rerun. For other PRs, try the PR number first, since its author may have updated it; otherwise rebase the diff and save it in `local-patches/`. Until then, either run the new version without that PR, or go back to the previous version (below).
- `brew upgrade` (all formulas) and `brew reinstall omlx` also replace the patched files. oMLX is not pinned, so run `--status` after any of them.
- History: 0.8.5's Homebrew install returned HTTP 500 on every route (fastapi 0.165.1 + opentelemetry-api 1.46.0, [#5962](https://github.com/jundot/omlx/issues/5962)). Fix: `uv pip install --python /opt/homebrew/opt/omlx/libexec/bin/python3 "opentelemetry-api==1.45.2"`, then remove the leftover `opentelemetry_api-1.46.0.dist-info` and `opentelemetry/logs` (Homebrew strips RECORD files, so the uninstall leaves them). An upgrade or reinstall may bring it back until a release pins the version ([#5963](https://github.com/jundot/omlx/pull/5963)).

### Going back to the previous version

With `HOMEBREW_NO_INSTALL_CLEANUP=1` the previous version's folder stays in the Cellar until `brew cleanup omlx`. Run it directly; its patches are still applied, since they live inside that folder:

```sh
ls /opt/homebrew/Cellar/omlx/
/opt/homebrew/Cellar/omlx/<old>/bin/omlx serve
```

Once the new version is verified: `brew cleanup omlx`.

## Checks after patching

Current patches (Hy4.1 Flash), to run once the oQ4e of `Blackfrost-Research/Hy4.1-flash-DERISKED` is built:

- The drafter tensors in the oQ4e are BF16.
- It loads with SSD N-gram Offload and Lightning MTP on, and generates a short completion.
- Compare speed with the drafter off, at depth 3 and at Fixed 4.

Checks for the earlier Ripple/MiMo patches and other models:

1. **Ripple + DFlash2.** Load `ricursiveAI_Ripple-65B-Preview-oQ8e`, generate a short completion. Enable DFlash, select `ricursiveAI_Ripple-65B-Preview-DFlash2`, send one request. Expect `DFlash drafter attached to engine` at load and an `accept=…` count after generation (`~/.omlx/logs/server.log`).
2. **MiMo offload + MTP.** Load `TensorFold_MiMo-V2.6-Flash-RL-MLX-4bit-MTP` with SSD expert offload and Lightning MTP on; generate a short completion.
3. **Inkling-2-Mini** (needs oMLX >= 0.8.1). Load `mlx-community_Inkling-2-Mini-oQ4e-mtp`: a text prompt, an image prompt, then with MTP on. On 0.8.4 also `orcarouter_Inkling-2-Mini-abliterated-MLX-…-16GB` with MTP on: expect `Inkling 2 DSpark drafter loaded` for it (see the borrowed draft head below).
4. **Splash.** Load `orcarouter_Flint-abliterated-GGUF` and generate.
5. **Clients.** mycli against `http://127.0.0.1:8000/v1`; the admin dashboard opens.

If a model failed to load before a fix, click **Reload models** or restart oMLX (it caches load failures).

## Benchmarks

### oMLX 0.8.4 (26 Nov 2026)

Same machine and benchmark settings as the 21 Nov runs below (oMLX admin benchmark, engine Auto, context "Code (Python)", M5 Max 128 GB).

**Inkling-2-Mini official release** (`thinkingmachines/Inkling-2-Mini`, DSpark draft on), single request:

| Test | 0.8.2 + PRs PP / TG TPS | 0.8.4 stock PP / TG TPS | 0.8.4 + PRs PP / TG TPS |
|---|---:|---:|---:|
| PP1024/TG128 | 1559.9 / 52.1 | 2518.2 / 83.5 | 2569.8 / 74.8 |
| PP4096/TG128 | 1808.0 / 67.6 | 3201.1 / 84.7 | 3185.9 / 83.1 |
| PP8192/TG128 | 1781.0 / 53.2 | 3287.2 / 76.5 | 3212.6 / 72.1 |
| PP16384/TG128 | 1745.8 / 53.5 | 3121.7 / 103.8 | 3123.9 / 83.8 |
| PP32768/TG128 | 1627.0 / 69.8 | 2911.4 / 99.4 | 2937.2 / 88.5 |
| TTFT at 32K | 20.1 s | 11.3 s | 11.2 s |
| Peak MLX at 32K | 29.66 GB | 23.63 GB | 23.63 GB |

Continuous batching, PP1024/TG128, TG TPS for 1x / 2x / 4x: 0.8.2 52.1 / 61.1 / 93.7; 0.8.4 stock 83.5 / 87.5 / 120.8; 0.8.4 + PRs 74.8 / 94.2 / 116.1.

From 0.8.2 to 0.8.4, prefill is 61–85% faster (largest at 8K: 1781 → 3287 tok/s), decode at 16K is about 2x (53.5 → 103.8 tok/s), and peak memory at 32K is 6 GB lower. The lower TG of the patched 0.8.4 run is run-to-run noise, not the patches: every change in #5437 and #5455 is gated on `ricursive` (Ripple) or MiMo model types, and PP and TTFT match within 2%. TG over 128 tokens with MTP varies a lot; the stock run alone ranges 76.5–103.8 tok/s.

**Ripple-65B Preview oQ8e with DFlash2** (0.8.4 + PRs), single request PP / TG TPS: PP1024 406.2 / 14.1, PP4096 353.3 / 15.6, PP8192 346.9 / 11.8; peak 72.6–74.6 GB. Batch 1x / 2x / 4x TG: 14.1 / 14.9 / 27.1.

**MiMo-V2.6-Flash-RL 4-bit MTP** (`TensorFold_MiMo-V2.6-Flash-RL-MLX-4bit-MTP`, 160.7 GB, SSD expert offload + Lightning MTP, 0.8.4 + PRs), single request PP / TG TPS: PP1024 86.6 / 8.0, PP4096 288.2 / 7.5; peak 80.4–81.3 GB. Batch 1x / 2x TG: 8.0 / 12.1.

### Inkling-2-Mini abliterated (orcarouter) on 0.8.4, with a borrowed draft head (26 Nov 2026)

`orcarouter/Inkling-2-Mini-abliterated-MLX` (16 GB folder, mlx-vlm tensor layout). It did not load in 0.8.2/0.8.3 ("1849 parameters not in model"); 0.8.4 loads mlx-lm/mlx-vlm conversions (#5648, #5605), and it now runs on oMLX's own MLX engine, not through Splash.

The repo ships no `mtp.safetensors`, but its `config.json` declares the same `mtp_config` as the official release (`target_layer_ids [5, 23, 41, 48]`). oMLX attaches the bundled DSpark draft only when MTP is on and that file exists, so the official release's draft head is borrowed with a symlink:

```sh
cd ~/AI/models/llms/orcarouter_Inkling-2-Mini-abliterated-MLX-Inkling-2-Mini-abliterated-MLX-16GB
ln -s ../thinkingmachines_Inkling-2-Mini/mtp.safetensors mtp.safetensors
# then Model Settings -> Lightning MTP on, reload; log: "Inkling 2 DSpark drafter loaded"
```

The target verifies every drafted token, so output (and the abliteration) is unchanged; only acceptance could drop. First test: 74.9% of drafted tokens accepted, 2.67 tokens per step. Undo: `rm` the link and turn MTP off.

| Test | No draft: PP / TG TPS | Borrowed draft: PP / TG TPS |
|---|---:|---:|
| PP1024/TG128 | 2478.7 / 83.4 | 2574.6 / 107.3 |
| PP4096/TG128 | 3307.0 / 82.0 | 3155.8 / 112.2 |
| PP8192/TG128 | 3301.3 / 79.6 | 3191.7 / 89.5 |
| PP16384/TG128 | 3208.1 / 74.8 | 3083.8 / 92.9 |
| PP32768/TG128 | 2962.5 / 68.5 | 2873.1 / 115.0 |
| Peak MLX at 32K | 19.61 GB | 20.16 GB |

Continuous batching, PP1024/TG128, TG TPS for 1x / 2x / 4x: no draft 83.4 / 103.6 / 156.2; borrowed draft 107.3 / 99.0 / 126.8. Drafting helps single requests (+24–68% TG) but costs total throughput with several requests at once; for 4+ parallel requests MTP off is faster.

### Inkling-2-Mini oQ4e MTP (21 Nov 2026)

Model `mlx-community/Inkling-2-Mini-oQ4e-mtp` (16.8 GB; 26.4B total, 3.4B active, looped MoE). Homebrew oMLX 0.8.2 with #5437 and #5455 applied, M5 Max 128 GB. oMLX admin benchmark, engine Auto, context "Code (Python)".

Single request:

| Test | TTFT (ms) | TPOT (ms) | PP TPS | TG TPS | E2E (s) | Throughput | Peak MLX |
|---|---:|---:|---:|---:|---:|---:|---:|
| PP1024/TG128 | 659.5 | 17.99 | 1552.6 | 56.0 | 2.947 | 390.9 | 18.22 GB |
| PP4096/TG128 | 2268.4 | 15.13 | 1805.7 | 66.6 | 4.194 | 1007.1 | 20.41 GB |
| PP8192/TG128 | 4648.0 | 18.05 | 1762.5 | 55.9 | 6.944 | 1198.2 | 21.57 GB |
| PP16384/TG128 | 9516.3 | 17.50 | 1721.7 | 57.6 | 11.743 | 1406.1 | 23.61 GB |

Continuous batching, PP1024/TG128:

| Batch | TG TPS | Speedup | PP TPS | PP TPS/req | TTFT (ms) | E2E (s) |
|---|---:|---:|---:|---:|---:|---:|
| 1x | 56.0 | 1.00x | 1552.6 | 1552.6 | 659.5 | 2.947 |
| 2x | 64.9 | 1.16x | 1614.8 | 807.4 | 1243.3 | 5.164 |
| 4x | 97.4 | 1.74x | 1571.4 | 392.9 | 2486.3 | 7.763 |

Generation stays at 56–67 tok/s from 1K to 16K context, and peak memory grows only from 18 to 24 GB. The code context favours MTP drafting; plain chat may decode somewhat slower.

### Inkling-2-Mini official release vs oQ4e (21 Nov 2026)

Model `thinkingmachines/Inkling-2-Mini` (20.2 GB: the release as published, experts NVFP4 in layers 0–19 and MXFP8 in 20–23, everything else BF16, plus the DSpark draft). oMLX loads the raw ModelOpt checkpoint directly (`omlx/patches/inkling2/loader.py`). Same machine, oMLX build and benchmark settings as above.

Single request:

| Test | TTFT (ms) | TPOT (ms) | PP TPS | TG TPS | E2E (s) | Throughput | Peak MLX |
|---|---:|---:|---:|---:|---:|---:|---:|
| PP1024/TG128 | 653.9 | 18.79 | 1566.1 | 53.7 | 3.043 | 378.6 | 21.37 GB |
| PP4096/TG128 | 2292.7 | 16.90 | 1786.6 | 59.6 | 4.445 | 950.2 | 23.57 GB |
| PP8192/TG128 | 4580.9 | 18.94 | 1788.3 | 53.2 | 6.993 | 1189.8 | 24.72 GB |
| PP16384/TG128 | 9448.3 | 16.19 | 1734.1 | 62.2 | 11.510 | 1434.6 | 26.76 GB |

Continuous batching, PP1024/TG128:

| Batch | TG TPS | Speedup | PP TPS | PP TPS/req | TTFT (ms) | E2E (s) |
|---|---:|---:|---:|---:|---:|---:|
| 1x | 53.7 | 1.00x | 1566.1 | 1566.1 | 653.9 | 3.043 |
| 2x | 59.6 | 1.11x | 1613.9 | 807.0 | 1242.7 | 5.513 |
| 4x | 92.6 | 1.72x | 1576.7 | 394.2 | 2469.0 | 8.016 |

Comparison with oQ4e (16.8 GB):

| | Official release | oQ4e |
|---|---:|---:|
| Mean TG TPS, 4 single-request tests | 57.2 | 59.0 |
| Mean PP TPS, 4 single-request tests | 1719 | 1711 |
| Peak MLX, PP1024 → PP16384 | 21.4 → 26.8 GB | 18.2 → 23.6 GB |
| 4x batch TG TPS | 92.6 | 97.4 |

Prompt processing is the same; generation is about 3% slower (within run-to-run MTP variation: the official release is faster at 16K); memory is a constant ~3.2 GB higher. For about that cost the official release keeps every weight as published, so it is the default here. Both use the same chat template.

`netprojects/Inkling-2-Mini-MLX-4-8bit` (a lossless repack in mlx-vlm's tensor layout) does not load in oMLX 0.8.2: the Inkling 2 loader rejects 1269 of its 1271 tensors ("parameters not in model"). It accepts the raw release and oMLX's oQ layout only. 0.8.4 loads mlx-vlm-layout checkpoints (verified with orcarouter's, above); this repack was not retested.

## Development

Work on the PR branches in `~/opt/omlx` as before. Run tests against a release with a temporary worktree:

```sh
git fetch upstream --tags
git worktree add --detach ../omlx-test v0.8.4
cd ../omlx-test && git cherry-pick d0121686 7c25ed2d 64b82ef0 d68029c4
uv venv --python 3.11 .venv && uv pip install --python .venv/bin/python3 -e . pytest pytest-asyncio
.venv/bin/python3 -m pytest -q tests/test_ripple.py tests/test_moe_offload_compat.py
cd ~/opt/omlx && git worktree remove --force ../omlx-test && uv cache prune
```

The test venv lives in the worktree and goes with it; `uv cache prune` drops the ~1.5 GB of wheels the install leaves in `~/.cache/uv`. (The old `~/opt/omlx/.venv`, which borrowed Homebrew oMLX's packages, was removed on 5 Dec 2026.)

## Native custom kernels

Homebrew builds oMLX without the native kernels unless it is installed with `--with-custom-kernel`, which needs full Xcode. Instead, `~/AI/tools/omlx-kernels/omlx-wheel-kernels.sh` copies the precompiled kernels from the matching official release wheel, after checking its SHA-256 and that it fits the installed version. On 25 Dec 2026 all five kernel packages it checks are available on 0.8.9 with both patches applied. The patches do not touch `custom_kernels/`.
