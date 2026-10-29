#!/usr/bin/env python3
"""Compatibility shim. The schema now lives in emit.py.

It was merged there so a job stages one file instead of three: staging the
wrong version of one of three files has already cost this project a re-run.
Kept so existing callers (validate.py, emit_smoke.sbatch) do not break.
New code should import emit directly.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from emit import (  # noqa: F401,E402
    SCHEMA, STAGES, OUTCOMES, SEQ_SOURCES, OPS, METRICS, ENVELOPE, KINDS,
    ID_RE, SpecError, utc_now, check_kind, check_stage, check, check_rule,
    evaluate, rule_fingerprint, STRICT_V1, REPO_V1, RULES,
)
