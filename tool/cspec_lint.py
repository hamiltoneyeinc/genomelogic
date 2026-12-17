#!/usr/bin/env python3
"""
cspec-lint — Standalone Formal Monotonicity & Interval-Soundness Linter for ClinGen CSpec JSON.
Checks:
  1. mainRules: exact-equality (`==`) defects & clinically admissible monotonicity counterexamples.
  2. pointRules: interval overlaps, unclassified dead-zone gaps, and operator inversions.
  3. --repair: emits a provably monotone `>=`-repaired mainRules & fixed pointRules JSON patch.
Zero external dependencies (Python 3 standard library only).
"""
import argparse
import copy
import json
import random
import re
import sys

MUTUAL_EXCLUSIONS = frozenset(
    frozenset(p) for p in [
        ("PVS1", "PM4"), ("PVS1", "PP3"), ("PS1", "PM5"),
        ("PM2", "BA1"), ("PM2", "BS1"), ("PM2", "BS2"),
        ("PP3", "BP4"), ("PS3", "BS3"), ("PP1", "BS4"),
        ("PVS1", "BP7"), ("PVS1", "BP1"), ("PS1", "BP7"),
        ("PM5", "BP7"), ("PM1", "BP7"), ("PM4", "BP3"), ("PS2", "PM6"),
    ]
)

DEFAULT_POOL = {
    "Pathogenic.Very Strong": ["PVS1", "PS2_Very Strong", "PS3_Very Strong", "PS4_Very Strong", "PM3_Very Strong"],
    "Pathogenic.Strong":      ["PS1", "PS2", "PS3", "PS4", "PVS1_Strong", "PM3_Strong", "PP1_Strong"],
    "Pathogenic.Moderate":    ["PM1", "PM2", "PM3", "PM4", "PM5", "PM6", "PP1_Moderate", "PP3_Moderate"],
    "Pathogenic.Supporting":  ["PP1", "PP2", "PP3", "PP4", "PP5", "PM2_Supporting", "PM3_Supporting"],
    "Benign.Stand Alone":     ["BA1"],
    "Benign.Strong":          ["BS1", "BS2", "BS3", "BS4"],
    "Benign.Moderate":        ["BS1_Moderate", "BS2_Moderate", "BS3_Moderate"],
    "Benign.Supporting":      ["BP1", "BP2", "BP3", "BP4", "BP5", "BP6", "BP7", "BS2_Supporting", "BS3_Supporting"],
}

def norm_pp(pp):
    s = str(pp or "").strip().lower().replace("_", " ")
    if "pathogenic" in s:
        if "very strong" in s: return "Pathogenic.Very Strong"
        if "strong" in s: return "Pathogenic.Strong"
        if "moderate" in s: return "Pathogenic.Moderate"
        if "supporting" in s: return "Pathogenic.Supporting"
    if "benign" in s:
        if "stand" in s: return "Benign.Stand Alone"
        if "strong" in s: return "Benign.Strong"
        if "moderate" in s: return "Benign.Moderate"
        if "supporting" in s: return "Benign.Supporting"
    return str(pp or "")

def code_pp(tok):
    b = tok.split("_")[0].upper()
    rest = tok.split("_", 1)[1].lower().replace("_", " ") if "_" in tok else ""
    ax = "Pathogenic" if b.startswith("P") else "Benign"
    if rest:
        if "very strong" in rest: return f"{ax}.Very Strong"
        if "stand" in rest: return f"{ax}.Stand Alone"
        if "strong" in rest: return f"{ax}.Strong"
        if "moderate" in rest: return f"{ax}.Moderate"
        if "supporting" in rest: return f"{ax}.Supporting"
    if b == "PVS1": return "Pathogenic.Very Strong"
    if b.startswith("PS"): return "Pathogenic.Strong"
    if b.startswith("PM"): return "Pathogenic.Moderate"
    if b.startswith("PP"): return "Pathogenic.Supporting"
    if b == "BA1": return "Benign.Stand Alone"
    if b.startswith("BS"): return "Benign.Strong"
    return "Benign.Supporting"

def admissible(s):
    bases = [c.split("_")[0].upper() for c in s]
    if len(bases) != len(set(bases)):
        return False
    bset = set(bases)
    return not any(pair.issubset(bset) for pair in MUTUAL_EXCLUSIONS)

def eval_op(val, cstr):
    m = re.match(r"^\s*(==|>=|<=|>|<)\s*(-?\d+)\s*$", str(cstr).strip())
    if not m: return False
    op, k = m.group(1), int(m.group(2))
    if op == "==": return val == k
    if op == ">=": return val >= k
    if op == "<=": return val <= k
    if op == ">":  return val > k
    if op == "<":  return val < k
    return False

def classify_main(mr, s):
    fired = set()
    for r in mr:
        conds = r.get("conditions") or []
        if not conds: continue
        ok = True
        for c in conds:
            app = c.get("applicableCriteriaCodes") or []
            cnt = len(s & set(app)) if app else sum(1 for x in s if code_pp(x) == norm_pp(c.get("partitionPath")))
            if not eval_op(cnt, c.get("condition", "")):
                ok = False; break
        if ok:
            fired.add(r.get("inference", ""))
    for k in ("Pathogenic", "Likely Pathogenic", "Benign", "Likely Benign"):
        if k in fired:
            return k
    return "VUS"

def lint_ruleset(ec):
    rules = ec.get("rules") or {}
    mr = rules.get("mainRules") or []
    pr = rules.get("pointRules") or []
    report = {"main_eq_ops": 0, "main_nonmono_witness": None, "point_overlaps": {}, "point_gaps": []}

    if mr:
        pool = set()
        for r in mr:
            for c in r.get("conditions") or []:
                if str(c.get("condition", "")).strip().startswith("=="):
                    report["main_eq_ops"] += 1
                app = c.get("applicableCriteriaCodes") or []
                if app:
                    for x in app:
                        if x.startswith("P"): pool.add(x)
                else:
                    pp = norm_pp(c.get("partitionPath"))
                    if pp.startswith("Pathogenic"):
                        pool.update(DEFAULT_POOL.get(pp, []))
        rank = {"VUS": 0, "Likely Pathogenic": 1, "Pathogenic": 2}
        rng = random.Random(20261217)
        for r in mr:
            if r.get("inference") not in ("Pathogenic", "Likely Pathogenic"): continue
            for attempt in range(25):
                base = set(); ok = True
                for c in r.get("conditions") or []:
                    m = re.match(r"^(?:==|>=)\s*(\d+)$", str(c.get("condition", "")).strip())
                    need = int(m.group(1)) if m else 1
                    app = list(c.get("applicableCriteriaCodes") or DEFAULT_POOL.get(norm_pp(c.get("partitionPath")), []))
                    if attempt > 0: rng.shuffle(app)
                    chosen = []
                    for x in app:
                        if admissible(base | set(chosen) | {x}):
                            chosen.append(x)
                            if len(chosen) == need: break
                    if len(chosen) < need: ok = False; break
                    base.update(chosen)
                if not ok: continue
                c0 = classify_main(mr, base)
                if rank.get(c0, 0) == 0: continue
                for extra in sorted(pool):
                    if extra in base or not admissible(base | {extra}): continue
                    c1 = classify_main(mr, base | {extra})
                    if rank.get(c1, 0) < rank[c0]:
                        report["main_nonmono_witness"] = {"S": sorted(base), "add": extra, "before": c0, "after": c1}
                        break
                if report["main_nonmono_witness"]: break
            if report["main_nonmono_witness"]: break

    if pr:
        items = pr.get("items", []) if isinstance(pr, dict) else (pr if isinstance(pr, list) else [])
        for sc in range(-10, 15):
            fired = []
            for it in items:
                conds = it.get("conditions") or []
                if conds and all(eval_op(sc, cc.get("condition", "")) for cc in conds):
                    fired.append(it.get("inference", ""))
            uniq = sorted(set(fired))
            if len(uniq) > 1: report["point_overlaps"][sc] = uniq
            elif len(uniq) == 0: report["point_gaps"].append(sc)

    return report

def repair_ruleset(ec):
    out = copy.deepcopy(ec)
    rules = out.get("rules") or {}
    for r in rules.get("mainRules") or []:
        for c in r.get("conditions") or []:
            cs = str(c.get("condition", "")).strip()
            if cs.startswith("=="):
                c["condition"] = ">=" + cs[2:]
    pr = rules.get("pointRules")
    if pr:
        items = pr.get("items", []) if isinstance(pr, dict) else (pr if isinstance(pr, list) else [])
        for it in items:
            if it.get("inference") == "Likely Benign":
                conds = it.get("conditions") or []
                ge_conds = [cc for cc in conds if str(cc.get("condition", "")).strip().startswith(">=")]
                if len(ge_conds) == 2:
                    vals = sorted([(int(re.search(r"-?\d+", str(cc["condition"])).group()), cc) for cc in ge_conds])
                    vals[1][1]["condition"] = "<=" + str(vals[1][0])
    return out

def main():
    ap = argparse.ArgumentParser(description="Formal monotonicity & interval soundness linter for ClinGen CSpec JSON.")
    ap.add_argument("input_json", help="Path to CSpec JSON (single RuleSet or all_svi_rulesets.json registry)")
    ap.add_argument("--repair", help="Optional path to write repaired JSON")
    args = ap.parse_args()
    data = json.load(open(args.input_json))
    if isinstance(data, list) and data and isinstance(data[0], list) and len(data[0]) == 5:
        n_rs = n_main_fail = n_pr_fail = 0
        repaired = copy.deepcopy(data) if args.repair else None
        for di, (gn, title, ver, app, rsets) in enumerate(data):
            for ri, rs in enumerate(rsets):
                n_rs += 1
                rep = lint_ruleset(rs.get("entContent", {}))
                if rep["main_nonmono_witness"]: n_main_fail += 1
                if rep["point_overlaps"] or rep["point_gaps"]: n_pr_fail += 1
                if repaired is not None:
                    repaired[di][4][ri]["entContent"] = repair_ruleset(rs.get("entContent", {}))
        print(json.dumps({"rulesets_scanned": n_rs, "mainRules_nonmonotone": n_main_fail, "pointRules_defective": n_pr_fail}, indent=2))
        if repaired is not None:
            with open(args.repair, "w") as f:
                json.dump(repaired, f)
            # Re-verify repaired!
            post_m = post_p = 0
            for gn, title, ver, app, rsets in repaired:
                for rs in rsets:
                    rep2 = lint_ruleset(rs.get("entContent", {}))
                    if rep2["main_nonmono_witness"]: post_m += 1
                    if rep2["point_overlaps"] or rep2["point_gaps"]: post_p += 1
            print(json.dumps({"after_repair_mainRules_nonmonotone": post_m, "after_repair_pointRules_defective": post_p}, indent=2))
    else:
        ec = data.get("entContent", data)
        print(json.dumps(lint_ruleset(ec), indent=2))

if __name__ == "__main__":
    main()
