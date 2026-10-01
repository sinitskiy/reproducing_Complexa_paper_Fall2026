"""Revert the bfloat16 cast on the main model in generate.py.
Load the model to CPU first to prevent it from blocking GPU memory during AE load,
then move it to GPU WITHOUT changing dtype (checkpoint is already in bfloat16).
"""
import sys

path = "/home/ritwi/complexa/src/proteinfoundation/generate.py"

with open(path) as f:
    src = f.read()

# Remove the prior patch (if applied) and restore the original
old_patched = (
    "    # Load main model to CPU first to avoid competing with AE for VRAM during __init__.\n"
    "    # Then cast to bfloat16: the model was trained with bf16 and inference is numerically\n"
    "    # equivalent; this halves the GPU footprint from ~4.2 GiB to ~2.1 GiB on 8 GiB GPUs.\n"
    "    model = Proteina.load_from_checkpoint(\n"
    "        ckpt_file,\n"
    "        strict=False,\n"
    "        map_location='cpu',\n"
    "        autoencoder_ckpt_path=cfg.get(\"autoencoder_ckpt_path\"),\n"
    "    )\n"
    "    model = model.bfloat16()"
)

original = (
    "    model = Proteina.load_from_checkpoint(\n"
    "        ckpt_file,\n"
    "        strict=False,\n"
    "        autoencoder_ckpt_path=cfg.get(\"autoencoder_ckpt_path\"),\n"
    "    )"
)

if old_patched in src:
    patched = src.replace(old_patched, original, 1)
    with open(path, "w") as f:
        f.write(patched)
    print("OK: generate.py reverted to original")
elif original in src:
    print("OK: generate.py already at original (no change needed)")
else:
    print("ERROR: neither old_patched nor original found in generate.py")
    sys.exit(1)
