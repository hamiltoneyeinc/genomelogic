#!/usr/bin/env python3
"""
GenomeLogic — Full Deterministic Empirical Audit (T2, SHA-256 Pinned Snapshots)
Reproduces all CSpec, VCI, ClinGen eRepo, ClinVar, Pejaver-cap, and collider-free kappa receipts.
"""
import os, re, json, gzip, csv, math, hashlib, random
from collections import Counter, defaultdict
import numpy as np
from scipy import stats

SCOUT_DIR = "/root/.trio/projects/mega-breakthroughs-20261217/scouts/clingen"
OUT_DIR = "/root/publication-kits/20261217-mega-breakthroughs/genomelogic/receipts"
os.makedirs(OUT_DIR, exist_ok=True)

CSPEC_PATH = os.path.join(SCOUT_DIR, "cspec_rulesets", "all_svi_rulesets.json")
EREPO_PATH = os.path.join(SCOUT_DIR, "erepo_all.tsv")
CLINVAR_PATH = os.path.join(SCOUT_DIR, "submission_summary.txt.gz")
VCI_PATH = os.path.join(SCOUT_DIR, "PathogenicityCalculator.js")

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

print("Hashing pinned primary inputs...")
input_hashes = {
    "all_svi_rulesets.json": {"bytes": os.path.getsize(CSPEC_PATH), "sha256": sha256_file(CSPEC_PATH)},
    "erepo_all.tsv": {"bytes": os.path.getsize(EREPO_PATH), "sha256": sha256_file(EREPO_PATH)},
    "submission_summary.txt.gz": {"bytes": os.path.getsize(CLINVAR_PATH), "sha256": sha256_file(CLINVAR_PATH)},
    "PathogenicityCalculator.js": {"bytes": os.path.getsize(VCI_PATH), "sha256": sha256_file(VCI_PATH)},
}
for k, v in input_hashes.items():
    print(f"  {k:28s}: {v['bytes']:12d} bytes  sha256={v['sha256']}")

# ============================================================================
# 1. OFFICIAL NIH/CLINGEN CSPEC REGISTRY AUDIT (260 RULESETS, 3-LEVEL TAXONOMY)
# ============================================================================
with open(CSPEC_PATH) as f:
    raw_cspec = json.load(f)

# Handle list or dict format
docs = raw_cspec if isinstance(raw_cspec, list) else raw_cspec.get("data", list(raw_cspec.values()))

# Canonical strengths & Tavtigian 2020 points
STRENGTH_POINTS = {
    "Pathogenic Very Strong": 8, "Very Strong": 8,
    "Pathogenic Strong": 4, "Strong": 4,
    "Pathogenic Moderate": 2, "Moderate": 2,
    "Pathogenic Supporting": 1, "Supporting": 1,
    "Benign Stand Alone": -8, "Stand Alone": -8, "Benign Standalone": -8,
    "Benign Strong": -4,
    "Benign Moderate": -2,
    "Benign Supporting": -1,
}

# Standard ACMG 28 base codes & default pathogenic/benign axis
PATH_BASES = ["PVS1", "PS1", "PS2", "PS3", "PS4", "PM1", "PM2", "PM3", "PM4", "PM5", "PM6", "PP1", "PP2", "PP3", "PP4", "PP5"]
BEN_BASES = ["BA1", "BS1", "BS2", "BS3", "BS4", "BP1", "BP2", "BP3", "BP4", "BP5", "BP6", "BP7"]

# Formal Clinical Admissibility Predicate A_v(S) — standard ACMG/ClinGen mutual exclusions
# Pairs of base codes that cannot simultaneously be applied to the same variant
MUTUAL_EXCLUSIONS = [
    ("PVS1", "PM4"),   # Null/LoF vs in-frame protein-length change
    ("PVS1", "PP3"),   # Standard SVI rule: do not combine PVS1 with PP3 (except splicing)
    ("PS1", "PM5"),    # Same AA change vs different missense at same residue
    ("PM2", "BA1"),    # Absent/rare vs >5% allele frequency
    ("PM2", "BS1"),    # Absent/rare vs greater than expected AF
    ("PM2", "BS2"),    # Absent/rare vs observed in healthy adult
    ("PP3", "BP4"),    # Computational pathogenic vs benign
    ("PS3", "BS3"),    # Functional damaging vs benign
    ("PP1", "BS4"),    # Co-segregation vs lack of segregation
    ("PVS1", "BP7"),   # Null vs silent
    ("PVS1", "BP1"),   # Null vs missense-only gene
    ("PS1", "BP7"),    # Same AA missense vs synonymous
    ("PM5", "BP7"),    # Novel missense vs synonymous
    ("PM1", "BP7"),    # Missense hotspot vs synonymous
    ("PM4", "BP3"),    # In-frame change in non-repeat vs repeat
]

def normalize_strength(s):
    if not s:
        return None
    s = s.strip()
    s_low = s.lower().replace("_", " ").replace("-", " ")
    s_low = re.sub(r"\s+", " ", s_low)
    if "stand" in s_low and "alone" in s_low:
        return "Stand Alone"
    if "very strong" in s_low:
        return "Very Strong"
    if "strong" in s_low:
        return "Strong"
    if "moderate" in s_low:
        return "Moderate"
    if "supporting" in s_low:
        return "Supporting"
    return s

def parse_criterion_label(label):
    """Map CSpec criterion label like 'PS2_Very Strong' or 'PVS1' to (base, axis, strength)."""
    label = label.strip()
    if "_" in label:
        base, rest = label.split("_", 1)
        st = normalize_strength(rest)
    else:
        base = label
        st = None
    base = base.strip()
    if base.startswith("P"):
        axis = "Pathogenic"
        if st is None:
            if base == "PVS1": st = "Very Strong"
            elif base.startswith("PS"): st = "Strong"
            elif base.startswith("PM"): st = "Moderate"
            elif base.startswith("PP"): st = "Supporting"
    elif base.startswith("B"):
        axis = "Benign"
        if st is None:
            if base == "BA1": st = "Stand Alone"
            elif base.startswith("BS"): st = "Strong"
            elif base.startswith("BM"): st = "Moderate"
            elif base.startswith("BP"): st = "Supporting"
    else:
        axis = "Unknown"
    return base, axis, st

# Inspect exact JSON schema of rulesets
def extract_rulesets(docs):
    out = []
    for doc in docs:
        doc_id = doc.get("entId") or doc.get("id") or doc.get("docId") or "unknown"
        name = doc.get("name") or doc.get("title") or ""
        version = doc.get("version") or ""
        status = doc.get("status") or ""
        rsets = doc.get("ruleSets") or []
        if not rsets and ("rules" in doc or "criteriaCodes" in doc):
            rsets = [doc]
        for rs in rsets:
            out.append({
                "doc_id": doc_id,
                "doc_name": name,
                "version": version,
                "status": status,
                "rs_id": rs.get("entId") or rs.get("id") or doc_id,
                "rs_name": rs.get("name") or name,
                "rules": rs.get("rules") or {},
                "criteria": rs.get("criteriaCodes") or rs.get("criteria") or doc.get("criteriaCodes") or [],
                "raw_rs": rs,
                "raw_doc": doc,
            })
    return out

rulesets = extract_rulesets(docs)
print(f"\nLoaded {len(docs)} SVI docs -> {len(rulesets)} RuleSets.")

# Count rule types & operators
n_main_only = n_point_only = n_both = n_empty = 0
op_counts = Counter()
main_templates = defaultdict(list)

CLASS_ORDER_PATH = {"Uncertain Significance": 0, "Likely Pathogenic": 1, "Pathogenic": 2}
CLASS_ORDER_BEN = {"Uncertain Significance": 0, "Likely Benign": 1, "Benign": 2}

def canonical_class(lbl):
    if not lbl:
        return "Uncertain Significance"
    l = lbl.strip().lower()
    if "likely pathogenic" in l: return "Likely Pathogenic"
    if "pathogenic" in l: return "Pathogenic"
    if "likely benign" in l: return "Likely Benign"
    if "benign" in l: return "Benign"
    return "Uncertain Significance"

def eval_cond(cnt, cond):
    # cond is like {"min": 1, "max": 1} or {"operator": "==", "value": 1} or ">=1" or "==1"
    if isinstance(cond, str):
        m = re.match(r"^(==|>=|<=|>|<|=)\s*(\d+)$", cond.strip())
        if not m:
            return False
        op, val = m.group(1), int(m.group(2))
        if op in ("==", "="): return cnt == val
        if op == ">=": return cnt >= val
        if op == "<=": return cnt <= val
        if op == ">": return cnt > val
        if op == "<": return cnt < val
    elif isinstance(cond, dict):
        op = cond.get("operator") or cond.get("op")
        val = cond.get("value")
        if op is not None and val is not None:
            val = int(val)
            if op in ("==", "="): return cnt == val
            if op == ">=": return cnt >= val
            if op == "<=": return cnt <= val
            if op == ">": return cnt > val
            if op == "<": return cnt < val
        mn = cond.get("min")
        mx = cond.get("max")
        ok = True
        if mn is not None: ok = ok and (cnt >= int(mn))
        if mx is not None: ok = ok and (cnt <= int(mx))
        return ok
    elif isinstance(cond, (int, float)):
        return cnt == int(cond)
    return False

def parse_main_rules(mr):
    """Parse CSpec mainRules into list of (target_class, [dict_of_strength_conds])."""
    # Let's handle exact CSpec JSON structure
    parsed = []
    if isinstance(mr, list):
        for entry in mr:
            cls = canonical_class(entry.get("label") or entry.get("classification") or entry.get("entContent") or "")
            clauses = entry.get("clauses") or entry.get("rules") or entry.get("conditions") or []
            if not clauses and isinstance(entry.get("criteria"), list):
                clauses = [entry.get("criteria")]
            parsed.append((cls, clauses, entry))
    elif isinstance(mr, dict):
        for k, v in mr.items():
            cls = canonical_class(k)
            parsed.append((cls, v, {k: v}))
    return parsed

# Quick schema check on first non-empty mainRules
for rs in rulesets:
    if rs["rules"].get("mainRules"):
        sample_mr = rs["rules"]["mainRules"]
        print("Sample mainRules keys/type:", type(sample_mr).__name__, str(sample_mr)[:450])
        break
for rs in rulesets:
    if rs["rules"].get("pointRules"):
        sample_pr = rs["rules"]["pointRules"]
        print("Sample pointRules keys/type:", type(sample_pr).__name__, str(sample_pr)[:350])
        break
for rs in rulesets:
    if rs["criteria"]:
        print("Sample criteria[0]:", str(rs["criteria"][0])[:350])
        break
