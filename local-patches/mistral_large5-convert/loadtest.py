import sys, json, struct
from pathlib import Path
wt, mdir = sys.argv[1], sys.argv[2]
sys.path.insert(0, wt)
import mlx.core as mx
import omlx; assert omlx.__file__.startswith(wt), omlx.__file__
from omlx.patches.mistral_large5 import loading
DT = {"U32": mx.uint32, "U8": mx.uint8, "BF16": mx.bfloat16, "F16": mx.float16, "F32": mx.float32, "I32": mx.int32}
def fake_load(path):
    with open(path, "rb") as f:
        n = struct.unpack("<Q", f.read(8))[0]; h = json.loads(f.read(n))
    h.pop("__metadata__", None)
    return {k: mx.zeros(v["shape"], dtype=DT[v["dtype"]]) for k, v in h.items()}
loading.mx.load = fake_load            # lazy zeros, never evaluated
loading.load_processor = lambda *a, **k: None
model, _ = loading.load(mdir, lazy=True, load_mtp=True)
from mlx.utils import tree_flatten
import mlx.nn as nn
qs = {}
for p, m in model.named_modules():
    if isinstance(m, (nn.QuantizedLinear, nn.QuantizedEmbedding)) or hasattr(m, "bits") and hasattr(m, "mode"):
        qs[(m.mode, m.bits, m.group_size)] = qs.get((m.mode, m.bits, m.group_size), 0) + 1
print("LOAD OK (strict) params:", len(tree_flatten(model.parameters())), "quantized modules:", qs)
