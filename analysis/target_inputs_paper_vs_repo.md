# Target inputs: reference paper vs. the authors' repository

Three targets checked by hand: **CD45**, **HER2-AAV**, **H1**.

## Sources

| What | Where |
|---|---|
| Paper | Table 4, p. 23, *"Selected protein targets with their structural information, binding specifications, and data source"* |
| Repo config | `configs/targets/targets_dict.yaml`, Proteina-Complexa at commit `618a5a0b34a5b038e8c124315f395273d71537ff` |
| Structures | `assets/target_data/`, same commit |
| Our transcription | `PROJECT.md`, section Targets |

All three rows in `PROJECT.md` were read against Table 4 and match it exactly, so none of
the differences below originate on our side.

## What the structure files contain

Residues enumerated from `ATOM`/`HETATM` records and collapsed into contiguous runs, not
inferred from first and last residue. The HER2 row is the control: it reports 237 distinct
residues across a 246-wide span in 2 segments, so gaps are detected rather than smoothed over.

| File | Chain | Distinct residues | Span | Segments |
|---|---|---|---|---|
| `bindcraft_targets/CD45.pdb` | A | 88 | 1–88 | 1 |
| `bindcraft_targets/HER2_cropped.pdb` | C | 237 | 23–268 | 2 — 23–101, 111–268 |
| `alpha_proteo_targets/5vli_cropped_fixed.pdb` | A | 321 | 5–325 | 1 |
| `alpha_proteo_targets/5vli_cropped_fixed.pdb` | B | 170 | 501–670 | 1 |

## Per-target comparison

| Target | Paper, Table 4 | Repo config | Structure file | Verdict |
|---|---|---|---|---|
| CD45 — residues | `d1 domain` | `A1-88` (entries 05–11, L38–97) | chain A = 1–88 | Dissolves — `d1 domain` is the prose name for chain A 1–88 |
| CD45 — hotspots | `A1` | 7 entries: `A1`, `A2`, `A3`, `A4`, `A1,A2`, `A2,A3`, `A3,A4` | — | **Open** — seven configurations run, one reported |
| HER2-AAV — residues | `C23-268` | `C23-101,C111-268` (L236–250) | chain C = 23–101, 111–268 | Dissolves — the config spells out a gap the structure does not contain |
| HER2-AAV — hotspots | `C165, C170` | `C170` (entry 27), `C165,C170` (entry 28) | — | **Open** — two configurations run, the paper lists both as one row |
| H1 — residues | `A1-50, A76-80, A107-111, A258-322, B1-68, B80-170` | `A5-325,B501-670` (L344–349) | A = 5–325, B = 501–670 | **Differs** — 321 residues against 125; not a renumbering |
| H1 — hotspots | `B21, B45, B52` | `B521, B545, B552` | — | Dissolves — same residues under a +500 offset on chain B |

## Measurements behind the H1 row

- Paper's chain-A fragments total **125** residues (50 + 5 + 5 + 65).
- The structure file holds **321** residues on chain A, contiguous.
- **200** residues are in the file and absent from the paper's fragment list.
- Residues **51–75**, which the paper's list excludes, are present — all 25 of 25.
- Residues **A1–A4**, which the paper's list includes, are absent from the file.
- Chain B is different in character: the paper's `B1-68, B80-170` total 159; under a +500
  offset these map to 501–568 and 580–670; the file holds 501–670 = 170, the same selection
  with the 11-residue gap B69–79 filled in. The hotspots map on the same offset with no
  residual.
- A renumbering preserves residue count, so the chain-A difference of 125 against 321 cannot
  be a numbering convention.

## Reproducibility note

CD45 and HER2-AAV are among the 19 targets in Figures 21 and 22. H1 is listed in Table 4 but
does not appear in those figures.

## Conclusion

The AI claim is partly right, and the way it splits is the useful part.

Scored as six sub-claims — residues and hotspots for each of three targets — **three dissolve,
one holds, two stay open.**

Three dissolve once the structure files are opened. `d1 domain` is simply the prose name for
CD45 chain A 1–88. HER2's two config ranges spell out a gap at C102–110 that the cropped
structure does not contain, which the paper's `C23-268` describes as one span. H1's hotspots go
the same way: `B21, B45, B52` and `B521, B545, B552` are the same residues under a +500 offset
on chain B.

H1's residue range holds. The paper selects 125 residues on chain A; the structure the repo
feeds contains 321, contiguous, including all 25 residues from 51–75 that the paper's fragment
list excludes. A renumbering preserves count, so this is a different selection, not a different
convention.

Two stay open, both the same question — which configuration produced the published number. CD45
has seven hotspot entries against the single `A1` the paper reports; HER2 has two entries where
the paper lists `C165, C170` as one row. The repository alone does not say which was used.

Worth noting what separated them: every claim that dissolved came from reading the config
against the paper without opening the structures, and both that survived needed the files to
confirm.

## Unverified

- The reason for HER2's C102–110 gap. Those residues are absent from the cropped structure;
  whether that reflects unresolved density in 1N8Z was not checked.
- That CD45's d1 domain is residues 1–88. The structure file contains chain A 1–88 and the paper
  says `d1 domain`, which is consistent, but the domain boundary was not confirmed against an
  independent source.
- That H1's chain-B hotspots are the same physical residues. The +500 offset maps `B21, B45, B52`
  onto `B521, B545, B552` with no residual, but residue identity was not checked.

## How to re-check this

```bash
cd <workspace>/third_party/Proteina-Complexa/assets/target_data
python3 - <<'EOF'
def residues(path):
    seen = set()
    for line in open(path):
        if line.startswith(("ATOM", "HETATM")):
            try: seen.add((line[21], int(line[22:26])))
            except ValueError: pass
    return seen

def segments(nums):
    nums = sorted(nums); rr = []; s = p = nums[0]
    for n in nums[1:]:
        if n == p + 1: p = n
        else: rr.append((s, p)); s = p = n
    rr.append((s, p)); return rr

for f in ("bindcraft_targets/CD45.pdb",
          "bindcraft_targets/HER2_cropped.pdb",
          "alpha_proteo_targets/5vli_cropped_fixed.pdb"):
    seen = residues(f)
    print(f)
    for ch in sorted({c for c, _ in seen}):
        nums = sorted(r for c, r in seen if c == ch)
        segs = segments(nums)
        print(f"  chain {ch}: n={len(nums)} span={nums[-1]-nums[0]+1} "
              f"segments={len(segs)} -> "
              + ", ".join(f"{a}-{b}" if a != b else str(a) for a, b in segs))
EOF
```
