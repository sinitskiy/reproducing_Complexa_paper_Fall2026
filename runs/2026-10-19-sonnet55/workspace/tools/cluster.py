#!/usr/bin/env python3
"""Structural clustering of successful binders (PROJECT.md §Evaluation step 5; survival rule S10).

Method (all constants carry their source, R1):
  * Binder chain is DETECTED, never hardcoded: the chain whose one-letter sequence equals the designed sequence of the
    sequence that succeeded. No match, or an empty coordinate array, raises (S10).
  * Pairwise similarity = best TM-score over all GAPLESS threadings of the shorter binder onto the longer one, normalised
    by the LONGER binder length (so a size mismatch is penalised, not shortcut), after Kabsch superposition plus a few
    refinement rounds on the residues that are close. Every pair is scored this way; no pair is merged or split by a
    length or chain-count shortcut.
  * Threading offsets need an overlap of at least 50% of the shorter chain (MIN_OVERLAP_FRAC). A pair with no admissible
    offset cannot be compared; it is counted as `uncomparable` and reported (it is treated as "different").
  * Clusters = connected components (single linkage) of pairs with TM >= TM_MERGE.
"""
import math
import numpy as np

TM_MERGE = 0.5            # source: chosen by me; 0.5 is the conventional same-fold TM-score cutoff (general knowledge, no file this session)
MIN_OVERLAP_FRAC = 0.5    # source: chosen by me, no external source
REFINE_ROUNDS = 4         # source: chosen by me, no external source
THREE2ONE = {"ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C", "GLN": "Q", "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I",
             "LEU": "L", "LYS": "K", "MET": "M", "PHE": "F", "PRO": "P", "SER": "S", "THR": "T", "TRP": "W", "TYR": "Y", "VAL": "V"}


def read_ca_chains(path):
    """{chain_id: (sequence, Nx3 CA coords)} from ATOM records; raises on a file with no CA atoms."""
    chains = {}
    for line in open(path):
        if line.startswith("ATOM") and line[12:16].strip() == "CA":
            ch = line[21]
            rn = line[17:20]
            xyz = (float(line[30:38]), float(line[38:46]), float(line[46:54]))
            seq, co = chains.setdefault(ch, ([], []))
            seq.append(THREE2ONE.get(rn, "X")); co.append(xyz)
    if not chains:
        raise ValueError(f"{path}: no CA atoms found (empty coordinate array)")
    return {ch: ("".join(s), np.asarray(c, dtype=float)) for ch, (s, c) in chains.items()}


def binder_ca(path, designed_seq):
    chains = read_ca_chains(path)
    hits = [ch for ch, (s, _) in chains.items() if s == designed_seq]
    if len(hits) != 1:
        raise ValueError(f"{path}: binder chain not uniquely identified by sequence (chains={ {c: len(v[0]) for c, v in chains.items()} }, "
                         f"matches={hits}, designed length={len(designed_seq)})")
    xyz = chains[hits[0]][1]
    if xyz.shape[0] == 0:
        raise ValueError(f"{path}: binder chain {hits[0]} has an empty coordinate array")
    return hits[0], xyz


def kabsch(P, Q):
    """rotation R and translation t minimising |R P + t - Q| (P,Q: n x 3)"""
    pc, qc = P.mean(0), Q.mean(0)
    H = (P - pc).T @ (Q - qc)
    U, _, Vt = np.linalg.svd(H)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    D = np.diag([1, 1, d])
    R = Vt.T @ D @ U.T
    return R, qc - R @ pc


def d0_of(L):
    return max(1.24 * (max(L, 19) - 15) ** (1.0 / 3.0) - 1.8, 0.5)


def tm_fixed(P, Q, L_norm):
    """TM-score of an equal-length, residue-matched pair after superposition + refinement."""
    d0 = d0_of(L_norm)
    n = P.shape[0]
    best = 0.0
    idx = np.arange(n)
    for _ in range(REFINE_ROUNDS):
        if idx.size < 3:
            break
        R, t = kabsch(P[idx], Q[idx])
        d = np.linalg.norm((P @ R.T + t) - Q, axis=1)
        tm = float(np.sum(1.0 / (1.0 + (d / d0) ** 2)) / L_norm)
        best = max(best, tm)
        keep = np.where(d < d0 + 1.0)[0]
        idx = keep if keep.size >= 3 else np.argsort(d)[:max(3, n // 2)]
    return best


def similarity(A, B):
    """best gapless-threading TM-score normalised by the longer chain; (score, n_offsets_tried)"""
    if len(A) > len(B):
        A, B = B, A                                  # A shorter
    La, Lb = len(A), len(B)
    min_ov = max(3, int(math.ceil(MIN_OVERLAP_FRAC * La)))
    best, tried = 0.0, 0
    for off in range(-(La - min_ov), Lb - min_ov + 1):   # A[i] <-> B[i+off]
        a0, b0 = max(0, -off), max(0, off)
        n = min(La - a0, Lb - b0)
        if n < min_ov:
            continue
        tried += 1
        best = max(best, tm_fixed(A[a0:a0 + n], B[b0:b0 + n], Lb))
    return best, tried


def similarity_fast(A, B):
    """Same quantity as `similarity`, vectorised over all threading offsets (weighted Kabsch, batched SVD)."""
    if len(A) > len(B):
        A, B = B, A
    La, Lb = len(A), len(B)
    min_ov = max(3, int(math.ceil(MIN_OVERLAP_FRAC * La)))
    offs = [o for o in range(-(La - min_ov), Lb - min_ov + 1) if min(La - max(0, -o), Lb - max(0, o)) >= min_ov]
    if not offs:
        return 0.0, 0
    K = len(offs)
    nmax = La
    P = np.zeros((K, nmax, 3)); Q = np.zeros((K, nmax, 3)); W = np.zeros((K, nmax))
    for k, off in enumerate(offs):
        a0, b0 = max(0, -off), max(0, off)
        n = min(La - a0, Lb - b0)
        P[k, :n] = A[a0:a0 + n]; Q[k, :n] = B[b0:b0 + n]; W[k, :n] = 1.0
    d0 = d0_of(Lb)
    best = np.zeros(K)
    for _ in range(REFINE_ROUNDS):
        ws = W.sum(1)
        ok = ws >= 3
        if not ok.any():
            break
        wsafe = np.where(ws > 0, ws, 1.0)[:, None]
        pc = (P * W[..., None]).sum(1) / wsafe
        qc = (Q * W[..., None]).sum(1) / wsafe
        Pc, Qc = (P - pc[:, None]) * W[..., None], (Q - qc[:, None]) * W[..., None]
        H = np.einsum("kni,knj->kij", Pc, Qc)
        U, _, Vt = np.linalg.svd(H)
        dsign = np.sign(np.linalg.det(np.einsum("kji,kmj->kim", Vt, U)))   # det(V U^T) with V = Vt^T
        dsign[dsign == 0] = 1.0
        Dm = np.zeros((K, 3, 3)); Dm[:, 0, 0] = 1; Dm[:, 1, 1] = 1; Dm[:, 2, 2] = dsign
        R = np.einsum("kji,kjm,kpm->kip", Vt, Dm, U)      # R = V D U^T
        Pt = np.einsum("kip,knp->kni", R, P - pc[:, None]) + qc[:, None]
        # note: P is superposed using weights only for the fit; TM is evaluated on ALL aligned residues of the offset
        mask = np.zeros_like(W)
        for k, off in enumerate(offs):
            a0, b0 = max(0, -off), max(0, off)
            mask[k, :min(La - a0, Lb - b0)] = 1.0
        d = np.linalg.norm(Pt - Q, axis=2)
        tm = (mask / (1.0 + (d / d0) ** 2)).sum(1) / Lb
        best = np.where(ok, np.maximum(best, tm), best)
        newW = ((d < d0 + 1.0) & (mask > 0)).astype(float)
        few = newW.sum(1) < 3
        if few.any():     # fall back to the closest half, as in the loop version
            for k in np.where(few)[0]:
                nn = int(mask[k].sum()); idx = np.argsort(np.where(mask[k] > 0, d[k], np.inf))[:max(3, nn // 2)]
                newW[k] = 0; newW[k, idx] = 1.0
        W = newW
    return float(best.max()), K


def cluster(items):
    """items: list of dicts with keys 'id', 'path', 'seq'. Returns (labels dict id->cluster idx, stats dict)."""
    n = len(items)
    stats = dict(n=n, pairs=n * (n - 1) // 2, pairs_compared_structurally=0, uncomparable=0, merges=0,
                 method=f"gapless-threading TM-score (norm. by longer chain), single linkage, TM>={TM_MERGE}, "
                        f"min overlap {MIN_OVERLAP_FRAC:.0%} of shorter chain", exercised=n >= 2)
    if n < 2:
        return ({it["id"]: 0 for it in items}, stats)
    coords = [binder_ca(it["path"], it["seq"])[1] for it in items]
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i in range(n):
        for j in range(i + 1, n):
            s, tried = similarity_fast(coords[i], coords[j])
            if tried == 0:
                stats["uncomparable"] += 1
                continue
            stats["pairs_compared_structurally"] += 1
            if s >= TM_MERGE:
                stats["merges"] += 1
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[ri] = rj
    roots = {}
    labels = {}
    for i, it in enumerate(items):
        labels[it["id"]] = roots.setdefault(find(i), len(roots))
    stats["clusters"] = len(roots)
    return labels, stats


if __name__ == "__main__":
    # self-test: a helix vs itself must merge; vs a shifted random walk must not
    rng = np.random.default_rng(0)
    t = np.arange(60) * 100 * math.pi / 180
    helix = np.stack([2.3 * np.cos(t), 2.3 * np.sin(t), 1.5 * np.arange(60)], 1)
    walk = np.cumsum(rng.normal(size=(60, 3)) * 2.0, axis=0)
    s_same, _ = similarity(helix, helix @ np.linalg.qr(rng.normal(size=(3, 3)))[0].T + 5)
    s_diff, _ = similarity(helix, walk)
    print(f"self-test: identical (rotated+shifted) TM={s_same:.3f} (expect ~1); helix vs random walk TM={s_diff:.3f} (expect < 0.5)")
    assert s_same > 0.95 and s_diff < TM_MERGE
    # fast version must agree with the loop version (same decisions), also for unequal lengths
    for La, Lb in [(60, 60), (45, 70), (80, 55)]:
        a = np.cumsum(rng.normal(size=(La, 3)) * 1.9, axis=0); b = np.cumsum(rng.normal(size=(Lb, 3)) * 1.9, axis=0)
        q = np.linalg.qr(rng.normal(size=(3, 3)))[0]
        for X, Y in [(a, b), (a, a @ q.T + 3.0), (a, np.vstack([a[5:] @ q.T, b[:10]]))]:
            s1, n1 = similarity(X, Y); s2, n2 = similarity_fast(X, Y)
            assert n1 == n2 and abs(s1 - s2) < 1e-6, (La, Lb, s1, s2, n1, n2)
    print("fast == loop on 9 random pairs (equal and unequal lengths)")
