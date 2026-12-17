#!/usr/bin/env python3
"""
GenomeLogic — Master Deterministic Empirical Audit (T2, SHA-256 Pinned Primary Snapshots).
Authoritative CSpec partition semantics: uses explicit `applicableCriteriaCodes` when present
and non-empty, otherwise counts criteria in `code_set` matching `partitionPath`.
"""
import csv
import gzip
import hashlib
import json
import math
import os
import random
import re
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

# ---------------------------------------------------------------------------
# Clinical Admissibility Predicate A_v(S) — ACMG/ClinGen Mutual Exclusions
# ---------------------------------------------------------------------------
MUTUAL_EXCLUSIONS = frozenset(
    frozenset(pair) for pair in [
        ("PVS1", "PM4"),   # Null/LoF vs in-frame length change
        ("PVS1", "PP3"),   # ClinGen SVI: do not stack PP3 on PVS1
        ("PS1", "PM5"),    # Same AA change vs different AA at same codon
        ("PM2", "BA1"),    # Absent/rare vs >5% AF
        ("PM2", "BS1"),    # Absent/rare vs high AF
        ("PM2", "BS2"),    # Absent/rare vs healthy adult observation
        ("PP3", "BP4"),    # Computational pathogenic vs benign
        ("PS3", "BS3"),    # Functional damaging vs benign
        ("PP1", "BS4"),    # Co-segregation vs non-segregation
        ("PVS1", "BP7"),   # Null vs silent
        ("PVS1", "BP1"),   # Null vs missense-only gene
        ("PS1", "BP7"),    # Same AA missense vs silent
        ("PM5", "BP7"),    # Novel missense vs silent
        ("PM1", "BP7"),    # Hotspot missense vs silent
        ("PM4", "BP3"),    # In-frame non-repeat vs repeat
        ("PS2", "PM6"),    # Confirmed vs assumed de novo
    ]
)

def base_of(code):
    return code.split("_")[0].strip().upper()

def parse_code_strength(tok):
    tok = tok.strip()
    if not tok:
        return None
    if "_" in tok:
        b, rest = tok.split("_", 1)
        b = b.strip().upper()
        r = rest.strip().lower().replace("_", " ").replace("-", " ")
        r = re.sub(r"\s+", " ", r)
        if "very strong" in r or r == "vs": st = "VS"
        elif "stand" in r or r == "ba1": st = "SA"
        elif "strong" in r or r == "s": st = "S"
        elif "moderate" in r or r == "m": st = "M"
        elif "supporting" in r or r == "p" or r == "sup": st = "P"
        else: return None
    else:
        b = tok.upper()
        if b == "PVS1": st = "VS"
        elif b in ("PS1", "PS2", "PS3", "PS4"): st = "S"
        elif b in ("PM1", "PM2", "PM3", "PM4", "PM5", "PM6"): st = "M"
        elif b in ("PP1", "PP2", "PP3", "PP4", "PP5"): st = "P"
        elif b == "BA1": st = "SA"
        elif b in ("BS1", "BS2", "BS3", "BS4"): st = "S"
        elif b in ("BP1", "BP2", "BP3", "BP4", "BP5", "BP6", "BP7"): st = "P"
        else: return None
    axis = "P" if b.startswith("P") else ("B" if b.startswith("B") else None)
    if axis is None:
        return None
    return (b, axis, st)

def partition_path_of(tok):
    p = parse_code_strength(tok)
    if p is None:
        return None
    _, ax, st = p
    if ax == "P":
        return {"VS": "Pathogenic.Very Strong", "S": "Pathogenic.Strong",
                "M": "Pathogenic.Moderate", "P": "Pathogenic.Supporting"}.get(st)
    else:
        return {"SA": "Benign.Stand Alone", "S": "Benign.Strong",
                "M": "Benign.Moderate", "P": "Benign.Supporting"}.get(st)

def norm_partition_path(pp):
    s = str(pp or "").strip()
    sl = s.lower().replace("_", " ")
    if "pathogenic" in sl:
        if "very strong" in sl: return "Pathogenic.Very Strong"
        if "strong" in sl: return "Pathogenic.Strong"
        if "moderate" in sl: return "Pathogenic.Moderate"
        if "supporting" in sl: return "Pathogenic.Supporting"
    if "benign" in sl:
        if "stand" in sl: return "Benign.Stand Alone"
        if "strong" in sl: return "Benign.Strong"
        if "moderate" in sl: return "Benign.Moderate"
        if "supporting" in sl: return "Benign.Supporting"
    return s

# Default standard ACMG+SVI strength-modified criterion pool when applicableCriteriaCodes is omitted
DEFAULT_PARTITION_CODES = {
    "Pathogenic.Very Strong": ["PVS1", "PS2_Very Strong", "PS3_Very Strong", "PS4_Very Strong", "PM3_Very Strong"],
    "Pathogenic.Strong":      ["PS1", "PS2", "PS3", "PS4", "PVS1_Strong", "PM3_Strong", "PP1_Strong"],
    "Pathogenic.Moderate":    ["PM1", "PM2", "PM3", "PM4", "PM5", "PM6", "PP1_Moderate", "PP3_Moderate"],
    "Pathogenic.Supporting":  ["PP1", "PP2", "PP3", "PP4", "PP5", "PM2_Supporting", "PM3_Supporting"],
    "Benign.Stand Alone":     ["BA1"],
    "Benign.Strong":          ["BS1", "BS2", "BS3", "BS4"],
    "Benign.Moderate":        ["BS1_Moderate", "BS2_Moderate", "BS3_Moderate"],
    "Benign.Supporting":      ["BP1", "BP2", "BP3", "BP4", "BP5", "BP6", "BP7", "BS2_Supporting", "BS3_Supporting"],
}

def is_clinically_admissible(code_set):
    bases = [base_of(c) for c in code_set]
    if len(bases) != len(set(bases)):
        return False
    bset = set(bases)
    for pair in MUTUAL_EXCLUSIONS:
        if pair.issubset(bset):
            return False
    return True

def eval_cond(cnt, cond_str):
    m = re.match(r"^\s*(==|>=|<=|>|<)\s*(-?\d+)\s*$", cond_str.strip())
    if not m:
        return None
    op, val = m.group(1), int(m.group(2))
    if op == "==": return cnt == val
    if op == ">=": return cnt >= val
    if op == "<=": return cnt <= val
    if op == ">": return cnt > val
    if op == "<": return cnt < val
    return None

def count_condition_matches(cond, code_set):
    """Authoritative CSpec matching: explicit applicableCriteriaCodes if non-empty, else partitionPath."""
    app = cond.get("applicableCriteriaCodes") or []
    if len(app) > 0:
        return len(code_set & set(app))
    pp = norm_partition_path(cond.get("partitionPath", ""))
    return sum(1 for c in code_set if partition_path_of(c) == pp)

def classify_rs(main_rules, code_set, repair_ge=False):
    fired = set()
    for r in main_rules:
        conds = r.get("conditions", [])
        if not conds:
            continue
        ok = True
        for c in conds:
            cnt = count_condition_matches(c, code_set)
            cstr = str(c.get("condition", "")).strip()
            if repair_ge and cstr.startswith("=="):
                cstr = ">=" + cstr[2:]
            if eval_cond(cnt, cstr) is not True:
                ok = False
                break
        if ok:
            fired.add(r.get("inference", ""))
    has_p = ("Pathogenic" in fired or "Likely Pathogenic" in fired)
    has_b = ("Benign" in fired or "Likely Benign" in fired)
    if has_p and has_b:
        return "CONFLICT", sorted(fired)
    for k in ("Pathogenic", "Likely Pathogenic", "Benign", "Likely Benign"):
        if k in fired:
            return k, sorted(fired)
    return "VUS", sorted(fired)

def eval_richards_2015(parsed_codes, allow_pvs2=True):
    pvs = sum(1 for _, ax, st in parsed_codes if ax == "P" and st == "VS")
    ps  = sum(1 for _, ax, st in parsed_codes if ax == "P" and st == "S")
    pm  = sum(1 for _, ax, st in parsed_codes if ax == "P" and st == "M")
    pp  = sum(1 for _, ax, st in parsed_codes if ax == "P" and st == "P")
    ba  = sum(1 for _, ax, st in parsed_codes if ax == "B" and st == "SA")
    bs  = sum(1 for _, ax, st in parsed_codes if ax == "B" and st == "S")
    bp  = sum(1 for _, ax, st in parsed_codes if ax == "B" and st == "P")
    is_p = (
        (allow_pvs2 and pvs >= 2) or
        (pvs >= 1 and (ps >= 1 or pm >= 2 or (pm >= 1 and pp >= 1) or pp >= 2)) or
        (ps >= 2) or
        (ps >= 1 and (pm >= 3 or (pm >= 2 and pp >= 2) or (pm >= 1 and pp >= 4)))
    )
    is_lp = (
        (pvs >= 1 and pm >= 1) or
        (ps >= 1 and pm >= 1) or
        (ps >= 1 and pp >= 2) or
        (pm >= 3) or
        (pm >= 2 and pp >= 2) or
        (pm >= 1 and pp >= 4)
    )
    is_b = (ba >= 1) or (bs >= 2)
    is_lb = (bs >= 1 and bp >= 1) or (bp >= 2)
    p_cls = "Pathogenic" if is_p else ("Likely Pathogenic" if is_lp else None)
    b_cls = "Benign" if is_b else ("Likely Benign" if is_lb else None)
    if p_cls and b_cls:
        return "VUS"
    if p_cls:
        return p_cls
    if b_cls:
        return b_cls
    return "VUS"

def eval_tavtigian_2020(parsed_codes, neg1_as_vus=False):
    pts_map = {("P", "VS"): 8, ("P", "S"): 4, ("P", "M"): 2, ("P", "P"): 1,
               ("B", "SA"): -8, ("B", "VS"): -8, ("B", "S"): -4, ("B", "M"): -2, ("B", "P"): -1}
    has_ba1 = any(b == "BA1" or (ax == "B" and st == "SA") for b, ax, st in parsed_codes)
    pts = sum(pts_map[(ax, st)] for _, ax, st in parsed_codes)
    if has_ba1 and not any(ax == "P" for _, ax, _ in parsed_codes):
        return "Benign", pts
    if pts >= 10: return "Pathogenic", pts
    if pts >= 6: return "Likely Pathogenic", pts
    if pts <= -7: return "Benign", pts
    if neg1_as_vus:
        if pts <= -2: return "Likely Benign", pts
    else:
        if pts <= -1: return "Likely Benign", pts
    return "VUS", pts

print("=== PART 1: CSPEC 260 RULESETS AUDIT (AUTHORITATIVE PARTITION SEMANTICS) ===")
with open(CSPEC_PATH) as f:
    cspec_docs = json.load(f)

n_docs = len(cspec_docs)
n_rulesets = 0
n_main_only = n_point_only = n_both = n_empty = 0
n_explicit_rs = 0
n_partition_fallback_rs = 0
op_counts = Counter()
templates = defaultdict(list)

level1_path, level2_path = [], []
level1_ben, level2_ben = [], []
# Separate strict-explicit-codes vs default-partition-pool witnesses!
l2_path_explicit_only = []
l2_path_partition_default = []

point_boundary_neg1 = Counter()
point_boundary_examples = defaultdict(list)
point_monotonic_count = 0
point_anomalies = []

rs_by_gn_gene = {}

def get_cond_pool(cond, explicit_only=False):
    app = cond.get("applicableCriteriaCodes") or []
    if len(app) > 0:
        return sorted(set(app))
    if explicit_only:
        return []
    pp = norm_partition_path(cond.get("partitionPath", ""))
    return list(DEFAULT_PARTITION_CODES.get(pp, []))

def find_witness(main_rules, codes_pool, axis="P", require_admissible=False):
    rank = {"VUS": 0, "Likely Pathogenic": 1, "Pathogenic": 2} if axis == "P" else {"VUS": 0, "Likely Benign": 1, "Benign": 2}
    target_infs = ("Pathogenic", "Likely Pathogenic") if axis == "P" else ("Benign", "Likely Benign")
    best = None
    for r in main_rules:
        inf = r.get("inference", "")
        if inf not in target_infs:
            continue
        conds = r.get("conditions", [])
        if not conds:
            continue
        cond_opts = []
        possible = True
        for c in conds:
            cstr = str(c.get("condition", "")).strip()
            m = re.match(r"^(?:==|>=)\s*(\d+)$", cstr)
            need = int(m.group(1)) if m else 1
            pool = get_cond_pool(c, explicit_only=False)
            if len(pool) < need:
                possible = False
                break
            cond_opts.append((need, pool))
        if not possible:
            continue

        rng = random.Random(20261217)
        for attempt in range(40):
            base_set = set()
            ok = True
            for need, pool in cond_opts:
                p_list = list(pool)
                if attempt > 0:
                    rng.shuffle(p_list)
                chosen = []
                for x in p_list:
                    cand = base_set | set(chosen) | {x}
                    if require_admissible:
                        if not is_clinically_admissible(cand):
                            continue
                    else:
                        if len({base_of(z) for z in cand}) != len(cand):
                            continue
                    chosen.append(x)
                    if len(chosen) == need:
                        break
                if len(chosen) < need:
                    ok = False
                    break
                base_set.update(chosen)
            if not ok:
                continue
            cls0, _ = classify_rs(main_rules, base_set, repair_ge=False)
            if cls0 not in rank or rank[cls0] == 0:
                continue
            for extra in sorted(codes_pool):
                if extra in base_set:
                    continue
                s1 = base_set | {extra}
                if require_admissible:
                    if not is_clinically_admissible(s1):
                        continue
                else:
                    if len({base_of(z) for z in s1}) != len(s1):
                        continue
                cls1, _ = classify_rs(main_rules, s1, repair_ge=False)
                if cls1 in rank and rank[cls1] < rank[cls0]:
                    cls0_rep, _ = classify_rs(main_rules, base_set, repair_ge=True)
                    cls1_rep, _ = classify_rs(main_rules, s1, repair_ge=True)
                    cand_w = {
                        "base_set": sorted(base_set),
                        "extra": extra,
                        "cls_before": cls0,
                        "cls_after": cls1,
                        "repaired_before": cls0_rep,
                        "repaired_after": cls1_rep,
                        "drop_severity": rank[cls0] - rank[cls1],
                        "size": len(base_set),
                    }
                    if best is None or (cand_w["drop_severity"], -cand_w["size"]) > (best["drop_severity"], -best["size"]):
                        best = cand_w
                    break
            if best and best["drop_severity"] == 2:
                break
        if best and best["drop_severity"] == 2:
            break
    return best

for gn, title, ver, approved, rsets in cspec_docs:
    for rs in rsets:
        n_rulesets += 1
        ec = rs.get("entContent", {})
        rs_id = ec.get("_uniqueProp") or rs.get("entId") or gn
        rules = ec.get("rules", {}) or {}
        mr = rules.get("mainRules") or []
        pr = rules.get("pointRules") or []
        if mr and pr: n_both += 1
        elif mr: n_main_only += 1
        elif pr: n_point_only += 1
        else: n_empty += 1

        if pr:
            items = pr.get("items", []) if isinstance(pr, dict) else (pr if isinstance(pr, list) else [])
            def eval_pr_score(sc):
                fired = []
                for entry in items:
                    if not isinstance(entry, dict):
                        continue
                    conds = entry.get("conditions") or []
                    if not conds:
                        continue
                    ok = True
                    for cc in conds:
                        cstr = str(cc.get("condition", "")).strip()
                        if eval_cond(sc, cstr) is not True:
                            ok = False
                            break
                    if ok:
                        fired.append(entry.get("inference", ""))
                return sorted(set(fired))
            # Check monotonicity on -12..+16
            pr_order = {"Benign": -2, "Likely Benign": -1, "Uncertain Significance": 0, "Likely Pathogenic": 1, "Pathogenic": 2}
            seq = []
            for sc in range(-12, 17):
                res_sc = eval_pr_score(sc)
                if len(res_sc) == 1 and res_sc[0] in pr_order:
                    seq.append(pr_order[res_sc[0]])
                else:
                    seq.append(None)
            is_pr_mono = all(a is not None and b is not None and a <= b for a, b in zip(seq, seq[1:]))
            if is_pr_mono:
                point_monotonic_count += 1
            else:
                overlaps = {sc: eval_pr_score(sc) for sc in range(-12, 17) if len(eval_pr_score(sc)) > 1}
                gaps = [sc for sc in range(-12, 17) if len(eval_pr_score(sc)) == 0]
                point_anomalies.append({"gn": gn, "title": title, "ver": ver, "rs_id": rs_id, "overlaps": overlaps, "gaps": gaps})
            neg1_res = eval_pr_score(-1)
            lbl = ",".join(neg1_res) if neg1_res else "UNCLASSIFIED"
            point_boundary_neg1[lbl] += 1
            if len(point_boundary_examples[lbl]) < 15:
                point_boundary_examples[lbl].append({"gn": gn, "title": title, "ver": ver, "rs_id": rs_id, "neg1": neg1_res})

        if not mr:
            continue

        has_empty_app = any(not (c.get("applicableCriteriaCodes") or []) for r in mr for c in r.get("conditions", []))
        if has_empty_app:
            n_partition_fallback_rs += 1
        else:
            n_explicit_rs += 1

        sig_items = []
        p_codes_explicit, b_codes_explicit = set(), set()
        p_codes_all, b_codes_all = set(), set()
        for r in mr:
            cond_sigs = []
            for c in r.get("conditions", []):
                cstr = str(c.get("condition", "")).strip()
                op_counts[cstr] += 1
                pp = norm_partition_path(c.get("partitionPath", ""))
                cond_sigs.append((pp, cstr))
                app = c.get("applicableCriteriaCodes") or []
                if app:
                    for code in app:
                        if pp.startswith("Pathogenic") or code.startswith("P"):
                            p_codes_explicit.add(code); p_codes_all.add(code)
                        elif pp.startswith("Benign") or code.startswith("B"):
                            b_codes_explicit.add(code); b_codes_all.add(code)
                else:
                    for code in DEFAULT_PARTITION_CODES.get(pp, []):
                        if pp.startswith("Pathogenic"): p_codes_all.add(code)
                        elif pp.startswith("Benign"): b_codes_all.add(code)
            sig_items.append((r.get("inference", ""), tuple(sorted(cond_sigs))))
        sig = tuple(sorted(sig_items))

        for ginfo in ec.get("genes", []):
            gname = ginfo.get("gene", "")
            if gname:
                rs_by_gn_gene[(gn, gname)] = {
                    "gn": gn, "title": title, "ver": ver, "approved": approved,
                    "rs_id": rs_id, "main_rules": mr,
                    "has_empty_app": has_empty_app,
                    "p_codes_explicit": sorted(p_codes_explicit),
                    "b_codes_explicit": sorted(b_codes_explicit),
                }

        # Check witness using ONLY explicit codes first (for fully explicit VCEPs), else authoritative partition pool
        pool_p = p_codes_explicit if not has_empty_app else p_codes_all
        pool_b = b_codes_explicit if not has_empty_app else b_codes_all
        w1_p = find_witness(mr, pool_p, axis="P", require_admissible=False)
        w2_p = find_witness(mr, pool_p, axis="P", require_admissible=True)
        w1_b = find_witness(mr, pool_b, axis="B", require_admissible=False)
        w2_b = find_witness(mr, pool_b, axis="B", require_admissible=True)

        rec = {
            "gn": gn, "title": title, "ver": ver, "approved": approved, "rs_id": rs_id,
            "genes": [g.get("gene", "") for g in ec.get("genes", [])],
            "has_empty_app": has_empty_app,
            "l1_path": w1_p, "l2_path": w2_p, "l1_ben": w1_b, "l2_ben": w2_b,
        }
        templates[sig].append(rec)
        if w1_p: level1_path.append(rec)
        if w2_p:
            level2_path.append(rec)
            if not has_empty_app:
                l2_path_explicit_only.append(rec)
            else:
                l2_path_partition_default.append(rec)
        if w1_b: level1_ben.append(rec)
        if w2_b: level2_ben.append(rec)

n_main_total = n_main_only + n_both
n_point_total = n_point_only + n_both
n_templates = len(templates)
n_templates_l2_p = sum(1 for recs in templates.values() if any(r["l2_path"] for r in recs))
n_templates_l2_b = sum(1 for recs in templates.values() if any(r["l2_ben"] for r in recs))

print(f"  Docs: {n_docs} | RuleSets: {n_rulesets} (mainOnly={n_main_only}, pointOnly={n_point_only}, both={n_both}, empty={n_empty})")
print(f"  mainRules breakdown: {n_explicit_rs} fully-explicit-codes RuleSets + {n_partition_fallback_rs} partition-level RuleSets (incl. GN001)")
print(f"  Operators in mainRules: {dict(op_counts)}")
print(f"  Distinct mainRules templates: {n_templates} across {n_main_total} RuleSets")
print(f"  Level 1 (Syntactic distinct-base) Pathogenic non-monotone: {len(level1_path)}/{n_main_total} ({100*len(level1_path)/n_main_total:.1f}%)")
print(f"  Level 2 (Clinically admissible A_v(S)) Pathogenic non-monotone: {len(level2_path)}/{n_main_total} ({100*len(level2_path)/n_main_total:.1f}%), {n_templates_l2_p}/{n_templates} templates")
print(f"    -> Fully explicit VCEP codes only: {len(l2_path_explicit_only)}/{n_explicit_rs} | Partition-level RuleSets (using SVI strength pool): {len(l2_path_partition_default)}/{n_partition_fallback_rs}")
print(f"    -> P->VUS: {sum(1 for r in level2_path if r['l2_path']['cls_before']=='Pathogenic' and r['l2_path']['cls_after']=='VUS')}, LP->VUS: {sum(1 for r in level2_path if r['l2_path']['cls_before']=='Likely Pathogenic' and r['l2_path']['cls_after']=='VUS')}, P->LP: {sum(1 for r in level2_path if r['l2_path']['cls_before']=='Pathogenic' and r['l2_path']['cls_after']=='Likely Pathogenic')}")
print(f"  Level 2 Benign non-monotone: {len(level2_ben)}/{n_main_total} ({n_templates_l2_b}/{n_templates} templates)")
print(f"  pointRules ({n_point_total} RuleSets): 100% monotone count = {point_monotonic_count}/{n_point_total} | score=-1 mapping: {dict(point_boundary_neg1)}")
for k, v in point_boundary_examples.items():
    print(f"    score=-1 -> {k}: {[x['gn'] + ' ' + x['title'][:30] for x in v[:5]]}")

repaired_still_nonmono = sum(1 for r in level2_path if r["l2_path"]["repaired_after"] == "VUS")
print(f"  After >= monotonic repair, Level 2 witnesses still dropping to VUS: {repaired_still_nonmono}/{len(level2_path)}")

# ---------------------------------------------------------------------------
# PART 2: LIVE 3-STAR CLINGEN EREPO AUDIT (AUTHORITATIVE PARTITION SEMANTICS)
# ---------------------------------------------------------------------------
print("\n=== PART 2: LIVE 3-STAR CLINGEN EREPO AUDIT ===")
erepo_rows = []
with open(EREPO_PATH, encoding="utf-8", errors="replace") as f:
    for row in csv.DictReader(f, delimiter="\t"):
        if str(row.get("Retracted", "")).strip().lower() in ("true", "yes", "1"):
            continue
        erepo_rows.append(row)

n_unparsed_erepo = 0
rich_vs_tav_disc = 0
rich_vs_tav_disc_neg1_vus = 0
erepo_live_nonmono = []
pejaver_pp3_pm1_combos = Counter()
ben_mod_vs_count = 0

rs_by_gene = defaultdict(list)
for (gn, gname), info in rs_by_gn_gene.items():
    rs_by_gene[gname].append(info)

defective_l2_gns = {r["gn"] for r in level2_path}
curations_in_main_cspec = 0
curations_in_75_defective = 0
curations_path_only_in_75 = 0

for row in erepo_rows:
    met_raw = row.get("Applied Evidence Codes (Met)", "").strip()
    toks = [t.strip() for t in re.split(r"[,;]+", met_raw) if t.strip()]
    parsed = []
    for t in toks:
        p = parse_code_strength(t)
        if p is None:
            n_unparsed_erepo += 1
        else:
            parsed.append(p)
            if p[1] == "B" and p[2] in ("M", "VS"):
                ben_mod_vs_count += 1
    r_cls = eval_richards_2015(parsed, allow_pvs2=True)
    t_cls, _ = eval_tavtigian_2020(parsed, neg1_as_vus=False)
    t_cls2, _ = eval_tavtigian_2020(parsed, neg1_as_vus=True)
    if r_cls != t_cls: rich_vs_tav_disc += 1
    if r_cls != t_cls2: rich_vs_tav_disc_neg1_vus += 1

    by_base = {b: st for b, ax, st in parsed}
    if "PP3" in by_base and "PM1" in by_base:
        pejaver_pp3_pm1_combos[(by_base["PP3"], by_base["PM1"])] += 1

    gene = row.get("HGNC Gene Symbol", "").strip()
    ep = row.get("Expert Panel", "").strip()
    cvid = row.get("ClinVar Variation Id", "").strip()
    assert_lbl = row.get("Assertion", "").strip()
    code_set = set(toks)
    infos_g = rs_by_gene.get(gene, [])
    if infos_g:
        curations_in_main_cspec += 1
        if any(inf["gn"] in defective_l2_gns for inf in infos_g):
            curations_in_75_defective += 1
            p_only_chk = {c for c in code_set if c.startswith("P")}
            b_only_chk = {c for c in code_set if c.startswith("B")}
            if p_only_chk and not b_only_chk:
                curations_path_only_in_75 += 1
    for info in infos_g:
        p_set = {c for c in code_set if c.startswith("P")}
        b_set = {c for c in code_set if c.startswith("B")}
        if not p_set or b_set:
            continue
        if not info["has_empty_app"] and not p_set.issubset(set(info["p_codes_explicit"])):
            continue
        cls_full, _ = classify_rs(info["main_rules"], p_set, repair_ge=False)
        rank_p = {"VUS": 0, "Likely Pathogenic": 1, "Pathogenic": 2}
        if cls_full not in rank_p:
            continue
        for drop_c in sorted(p_set):
            sub_set = p_set - {drop_c}
            cls_sub, _ = classify_rs(info["main_rules"], sub_set, repair_ge=False)
            if cls_sub in rank_p and rank_p[cls_sub] > rank_p[cls_full]:
                cls_rep, _ = classify_rs(info["main_rules"], p_set, repair_ge=True)
                cs_app = info["approved"][:10]
                cur_app = row.get("Approval Date", "")[:10]
                cur_pub = row.get("Published Date", "")[:10]
                if cur_app and cs_app and cur_app > cs_app:
                    chron = "post_approval"
                elif cur_app and cs_app and cur_app == cs_app:
                    chron = "same_day_approval"
                elif cur_pub and cs_app and cur_pub >= cs_app:
                    chron = "approved_prior_published_post"
                else:
                    chron = "historical_pre_update"
                erepo_live_nonmono.append({
                    "cvid": cvid, "gene": gene, "ep": ep, "assertion": assert_lbl,
                    "approved_date": row.get("Approval Date", ""),
                    "published_date": row.get("Published Date", ""),
                    "cspec_gn": info["gn"], "cspec_ver": info["ver"], "cspec_approved": info["approved"],
                    "chronology": chron,
                    "has_empty_app": info["has_empty_app"],
                    "met_codes": sorted(p_set), "dropped_code": drop_c,
                    "literal_cspec_full": cls_full, "literal_cspec_minus_one": cls_sub,
                    "repaired_ge_full": cls_rep,
                    "repaired_matches_assertion": (cls_rep == assert_lbl),
                    "admissible": is_clinically_admissible(p_set),
                })
                break

chron_counts = Counter(h["chronology"] for h in erepo_live_nonmono)
defective_rs_with_live_hit = sorted({h["cspec_gn"] for h in erepo_live_nonmono})
repaired_matches_assert = sum(1 for h in erepo_live_nonmono if h["repaired_matches_assertion"])

print(f"  Active eRepo curations: {len(erepo_rows)} | Unparsed: {n_unparsed_erepo}")
print(f"  Governed by mainRules CSpecs: {curations_in_main_cspec} | By 75 defective RuleSets: {curations_in_75_defective} (pathogenic-only: {curations_path_only_in_75})")
print(f"  Live 3-star curations triggering non-monotonicity: {len(erepo_live_nonmono)} across {len(defective_rs_with_live_hit)}/75 defective RuleSets")
print(f"  Chronology breakdown: {dict(chron_counts)} | repairGe restores curator assertion on {repaired_matches_assert}/{len(erepo_live_nonmono)}")

# ---------------------------------------------------------------------------
# PART 3: HOLDOUT PROXY-LABELLED DEPENDENCE (KAPPA_1 / KAPPA_0) + GENE-STRATIFIED SENSITIVITY + PEJAVER CAP
# ---------------------------------------------------------------------------
print("\n=== PART 3: HOLDOUT PROXY-LABELLED DEPENDENCE (KAPPA_1 / KAPPA_0) & STRATIFIED SENSITIVITY ===")
HOLDOUT = {"PP3", "BP4", "PM2", "PM1", "PP2"}
MISSENSE_RE = re.compile(r"p\.\(?([A-Z][a-z]{2})(\d+)([A-Z][a-z]{2})\)?")
def is_missense_row(row):
    txt = row.get("#Variation", "") + " " + row.get("Variation", "") + " " + row.get("HGVS Expressions", "")
    for m in MISSENSE_RE.finditer(txt):
        a1, _, a2 = m.group(1), m.group(2), m.group(3)
        if a2 not in ("Ter", "Ext") and a1 != a2:
            end = m.end()
            if end < len(txt) and txt[end:end+2].lower() == "fs":
                continue
            return True
    return False

erepo_parsed_records = []
for row in erepo_rows:
    met_raw = row.get("Applied Evidence Codes (Met)", "").strip()
    toks = [t.strip() for t in re.split(r"[,;]+", met_raw) if t.strip()]
    parsed = [p for t in toks if (p := parse_code_strength(t)) is not None]
    bases = {b for b, _, _ in parsed}
    t_func = 1 if ("PS3" in bases and "BS3" not in bases) else (0 if ("BS3" in bases and "PS3" not in bases) else None)
    rem = [p for p in parsed if p[0] not in HOLDOUT]
    rem_cls = eval_richards_2015(rem, allow_pvs2=True)
    t_hold = 1 if rem_cls in ("Pathogenic", "Likely Pathogenic") else (0 if rem_cls in ("Benign", "Likely Benign") else None)
    erepo_parsed_records.append({
        "gene": row.get("HGNC Gene Symbol", "").strip(),
        "missense": is_missense_row(row),
        "bases": bases,
        "t_func": t_func,
        "t_hold": t_hold,
    })

def compute_kappa_stats(records, truth_key, codeA, codeB, n_boot=5000, seed=20261217):
    sub = [r for r in records if r[truth_key] is not None]
    d1 = [r for r in sub if r[truth_key] == 1]
    d0 = [r for r in sub if r[truth_key] == 0]
    a1 = np.array([1 if codeA in r["bases"] else 0 for r in d1], dtype=np.int8)
    b1 = np.array([1 if codeB in r["bases"] else 0 for r in d1], dtype=np.int8)
    a0 = np.array([1 if codeA in r["bases"] else 0 for r in d0], dtype=np.int8)
    b0 = np.array([1 if codeB in r["bases"] else 0 for r in d0], dtype=np.int8)
    tav_base = 350.0 ** (1.0 / 8.0)

    def est(xa1, xb1, xa0, xb0):
        pa1, pb1, pab1 = xa1.mean(), xb1.mean(), (xa1 & xb1).mean()
        pa0, pb0, pab0 = xa0.mean(), xb0.mean(), (xa0 & xb0).mean()
        if pa1 * pb1 == 0 or pa0 * pb0 == 0 or pab0 == 0 or pab1 == 0:
            return np.nan, np.nan, np.nan, np.nan
        k1 = pab1 / (pa1 * pb1)
        k0 = pab0 / (pa0 * pb0)
        ratio = k1 / k0
        dpts = math.log(k0 / k1) / math.log(tav_base)
        return k1, k0, ratio, dpts

    k1, k0, ratio, dpts = est(a1, b1, a0, b0)
    rng = np.random.default_rng(seed)
    n1, n0 = len(d1), len(d0)
    ratios_b, dpts_b = [], []
    for _ in range(n_boot):
        i1 = rng.integers(0, n1, n1)
        i0 = rng.integers(0, n0, n0)
        _, _, rb, dp = est(a1[i1], b1[i1], a0[i0], b0[i0])
        if np.isfinite(rb):
            ratios_b.append(rb)
            dpts_b.append(dp)
    ci_r = [float(np.percentile(ratios_b, 2.5)), float(np.percentile(ratios_b, 97.5))] if ratios_b else [None, None]
    ci_p = [float(np.percentile(dpts_b, 2.5)), float(np.percentile(dpts_b, 97.5))] if dpts_b else [None, None]
    return {
        "truth": truth_key, "pair": f"{codeA}x{codeB}",
        "n1": n1, "n0": n0,
        "count_A_d1": int(a1.sum()), "count_B_d1": int(b1.sum()), "count_AB_d1": int((a1 & b1).sum()),
        "count_A_d0": int(a0.sum()), "count_B_d0": int(b0.sum()), "count_AB_d0": int((a0 & b0).sum()),
        "pA_d1": float(a1.mean()), "pB_d1": float(b1.mean()), "pAB_d1": float((a1 & b1).mean()),
        "pA_d0": float(a0.mean()), "pB_d0": float(b0.mean()), "pAB_d0": float((a0 & b0).mean()),
        "kappa_1": float(k1), "kappa_0": float(k0),
        "ratio_k1_over_k0": float(ratio), "ratio_ci95": ci_r,
        "delta_tavtigian_pts": float(dpts), "delta_pts_ci95": ci_p,
        "boot_valid": len(ratios_b),
    }

kappa_results = []
for tk in ("t_func", "t_hold"):
    for ca, cb in [("PP3", "PM1"), ("PP3", "PM2"), ("PP3", "PP2"), ("PM1", "PM2")]:
        res = compute_kappa_stats(erepo_parsed_records, tk, ca, cb, n_boot=5000, seed=20261217)
        kappa_results.append(res)
        print(f"  [{tk:6s}] {ca}x{cb} (n1={res['n1']}, n0={res['n0']}): k1={res['kappa_1']:.3f}, k0={res['kappa_0']:.3f}, k1/k0={res['ratio_k1_over_k0']:.3f} [{res['ratio_ci95'][0]:.3f}, {res['ratio_ci95'][1]:.3f}], overstatement={res['delta_tavtigian_pts']:+.2f} pts [{res['delta_pts_ci95'][0]:+.2f}, {res['delta_pts_ci95'][1]:+.2f}]")

# Progressive Composition-Confounding Sensitivity Analysis (Missense-Only + Within-Gene Stratified)
miss_recs = [r for r in erepo_parsed_records if r["missense"]]
pm1_genes = {r["gene"] for r in erepo_parsed_records if "PM1" in r["bases"]}
d1_miss_genes = {r["gene"] for r in miss_recs if r["t_func"] == 1}
d0_miss_genes = {r["gene"] for r in miss_recs if r["t_func"] == 0}
matched_genes = sorted(d1_miss_genes & d0_miss_genes & pm1_genes)

sens_missense = compute_kappa_stats(miss_recs, "t_func", "PP3", "PM1", n_boot=5000, seed=20261217)
sens_pm1_genes = compute_kappa_stats([r for r in miss_recs if r["gene"] in pm1_genes], "t_func", "PP3", "PM1", n_boot=5000, seed=20261217)
sens_matched = compute_kappa_stats([r for r in miss_recs if r["gene"] in matched_genes], "t_func", "PP3", "PM1", n_boot=5000, seed=20261217)

# Within-gene Mantel-Haenszel style expected-count stratification on matched missense genes
tav_base = 350.0 ** (1.0 / 8.0)
gene_strata = []
obs1 = exp1 = obs0 = exp0 = 0.0
for g in matched_genes:
    g1 = [r for r in miss_recs if r["gene"] == g and r["t_func"] == 1]
    g0 = [r for r in miss_recs if r["gene"] == g and r["t_func"] == 0]
    a1 = np.array([1 if "PP3" in r["bases"] else 0 for r in g1], dtype=np.int8)
    b1 = np.array([1 if "PM1" in r["bases"] else 0 for r in g1], dtype=np.int8)
    a0 = np.array([1 if "PP3" in r["bases"] else 0 for r in g0], dtype=np.int8)
    b0 = np.array([1 if "PM1" in r["bases"] else 0 for r in g0], dtype=np.int8)
    obs1 += float((a1 & b1).sum()); exp1 += float(a1.sum() * b1.sum()) / len(g1)
    obs0 += float((a0 & b0).sum()); exp0 += float(a0.sum() * b0.sum()) / len(g0)
    gene_strata.append((g, a1, b1, a0, b0))

k1_mh = obs1 / exp1
k0_mh = obs0 / exp0
ratio_mh = k1_mh / k0_mh
dpts_mh = math.log(k0_mh / k1_mh) / math.log(tav_base)
rng_mh = np.random.default_rng(20261217)
rs_mh, dp_mh = [], []
for _ in range(5000):
    o1 = e1 = o0 = e0 = 0.0
    for _, a1, b1, a0, b0 in gene_strata:
        i1 = rng_mh.integers(0, len(a1), len(a1))
        i0 = rng_mh.integers(0, len(a0), len(a0))
        x1, y1 = a1[i1], b1[i1]
        x0, y0 = a0[i0], b0[i0]
        o1 += float((x1 & y1).sum()); e1 += float(x1.sum() * y1.sum()) / len(a1)
        o0 += float((x0 & y0).sum()); e0 += float(x0.sum() * y0.sum()) / len(a0)
    if o1 > 0 and e1 > 0 and o0 > 0 and e0 > 0:
        rr = (o1 / e1) / (o0 / e0)
        rs_mh.append(rr)
        dp_mh.append(math.log(1.0 / rr) / math.log(tav_base))

sens_within_gene = {
    "n_matched_genes": len(matched_genes),
    "matched_genes": matched_genes,
    "n1": sum(len(x[1]) for x in gene_strata),
    "n0": sum(len(x[3]) for x in gene_strata),
    "obs_AB_d1": int(obs1), "exp_AB_d1": round(exp1, 4),
    "obs_AB_d0": int(obs0), "exp_AB_d0": round(exp0, 4),
    "kappa_1_strat": round(k1_mh, 4), "kappa_0_strat": round(k0_mh, 4),
    "ratio_k1_over_k0": round(ratio_mh, 4),
    "ratio_ci95": [round(float(np.percentile(rs_mh, 2.5)), 4), round(float(np.percentile(rs_mh, 97.5)), 4)],
    "delta_tavtigian_pts": round(dpts_mh, 4),
    "delta_pts_ci95": [round(float(np.percentile(dp_mh, 2.5)), 4), round(float(np.percentile(dp_mh, 97.5)), 4)],
    "boot_valid": len(rs_mh),
}
print(f"  [STRATIFIED] Missense within-gene ({len(matched_genes)} matched genes, n1={sens_within_gene['n1']}, n0={sens_within_gene['n0']}): k1={k1_mh:.3f}, k0={k0_mh:.3f}, k1/k0={ratio_mh:.3f} {sens_within_gene['ratio_ci95']}, dpts={dpts_mh:+.2f} {sens_within_gene['delta_pts_ci95']}")

pts_of = {"P": 1, "M": 2, "S": 4, "VS": 8}
pej_total = sum(pejaver_pp3_pm1_combos.values())
pej_exceeds_4 = sum(cnt for (s1, s2), cnt in pejaver_pp3_pm1_combos.items() if pts_of.get(s1, 0) + pts_of.get(s2, 0) > 4)
pej_eq_4 = sum(cnt for (s1, s2), cnt in pejaver_pp3_pm1_combos.items() if pts_of.get(s1, 0) + pts_of.get(s2, 0) == 4)
pej_lt_4 = sum(cnt for (s1, s2), cnt in pejaver_pp3_pm1_combos.items() if pts_of.get(s1, 0) + pts_of.get(s2, 0) < 4)
pej_uncapped_le4 = pej_total - pej_exceeds_4
print(f"  Pejaver 2022 cap (PP3+PM1 <= 4 pts): total={pej_total}, >4 pts={pej_exceeds_4} ({100*pej_exceeds_4/pej_total:.1f}%), ==4 pts={pej_eq_4}, <4 pts={pej_lt_4}, <=4 pts={pej_uncapped_le4} ({100*pej_uncapped_le4/pej_total:.1f}%)")

# ---------------------------------------------------------------------------
# PART 4: CLINVAR 6.9M SCV AUDIT + STRATIFICATION + OPHTHALMOLOGY IRD + 200-SAMPLE PRECISION
# ---------------------------------------------------------------------------
print("\n=== PART 4: CLINVAR 6.9M SCV AUDIT + OPHTHALMOLOGY IRDs + 200-SAMPLE PRECISION ===")
STRICT_CODE_LIST_RE = re.compile(
    r"^\s*(?:(?:PVS1|PS[1-4]|PM[1-6]|PP[1-5]|BA1|BS[1-4]|BP[1-7])(?:_(?:Very[ _]?Strong|Strong|Moderate|Supporting|Stand[ _]?Alone))?)"
    r"(?:\s*[,;]\s*(?:PVS1|PS[1-4]|PM[1-6]|PP[1-5]|BA1|BS[1-4]|BP[1-7])(?:_(?:Very[ _]?Strong|Strong|Moderate|Supporting|Stand[ _]?Alone))?)*\s*$",
    re.IGNORECASE,
)

OPHTH_IRD_GENES = {
    "ABCA4", "USH2A", "CEP290", "PAX6", "OPA1", "RHO", "RPGR", "MYOC",
    "EYS", "RP1", "CRB1", "BEST1", "PRPH2", "CYP1B1", "FOXC1", "PITX2",
    "RS1", "RPE65", "CHM", "RP2", "PDE6B", "CNGB1", "PROM1", "GUCY2D",
    "AIPL1", "NR2E3", "RDH12", "OPTN", "TBK1", "WFS1", "CACNA1F", "NYX",
    "GPR143", "TYR", "OCA2", "FRMD7", "VSX1", "TGFBI", "TCF4"
}

def norm_clinvar_sig(s):
    sl = s.strip().lower()
    if sl == "pathogenic": return "Pathogenic"
    if sl == "likely pathogenic": return "Likely Pathogenic"
    if sl == "benign": return "Benign"
    if sl == "likely benign": return "Likely Benign"
    if sl == "uncertain significance": return "VUS"
    return None

total_scvs = 0
pure_code_scvs = 0
cv_disc_rich_tav = 0
cv_unreproducible = 0
unrep_by_submitter = Counter()
total_by_submitter = Counter()
unrep_by_direction = Counter()
unrep_by_year = Counter()
unrep_ird_genes = Counter()
pure_ird_genes = Counter()
unrep_ird_examples = []

rng_samp = random.Random(20261217)
sample_unrep = []
sample_conc = []
n_conc_seen = 0

with gzip.open(CLINVAR_PATH, "rt", encoding="utf-8", errors="replace") as f:
    header = None
    for line in f:
        if line.startswith("#VariationID\t"):
            header = line.lstrip("#").rstrip("\n").split("\t")
            break
    idx_var = header.index("VariationID")
    idx_sig = header.index("ClinicalSignificance")
    idx_eval = header.index("DateLastEvaluated")
    idx_desc = header.index("Description")
    idx_crit = header.index("ReviewStatus")
    idx_sub = header.index("Submitter")
    idx_scv = header.index("SCV")
    idx_gene = header.index("SubmittedGeneSymbol")

    for line in f:
        if not line or line[0] == "#":
            continue
        total_scvs += 1
        parts = line.rstrip("\n").split("\t")
        if len(parts) <= max(idx_desc, idx_sub, idx_scv, idx_sig, idx_gene):
            continue
        desc = parts[idx_desc].strip()
        if not desc or len(desc) > 250:
            continue
        if not STRICT_CODE_LIST_RE.match(desc):
            continue
        rep_cls = norm_clinvar_sig(parts[idx_sig])
        if rep_cls is None:
            continue
        pure_code_scvs += 1
        sub = parts[idx_sub].strip()
        gene = parts[idx_gene].strip()
        total_by_submitter[sub] += 1
        if gene in OPHTH_IRD_GENES:
            pure_ird_genes[gene] += 1

        toks = [t.strip() for t in re.split(r"[,;]+", desc) if t.strip()]
        parsed_std = [p for t in toks if (p := parse_code_strength(t)) is not None]
        parsed_pm2s = [(b, ax, "P" if (b == "PM2" and st == "M" and "_" not in t) else st)
                       for t, (b, ax, st) in zip(toks, parsed_std)]

        r_std = eval_richards_2015(parsed_std, allow_pvs2=True)
        t_std, t_pts_std = eval_tavtigian_2020(parsed_std, neg1_as_vus=False)
        t_std_v2, _ = eval_tavtigian_2020(parsed_std, neg1_as_vus=True)
        r_pm2s = eval_richards_2015(parsed_pm2s, allow_pvs2=True)
        t_pm2s, _ = eval_tavtigian_2020(parsed_pm2s, neg1_as_vus=False)
        t_pm2s_v2, _ = eval_tavtigian_2020(parsed_pm2s, neg1_as_vus=True)

        if r_std != t_std:
            cv_disc_rich_tav += 1

        allowed = {
            r_std, t_std, t_std_v2, r_pm2s, t_pm2s, t_pm2s_v2,
            eval_richards_2015(parsed_std, allow_pvs2=False),
            eval_richards_2015(parsed_pm2s, allow_pvs2=False),
        }
        rec_s = {
            "var_id": parts[idx_var], "scv": parts[idx_scv], "gene": gene,
            "submitter": sub, "date_eval": parts[idx_eval], "reported": rep_cls,
            "desc": desc, "richards_std": r_std, "tav_std": t_std, "tav_pts": t_pts_std,
            "review_status": parts[idx_crit],
        }
        if rep_cls not in allowed:
            cv_unreproducible += 1
            unrep_by_submitter[sub] += 1
            unrep_by_direction[f"{rep_cls} | R={r_std}, T={t_std}"] += 1
            yr = parts[idx_eval][:4] if len(parts[idx_eval]) >= 4 and parts[idx_eval][:4].isdigit() else "Unknown"
            unrep_by_year[yr] += 1
            if gene in OPHTH_IRD_GENES:
                unrep_ird_genes[gene] += 1
                if len(unrep_ird_examples) < 25:
                    unrep_ird_examples.append(rec_s)
            if len(sample_unrep) < 100:
                sample_unrep.append(rec_s)
            else:
                j = rng_samp.randrange(cv_unreproducible)
                if j < 100:
                    sample_unrep[j] = rec_s
        else:
            n_conc_seen += 1
            if len(sample_conc) < 100:
                sample_conc.append(rec_s)
            else:
                j = rng_samp.randrange(n_conc_seen)
                if j < 100:
                    sample_conc[j] = rec_s

parser_clean_unrep = 0
dup_base_in_sample = 0
for s in sample_unrep:
    toks = [t.strip() for t in re.split(r"[,;]+", s["desc"]) if t.strip()]
    bases = [t.split("_")[0].upper() for t in toks]
    if len(bases) != len(set(bases)):
        dup_base_in_sample += 1
    else:
        parser_clean_unrep += 1

parser_clean_conc = 0
dup_base_in_conc = 0
for s in sample_conc:
    toks = [t.strip() for t in re.split(r"[,;]+", s["desc"]) if t.strip()]
    bases = [t.split("_")[0].upper() for t in toks]
    if len(bases) != len(set(bases)):
        dup_base_in_conc += 1
    else:
        parser_clean_conc += 1

lo_cp = float(stats.beta.ppf(0.025, parser_clean_unrep, 100 - parser_clean_unrep + 1)) if parser_clean_unrep > 0 else 0.0
hi_cp = float(stats.beta.ppf(0.975, parser_clean_unrep + 1, 100 - parser_clean_unrep)) if parser_clean_unrep < 100 else 1.0
lo_cp_c = float(stats.beta.ppf(0.025, parser_clean_conc, 100 - parser_clean_conc + 1)) if parser_clean_conc > 0 else 0.0
hi_cp_c = float(stats.beta.ppf(0.975, parser_clean_conc + 1, 100 - parser_clean_conc)) if parser_clean_conc < 100 else 1.0

print(f"  Total ClinVar SCVs: {total_scvs:,}")
print(f"  Pure structured code-list SCVs: {pure_code_scvs:,} ({100*pure_code_scvs/total_scvs:.3f}%)")
print(f"  Richards vs Tavtigian discordance: {cv_disc_rich_tav:,}/{pure_code_scvs:,} ({100*cv_disc_rich_tav/pure_code_scvs:.2f}%)")
print(f"  Unreproducible from reported codes: {cv_unreproducible:,}/{pure_code_scvs:,} ({100*cv_unreproducible/pure_code_scvs:.2f}%)")
print(f"  Ophthalmic Mendelian gene pure-code SCVs: {sum(pure_ird_genes.values())} | Unreproducible: {sum(unrep_ird_genes.values())} across {len(unrep_ird_genes)} genes -> top: {unrep_ird_genes.most_common(10)}")
print(f"  200-sample parser audit: unreproducible={parser_clean_unrep}/100 [{lo_cp:.4f}, {hi_cp:.4f}]; concordant={parser_clean_conc}/100 [{lo_cp_c:.4f}, {hi_cp_c:.4f}]")

# ---------------------------------------------------------------------------
# PART 5: VCI PathogenicityCalculator.js DETERMINISTIC CODE AUDIT
# ---------------------------------------------------------------------------
with open(VCI_PATH) as f:
    vci_lines = f.readlines()

vci_findings = {
    "commit": "e8635c17557e9b7ccb3775b19034ede5c0ac6cb3",
    "sha256": sha256_file(VCI_PATH),
    "total_lines": len(vci_lines),
    "pvs_ge_2_lines": [i+1 for i, l in enumerate(vci_lines) if "pvs_count" in l and (">= 2" in l or "> 1" in l)],
    "conflict_lines": [i+1 for i, l in enumerate(vci_lines) if "conflicting" in l.lower() or "Uncertain significance" in l],
    "benign_moderate_mentions": [i+1 for i, l in enumerate(vci_lines) if "bm_count" in l.lower() or "benign_moderate" in l.lower()],
    "erepo_benign_moderate_or_vs_count": ben_mod_vs_count,
}
print("\n=== PART 5: VCI PathogenicityCalculator.js AUDIT ===")
print(" ", vci_findings)

receipts = {
    "inputs": {
        "all_svi_rulesets.json": {"bytes": os.path.getsize(CSPEC_PATH), "sha256": sha256_file(CSPEC_PATH)},
        "erepo_all.tsv": {"bytes": os.path.getsize(EREPO_PATH), "sha256": sha256_file(EREPO_PATH)},
        "submission_summary.txt.gz": {"bytes": os.path.getsize(CLINVAR_PATH), "sha256": sha256_file(CLINVAR_PATH)},
        "PathogenicityCalculator.js": {"bytes": os.path.getsize(VCI_PATH), "sha256": sha256_file(VCI_PATH)},
    },
    "cspec": {
        "n_svi_docs": n_docs,
        "n_rulesets": n_rulesets,
        "n_main_only": n_main_only,
        "n_point_only": n_point_only,
        "n_both": n_both,
        "n_empty": n_empty,
        "n_main_total": n_main_total,
        "n_main_explicit_only": n_explicit_rs,
        "n_main_partition_fallback": n_partition_fallback_rs,
        "n_point_total": n_point_total,
        "point_monotonic_count": point_monotonic_count,
        "operator_counts": dict(op_counts),
        "n_distinct_main_templates": n_templates,
        "level1_syntactic_path_rulesets": len(level1_path),
        "level2_admissible_path_rulesets": len(level2_path),
        "level2_admissible_path_explicit_only": len(l2_path_explicit_only),
        "level2_admissible_path_partition_fallback": len(l2_path_partition_default),
        "level2_admissible_path_templates": n_templates_l2_p,
        "level2_p_to_vus": sum(1 for r in level2_path if r["l2_path"]["cls_before"] == "Pathogenic" and r["l2_path"]["cls_after"] == "VUS"),
        "level2_lp_to_vus": sum(1 for r in level2_path if r["l2_path"]["cls_before"] == "Likely Pathogenic" and r["l2_path"]["cls_after"] == "VUS"),
        "level2_p_to_lp": sum(1 for r in level2_path if r["l2_path"]["cls_before"] == "Pathogenic" and r["l2_path"]["cls_after"] == "Likely Pathogenic"),
        "level2_ben_rulesets": len(level2_ben),
        "level2_ben_templates": n_templates_l2_b,
        "repaired_ge_still_vus": repaired_still_nonmono,
        "point_boundary_neg1": dict(point_boundary_neg1),
        "point_boundary_examples": dict(point_boundary_examples),
        "point_anomalies": point_anomalies,
        "level2_path_witnesses": [
            {k: r[k] for k in ("gn", "title", "ver", "approved", "rs_id", "genes", "has_empty_app", "l2_path")}
            for r in level2_path
        ],
        "level2_ben_witnesses": [
            {k: r[k] for k in ("gn", "title", "ver", "approved", "rs_id", "genes", "has_empty_app", "l2_ben")}
            for r in level2_ben
        ],
    },
    "erepo": {
        "n_active_curations": len(erepo_rows),
        "n_unparsed_tokens": n_unparsed_erepo,
        "n_curations_in_main_cspec": curations_in_main_cspec,
        "n_curations_in_75_defective": curations_in_75_defective,
        "n_curations_path_only_in_75": curations_path_only_in_75,
        "n_defective_rs_with_live_hit": len(defective_rs_with_live_hit),
        "defective_rs_with_live_hit": defective_rs_with_live_hit,
        "live_chronology_counts": dict(chron_counts),
        "repaired_ge_matches_assertion": repaired_matches_assert,
        "richards_vs_tavtigian_discordant_neg1_lb": rich_vs_tav_disc,
        "richards_vs_tavtigian_pct_neg1_lb": round(100.0 * rich_vs_tav_disc / len(erepo_rows), 3),
        "richards_vs_tavtigian_discordant_neg1_vus": rich_vs_tav_disc_neg1_vus,
        "richards_vs_tavtigian_pct_neg1_vus": round(100.0 * rich_vs_tav_disc_neg1_vus / len(erepo_rows), 3),
        "benign_mod_or_vs_count": ben_mod_vs_count,
        "live_nonmono_hits": erepo_live_nonmono,
        "pejaver_pp3_pm1_combos": {f"{k[0]}+{k[1]}": v for k, v in pejaver_pp3_pm1_combos.items()},
        "pejaver_total": pej_total,
        "pejaver_cap_active_gt4": pej_exceeds_4,
        "pejaver_cap_eq4": pej_eq_4,
        "pejaver_cap_lt4": pej_lt_4,
        "pejaver_cap_inactive_le4": pej_uncapped_le4,
    },
    "holdout_proxy_kappa": kappa_results,
    "stratified_sensitivity_pp3_pm1": {
        "missense_only_pooled": sens_missense,
        "missense_pm1_genes_pooled": sens_pm1_genes,
        "missense_matched_genes_pooled": sens_matched,
        "missense_within_gene_stratified": sens_within_gene,
    },
    "clinvar": {
        "total_scvs": total_scvs,
        "pure_code_scvs": pure_code_scvs,
        "pure_code_pct": round(100.0 * pure_code_scvs / total_scvs, 4),
        "richards_vs_tavtigian_discordant": cv_disc_rich_tav,
        "richards_vs_tavtigian_pct": round(100.0 * cv_disc_rich_tav / pure_code_scvs, 3),
        "unreproducible_strict": cv_unreproducible,
        "unreproducible_pct": round(100.0 * cv_unreproducible / pure_code_scvs, 3),
        "ophth_panel_gene_count": len(OPHTH_IRD_GENES),
        "ophth_panel_genes": sorted(OPHTH_IRD_GENES),
        "ophth_ird_pure_scvs": sum(pure_ird_genes.values()),
        "ophth_ird_unreproducible_scvs": sum(unrep_ird_genes.values()),
        "ophth_ird_unreproducible_by_gene": dict(unrep_ird_genes.most_common()),
        "ophth_ird_examples": unrep_ird_examples,
        "top_submitters_unreproducible": [
            {"submitter": s, "unreproducible": c, "total_pure": total_by_submitter[s], "pct": round(100.0 * c / total_by_submitter[s], 2)}
            for s, c in unrep_by_submitter.most_common(15)
        ],
        "top_directions": [{"direction": d, "count": c} for d, c in unrep_by_direction.most_common(15)],
        "unreproducible_by_year": dict(sorted(unrep_by_year.items())),
        "precision_audit_200": {
            "seed": 20261217,
            "unrep_sample_n": len(sample_unrep),
            "conc_sample_n": len(sample_conc),
            "clean_distinct_base_unrep": parser_clean_unrep,
            "dup_base_in_unrep_sample": dup_base_in_sample,
            "clopper_pearson_95ci": [round(lo_cp, 4), round(hi_cp, 4)],
            "clean_distinct_base_conc": parser_clean_conc,
            "dup_base_in_conc_sample": dup_base_in_conc,
            "clopper_pearson_95ci_conc": [round(lo_cp_c, 4), round(hi_cp_c, 4)],
            "sample_unrep_first20": sample_unrep[:20],
            "sample_conc_first10": sample_conc[:10],
        },
    },
    "vci": vci_findings,
}

out_path = os.path.join(OUT_DIR, "genomelogic_master_receipts.json")
with open(out_path, "w") as f:
    json.dump(receipts, f, indent=2)
print(f"\nSaved master receipts to {out_path} ({os.path.getsize(out_path):,} bytes).")
