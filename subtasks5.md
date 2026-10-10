# Subtasks, Week 5 (Reproducing Complexa, Didi et al. ICLR 2026)

One entry per student, 2-3 sentences each, per HW5A. Add yours below, with your name under
`**Claimed by:**`. This file lives on `main` and is the only version of the list.

---

## Pre-register the duplicate-collapse rule and make unique-success counts reproducible
**Claimed by:** Jiahe Cao

Three incompatible clustering rules sit in this repo (leader clustering at 1 Angstrom Kabsch-aligned RMSD, single linkage at TM-score 0.6, single linkage at TM-score 0.5), the threshold the 2026-10-07 run actually used was chosen with no external source, and neither the cluster membership table nor any structure from that run was archived. No unique-success count in this project is therefore reproducible by a second party, which is a wider problem than any single cell in the week-4 scoring table. I will pre-register one identity-and-similarity cutoff with a cited basis, as `EVALUATION_PROTOCOL.md` section 3.6 requires, add cluster membership and folded structures to the brief's archival list, and re-derive the week-4 unique counts under the registered rule to report which of the three `+` scores survive it.
