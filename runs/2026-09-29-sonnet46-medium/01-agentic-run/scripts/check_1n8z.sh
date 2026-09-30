#!/bin/bash
curl -sL "https://files.rcsb.org/download/1N8Z.pdb" > /tmp/1n8z.pdb
echo "=== Chain C ATOM residues ==="
grep "^ATOM" /tmp/1n8z.pdb | awk '$5=="C" {print $6+0}' | sort -n | uniq > /tmp/chainC_resids.txt
cat /tmp/chainC_resids.txt | awk 'BEGIN{prev=-1} {
    if(prev!=-1 && $1!=prev+1) print "GAP: "prev+1" to "$1-1
    prev=$1
} END{print "last:",prev}'

echo ""
echo "=== Residues 99-115 specifically ==="
awk '$1>=99 && $1<=115' /tmp/chainC_resids.txt
