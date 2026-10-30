# Runs ON the cluster (system python3, stdlib only). Reads the shipped target files and reports chains + residue ranges.
import sys, collections
root = sys.argv[1]
files = {
 "TrkA":   "assets/target_data/alpha_proteo_targets/1www_cropped.pdb",
 "IFNAR2": "assets/target_data/bindcraft_targets/IFNAR2.pdb",
 "VEGFA":  "assets/target_data/alpha_proteo_targets/1bj1_cropped.pdb",
}
hot = {"TrkA": ["X294","X296","X333"], "IFNAR2": ["A45","A73","A75","A77","A89","A91"], "VEGFA": ["W81","W83","W91"]}
for name, rel in files.items():
    res = collections.OrderedDict()
    for line in open(f"{root}/{rel}"):
        if line.startswith("ATOM"):
            ch, num, ic, rn = line[21], int(line[22:26]), line[26], line[17:20]
            res.setdefault(ch, collections.OrderedDict())[(num, ic)] = rn
    print(f"== {name}: {rel}")
    for ch, d in res.items():
        nums = [k[0] for k in d]
        gaps = [(a, b) for a, b in zip(nums, nums[1:]) if b - a != 1]
        print(f"   chain {ch}: residues {min(nums)}-{max(nums)}  n={len(nums)}  gaps={gaps}")
    for h in hot[name]:
        ch, n = h[0], int(h[1:])
        print(f"   hotspot {h}: {'present '+res[ch][(n,' ')] if ch in res and (n,' ') in res[ch] else 'MISSING'}")
