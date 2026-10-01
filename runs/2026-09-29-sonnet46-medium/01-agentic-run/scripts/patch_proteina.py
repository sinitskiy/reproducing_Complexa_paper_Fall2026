"""Patch proteina.py: load AE to CPU, delete encoder (not needed at inference), then move to GPU.

The AE checkpoint (complexa_ae.ckpt, 3.9 GB) overflows an 8 GiB GPU when loaded in float32
after the main model already occupies 4.24 GiB. The encoder is never used during generation
(only the decoder is). Deleting it before moving to GPU cuts the AE VRAM footprint by ~half
(from ~3.9 GiB to ~1.95 GiB), which fits in the remaining 2.67 GiB of headroom.
"""
import sys

path = "/home/ritwi/complexa/src/proteinfoundation/proteina.py"

with open(path) as f:
    src = f.read()

# Remove any previous patch variant first
prev_patch = (
    "        # Load to CPU first (avoids OOM when main model already occupies GPU),\n"
    "        # then cast to bfloat16 (halves AE footprint; model was trained with bf16).\n"
    "        # Encoder is not needed during inference; drop it immediately to save VRAM.\n"
    "        autoencoder = AutoEncoder.load_from_checkpoint(ae_ckp_path, map_location='cpu')\n"
    "        autoencoder = autoencoder.bfloat16()\n"
    "        if hasattr(autoencoder, 'encoder') and autoencoder.encoder is not None:\n"
    "            del autoencoder.encoder\n"
    "            autoencoder.encoder = None"
)
original_load = (
    "        # Load and freeze parameters\n"
    "        autoencoder = AutoEncoder.load_from_checkpoint(ae_ckp_path)"
)

if prev_patch in src:
    src = src.replace(prev_patch, original_load, 1)
    print("Reverted previous bfloat16 patch")

# Now apply the correct patch
old = (
    "        # Load and freeze parameters\n"
    "        autoencoder = AutoEncoder.load_from_checkpoint(ae_ckp_path)"
)

new = (
    "        # Load the AE to CPU first to avoid GPU OOM (main model already takes 4+ GiB).\n"
    "        # Delete the encoder before moving to GPU — only the decoder is used during\n"
    "        # generation, so this cuts the AE GPU footprint from ~3.9 GiB to ~1.95 GiB.\n"
    "        import gc\n"
    "        autoencoder = AutoEncoder.load_from_checkpoint(ae_ckp_path, map_location='cpu')\n"
    "        if hasattr(autoencoder, 'encoder') and autoencoder.encoder is not None:\n"
    "            del autoencoder.encoder\n"
    "            autoencoder.encoder = None\n"
    "            gc.collect()\n"
    "        autoencoder = autoencoder.cuda()"
)

if old not in src:
    print("ERROR: target string not found — file may have changed unexpectedly")
    sys.exit(1)

patched = src.replace(old, new, 1)

with open(path, "w") as f:
    f.write(patched)

print("OK: proteina.py patched (encoder-drop + cpu-load strategy)")
