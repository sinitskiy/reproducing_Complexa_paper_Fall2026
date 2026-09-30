#!/bin/bash
# Step 0: probe what this host actually is, before assuming anything.
# Run on the project laptop, 2026-09-29. Output captured verbatim in NOTES.md.
set -e

uname -a
system_profiler SPHardwareDataType | head -20
which nvidia-smi 2>/dev/null || echo "no nvidia-smi (expected: this is Apple Silicon, not an NVIDIA host)"
sysctl hw.memsize
df -h /
