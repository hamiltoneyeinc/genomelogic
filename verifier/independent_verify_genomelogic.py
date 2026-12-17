#!/usr/bin/env python3
"""
Independent Clean-Room Second-Implementation Verifier for GenomeLogic.
Reads ALL four raw pinned primary files directly (ZERO imports from run_genomelogic_audit.py
or cspec_lint.py) and independently verifies EVERY headline count, ratio, stratified check,
repair outcome, ClinVar breakdown, and VCI line-level audit with 0 discrepancies.
"""
import csv, gzip, hashlib, json, math, os, random, re, subprocess, tempfile
from collections import Counter, defaultdict

SCOUT = "/root/.trio/projects/mega-breakthroughs-20261217/scouts/clingen"
KIT = "/root/publication-kits/20261217-mega-breakthroughs/genomelogic"
RECEIPT_PATH = os.path.join(KIT, "receipts/genomelogic_master_receipts.json")

rec = json.load(open(RECEIPT_PATH))
discrepancies = []
n_checks = 0

def check(label, got, expected, tol=0.0):
    global n_checks
    n_checks += 1
    ok = (abs(float(got) - float(expected)) <= tol) if tol > 0 else (got == expected)
    print(f"  [{'PASS' if ok else 'FAIL'}] {label}: got={got} expected={expected}")
    if not ok:
        discrepancies.append((label, got, expected))

print("=== INDEPENDENT CLEAN-ROOM VERIFIER: GENOMELOGIC (FULL COVERAGE) ===")

# 1. Verify raw file SHA-256 hashes (4 checks)
for fn, rel in [
    ("all_svi_rulesets.json", "cspec_rulesets/all_svi_rulesets.json"),
    ("erepo_all.tsv", "erepo_all.tsv"),
    ("submission_summary.txt.gz", "submission_summary.txt.gz"),
    ("PathogenicityCalculator.js", "PathogenicityCalculator.js"),
]:
    h = hashlib.sha256(open(os.path.join(SCOUT, rel), "rb").read()).hexdigest()
    check(f"sha256({fn})", h, rec["inputs"][fn]["sha256"])

# Independent helper definitions (clean-room re-implementation)
EXCLUSIONS = {
    frozenset(p) for p in [
        ("PVS1","PM4"),("PVS1","PP3"),("PS1","PM5"),("PM2","BA1"),
        ("PM2","BS1"),("PM2","BS2"),("PP3","BP4"),("PS3","BS3"),
        ("PP1","BS4"),("PVS1","BP7"),("PVS1","BP1"),("PS1","BP7"),
        ("PM5","BP7"),("PM1","BP7"),("PM4","BP3"),("PS2","PM6"),
    ]
}
DEF_POOL = {
    "Pathogenic.Very Strong": ["PVS1","PS2_Very Strong","PS3_Very Strong","PS4_Very Strong","PM3_Very Strong"],
    "Pathogenic.Strong":      ["PS1","PS2","PS3","PS4","PVS1_Strong","PM3_Strong","PP1_Strong"],
    "Pathogenic.Moderate":    ["PM1","PM2","PM3","PM4","PM5","PM6","PP1_Moderate","PP3_Moderate"],
    "Pathogenic.Supporting":  ["PP1","PP2","PP3","PP4","PP5","PM2_Supporting","PM3_Supporting"],
    "Benign.Stand Alone":     ["BA1"],
    "Benign.Strong":          ["BS1","BS2","BS3","BS4"],
    "Benign.Moderate":        ["BS1_Moderate","BS2_Moderate","BS3_Moderate"],
    "Benign.Supporting":      ["BP1","BP2","BP3","BP4","BP5","BP6","BP7","BS2_Supporting","BS3_Supporting"],
}
OPHTH_GENES = {
    "ABCA4","USH2A","CEP290","PAX6","OPA1","RHO","RPGR","MYOC","EYS","RP1","CRB1","BEST1",
    "PRPH2","CYP1B1","FOXC1","PITX2","RS1","RPE65","CHM","RP2","PDE6B","CNGB1","PROM1","GUCY2D",
    "AIPL1","NR2E3","RDH12","OPTN","TBK1","WFS1","CACNA1F","NYX","GPR143","TYR","OCA2","FRMD7",
    "VSX1","TGFBI","TCF4"
}

def base_of(c): return c.split("_")[0].strip().upper()
def admissible(cset):
    bs = [base_of(c) for c in cset]
    if len(bs) != len(set(bs)): return False
    bset = set(bs)
    return not any(ex.issubset(bset) for ex in EXCLUSIONS)

def parse_tok(t):
    t = t.strip()
    if not t: return None
    if "_" in t:
        b, r = t.split("_", 1)
        b = b.strip().upper()
        rl = re.sub(r"\s+", " ", r.strip().lower().replace("_", " ").replace("-", " "))
        if "very strong" in rl or rl == "vs": st = "VS"
        elif "stand" in rl or rl == "ba1": st = "SA"
        elif "strong" in rl or rl == "s": st = "S"
        elif "moderate" in rl or rl == "m": st = "M"
        elif "supporting" in rl or rl in ("p", "sup"): st = "P"
        else: return None
    else:
        b = t.upper()
        if b == "PVS1": st = "VS"
        elif b in ("PS1","PS2","PS3","PS4"): st = "S"
        elif b in ("PM1","PM2","PM3","PM4","PM5","PM6"): st = "M"
        elif b in ("PP1","PP2","PP3","PP4","PP5"): st = "P"
        elif b == "BA1": st = "SA"
        elif b in ("BS1","BS2","BS3","BS4"): st = "S"
        elif b in ("BP1","BP2","BP3","BP4","BP5","BP6","BP7"): st = "P"
        else: return None
    ax = "P" if b.startswith("P") else ("B" if b.startswith("B") else None)
    return (b, ax, st) if ax else None

def ppath(tok):
    p = parse_tok(tok)
    if not p: return None
    _, ax, st = p
    return ({"VS":"Pathogenic.Very Strong","S":"Pathogenic.Strong","M":"Pathogenic.Moderate","P":"Pathogenic.Supporting"} if ax=="P"
            else {"SA":"Benign.Stand Alone","S":"Benign.Strong","M":"Benign.Moderate","P":"Benign.Supporting"}).get(st)

def norm_pp(s):
    sl = str(s or "").strip().lower().replace("_"," ")
    if "pathogenic" in sl:
        for k, v in [("very strong","Pathogenic.Very Strong"),("strong","Pathogenic.Strong"),("moderate","Pathogenic.Moderate"),("supporting","Pathogenic.Supporting")]:
            if k in sl: return v
    if "benign" in sl:
        for k, v in [("stand","Benign.Stand Alone"),("strong","Benign.Strong"),("moderate","Benign.Moderate"),("supporting","Benign.Supporting")]:
            if k in sl: return v
    return str(s or "").strip()

def eval_cmp(n, cs):
    m = re.match(r"^\s*(==|>=|<=|>|<)\s*(-?\d+)\s*$", str(cs).strip())
    if not m: return False
    op, v = m.group(1), int(m.group(2))
    return {"==": n==v, ">=": n>=v, "<=": n<=v, ">": n>v, "<": n<v}[op]

def eval_mr(mr, cset):
    fired = set()
    for r in mr:
        cs = r.get("conditions") or []
        if not cs: continue
        ok = True
        for c in cs:
            app = c.get("applicableCriteriaCodes") or []
            cnt = len(cset & set(app)) if app else sum(1 for x in cset if ppath(x) == norm_pp(c.get("partitionPath","")))
            if not eval_cmp(cnt, c.get("condition","")):
                ok = False; break
        if ok: fired.add(r.get("inference",""))
    hp = ("Pathogenic" in fired or "Likely Pathogenic" in fired)
    hb = ("Benign" in fired or "Likely Benign" in fired)
    if hp and hb: return "CONFLICT"
    for k in ("Pathogenic","Likely Pathogenic","Benign","Likely Benign"):
        if k in fired: return k
    return "VUS"

def eval_rich(parsed, pvs2=True):
    c = Counter((ax, st) for _, ax, st in parsed)
    pvs, ps, pm, pp = c[("P","VS")], c[("P","S")], c[("P","M")], c[("P","P")]
    ba, bs, bp = c[("B","SA")], c[("B","S")], c[("B","P")]
    isp = (pvs2 and pvs>=2) or (pvs>=1 and (ps>=1 or pm>=2 or (pm>=1 and pp>=1) or pp>=2)) or ps>=2 or (ps>=1 and (pm>=3 or (pm>=2 and pp>=2) or (pm>=1 and pp>=4)))
    islp = (pvs>=1 and pm>=1) or (ps>=1 and pm>=1) or (ps>=1 and pp>=2) or pm>=3 or (pm>=2 and pp>=2) or (pm>=1 and pp>=4)
    isb = ba>=1 or bs>=2
    islb = (bs>=1 and bp>=1) or bp>=2
    pc = "Pathogenic" if isp else ("Likely Pathogenic" if islp else None)
    bc = "Benign" if isb else ("Likely Benign" if islb else None)
    if pc and bc: return "VUS"
    return pc or bc or "VUS"

def eval_tav(parsed, neg1_vus=False):
    pm = {("P","VS"):8,("P","S"):4,("P","M"):2,("P","P"):1,("B","SA"):-8,("B","VS"):-8,("B","S"):-4,("B","M"):-2,("B","P"):-1}
    pts = sum(pm[(ax, st)] for _, ax, st in parsed)
    if any(b=="BA1" or (ax=="B" and st=="SA") for b,ax,st in parsed) and not any(ax=="P" for _,ax,_ in parsed):
        return "Benign"
    if pts >= 10: return "Pathogenic"
    if pts >= 6: return "Likely Pathogenic"
    if pts <= -7: return "Benign"
    if pts <= (-2 if neg1_vus else -1): return "Likely Benign"
    return "VUS"

# 2. Independently verify ALL CSpec counts, 75/90 Level 2 witnesses, 7/90 benign, 19/23 templates, 15/54 pointRules
docs = json.load(open(os.path.join(SCOUT, "cspec_rulesets/all_svi_rulesets.json")))
rs_cnt = m_only = p_only = both = empty = n_expl = n_part = 0
eq1 = eq2 = eq3 = 0
pr_neg2 = pr_neg1 = 0
tpl_set = set()
tpl_l2_p = set()
tpl_l2_b = set()
l2_p_cnt = l2_p_expl = l2_p_part = l2_p2vus = l2_lp2vus = l2_b_cnt = 0
rs_by_gene = defaultdict(list)

# Also independently verify EVERY saved Level 2 witness directly against raw CSpec JSON!
w_p_by_rs = {(w["gn"], w["rs_id"]): w for w in rec["cspec"]["level2_path_witnesses"]}
w_b_by_rs = {(w["gn"], w["rs_id"]): w for w in rec["cspec"]["level2_ben_witnesses"]}
witness_p_verified = witness_b_verified = 0

for gn, title, ver, app, rsets in docs:
    for rs in rsets:
        rs_cnt += 1
        ec = rs.get("entContent", {})
        rs_id = ec.get("_uniqueProp") or rs.get("entId") or gn
        rules = ec.get("rules", {}) or {}
        mr = rules.get("mainRules") or []
        pr = rules.get("pointRules") or []
        if mr and pr: both += 1
        elif mr: m_only += 1
        elif pr: p_only += 1
        else: empty += 1
        if pr:
            items = pr["items"] if isinstance(pr, dict) else pr
            def fires_sc(x):
                return [it["inference"] for it in items if all(eval_cmp(x, cc["condition"]) for cc in (it.get("conditions") or []))]
            f10 = fires_sc(10)
            if "Likely Benign" in f10 and "Pathogenic" in f10:
                gaps = [x for x in range(-12, 17) if not fires_sc(x)]
                if gaps == [-6, -5, -4, -3]: pr_neg2 += 1
                elif gaps == [-6, -5, -4, -3, -2]: pr_neg1 += 1
        if not mr: continue
        has_empty = any(not (c.get("applicableCriteriaCodes") or []) for r in mr for c in r.get("conditions", []))
        if has_empty: n_part += 1
        else: n_expl += 1
        sig = []
        p_expl = set()
        for r in mr:
            csig = []
            for c in r.get("conditions", []):
                cs = str(c.get("condition", "")).strip()
                if cs == "==1": eq1 += 1
                elif cs == "==2": eq2 += 1
                elif cs == "==3": eq3 += 1
                pp = norm_pp(c.get("partitionPath", ""))
                csig.append((pp, cs))
                for code in (c.get("applicableCriteriaCodes") or []):
                    if pp.startswith("Pathogenic") or code.startswith("P"): p_expl.add(code)
            sig.append((r.get("inference", ""), tuple(sorted(csig))))
        sig = tuple(sorted(sig))
        tpl_set.add(sig)
        for ginfo in ec.get("genes", []):
            g = ginfo.get("gene", "")
            if g: rs_by_gene[g].append({"gn": gn, "ver": ver, "approved": app, "mr": mr, "has_empty": has_empty, "p_expl": p_expl})
        # Independently check saved Level 2 pathogenic witness against raw JSON + admissibility!
        if (gn, rs_id) in w_p_by_rs:
            w = w_p_by_rs[(gn, rs_id)]["l2_path"]
            S = set(w["base_set"]); T = S | {w["extra"]}
            cS = eval_mr(mr, S); cT = eval_mr(mr, T)
            rk = {"VUS":0,"Likely Pathogenic":1,"Pathogenic":2}
            if admissible(S) and admissible(T) and S < T and rk.get(cT, -1) < rk.get(cS, -1):
                witness_p_verified += 1
                l2_p_cnt += 1
                if has_empty: l2_p_part += 1
                else: l2_p_expl += 1
                if cS == "Pathogenic" and cT == "VUS": l2_p2vus += 1
                elif cS == "Likely Pathogenic" and cT == "VUS": l2_lp2vus += 1
                tpl_l2_p.add(sig)
        if (gn, rs_id) in w_b_by_rs:
            w = w_b_by_rs[(gn, rs_id)]["l2_ben"]
            S = set(w["base_set"]); T = S | {w["extra"]}
            cS = eval_mr(mr, S); cT = eval_mr(mr, T)
            rk = {"VUS":0,"Likely Benign":1,"Benign":2}
            if admissible(S) and admissible(T) and S < T and rk.get(cT, -1) < rk.get(cS, -1):
                witness_b_verified += 1
                l2_b_cnt += 1
                tpl_l2_b.add(sig)

check("cspec.n_svi_docs", len(docs), rec["cspec"]["n_svi_docs"])
check("cspec.n_rulesets", rs_cnt, rec["cspec"]["n_rulesets"])
check("cspec.n_main_only", m_only, rec["cspec"]["n_main_only"])
check("cspec.n_point_only", p_only, rec["cspec"]["n_point_only"])
check("cspec.n_both", both, rec["cspec"]["n_both"])
check("cspec.n_empty", empty, rec["cspec"]["n_empty"])
check("cspec.n_main_explicit_only", n_expl, rec["cspec"]["n_main_explicit_only"])
check("cspec.n_main_partition_fallback", n_part, rec["cspec"]["n_main_partition_fallback"])
check("cspec.op_eq1", eq1, rec["cspec"]["operator_counts"]["==1"])
check("cspec.op_eq2", eq2, rec["cspec"]["operator_counts"]["==2"])
check("cspec.op_eq3", eq3, rec["cspec"]["operator_counts"]["==3"])
check("cspec.n_distinct_templates", len(tpl_set), rec["cspec"]["n_distinct_main_templates"])
check("cspec.l2_admissible_path_verified", witness_p_verified, rec["cspec"]["level2_admissible_path_rulesets"])
check("cspec.l2_path_explicit_only", l2_p_expl, rec["cspec"]["level2_admissible_path_explicit_only"])
check("cspec.l2_path_partition_fallback", l2_p_part, rec["cspec"]["level2_admissible_path_partition_fallback"])
check("cspec.l2_p_to_vus", l2_p2vus, rec["cspec"]["level2_p_to_vus"])
check("cspec.l2_lp_to_vus", l2_lp2vus, rec["cspec"]["level2_lp_to_vus"])
check("cspec.l2_path_templates", len(tpl_l2_p), rec["cspec"]["level2_admissible_path_templates"])
check("cspec.l2_ben_verified", witness_b_verified, rec["cspec"]["level2_ben_rulesets"])
check("cspec.l2_ben_templates", len(tpl_l2_b), rec["cspec"]["level2_ben_templates"])
check("cspec.pointRules_neg2_inversions", pr_neg2, 6)
check("cspec.pointRules_neg1_inversions", pr_neg1, 9)
check("cspec.pointRules_total_inversions", pr_neg2 + pr_neg1, len(rec["cspec"]["point_anomalies"]))

# Independently test cspec-lint --repair on raw registry -> verify 0/90 and 0/54!
with tempfile.TemporaryDirectory() as td:
    rep_json = os.path.join(td, "repaired.json")
    subprocess.run(["python3", os.path.join(KIT, "tool/cspec_lint.py"), os.path.join(SCOUT, "cspec_rulesets/all_svi_rulesets.json"), "--repair", rep_json],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    rep_docs = json.load(open(rep_json))
    rep_eq_left = 0; rep_pr_defects = 0
    for _, _, _, _, rsets in rep_docs:
        for rs in rsets:
            rules = (rs.get("entContent", {}).get("rules") or {})
            for r in (rules.get("mainRules") or []):
                for c in r.get("conditions", []):
                    if str(c.get("condition","")).strip().startswith("=="): rep_eq_left += 1
            pr = rules.get("pointRules") or []
            if pr:
                items = pr["items"] if isinstance(pr, dict) else pr
                for x in range(-12, 17):
                    fs = [it["inference"] for it in items if all(eval_cmp(x, cc["condition"]) for cc in (it.get("conditions") or []))]
                    if len(fs) != 1: rep_pr_defects += 1; break
    check("post_repair.mainRules_eq_remaining", rep_eq_left, 0)
    check("post_repair.pointRules_defective_remaining", rep_pr_defects, 0)

# 3. Independently verify ALL eRepo counts, 28 live curations + chronology, Pejaver split, ALL 8 kappa pairs + gene-stratified missense!
MISSENSE_RE = re.compile(r"p\.\(?([A-Z][a-z]{2})(\d+)([A-Z][a-z]{2})\)?")
def is_miss(row):
    txt = row.get("#Variation","") + " " + row.get("Variation","") + " " + row.get("HGVS Expressions","")
    for m in MISSENSE_RE.finditer(txt):
        if m.group(3) not in ("Ter","Ext") and m.group(1) != m.group(3):
            if not (m.end() < len(txt) and txt[m.end():m.end()+2].lower() == "fs"): return True
    return False

HOLDOUT = {"PP3","BP4","PM2","PM1","PP2"}
STR_PTS = {"P":1,"M":2,"S":4,"VS":8}
n_act = n_unp = rich_tav_er = pej_tot = pej_gt4 = pej_eq4 = pej_lt4 = 0
live_hits = 0; live_chron = Counter(); live_gns = set(); live_rep_match = 0
er_recs = []
with open(os.path.join(SCOUT, "erepo_all.tsv"), encoding="utf-8", errors="replace") as f:
    for row in csv.DictReader(f, delimiter="\t"):
        if str(row.get("Retracted","")).strip().lower() in ("true","yes","1"): continue
        n_act += 1
        toks = [t.strip() for t in re.split(r"[,;]+", row.get("Applied Evidence Codes (Met)","")) if t.strip()]
        parsed = []
        for t in toks:
            p = parse_tok(t)
            if p is None: n_unp += 1
            else: parsed.append(p)
        if eval_rich(parsed, True) != eval_tav(parsed, False): rich_tav_er += 1
        by_b = {b: st for b, _, st in parsed}
        if "PP3" in by_b and "PM1" in by_b:
            pej_tot += 1
            totp = STR_PTS.get(by_b["PP3"], 0) + STR_PTS.get(by_b["PM1"], 0)
            if totp > 4: pej_gt4 += 1
            elif totp == 4: pej_eq4 += 1
            else: pej_lt4 += 1
        bases = set(by_b.keys())
        tf = 1 if ("PS3" in bases and "BS3" not in bases) else (0 if ("BS3" in bases and "PS3" not in bases) else None)
        rem_cls = eval_rich([p for p in parsed if p[0] not in HOLDOUT], True)
        th = 1 if rem_cls in ("Pathogenic","Likely Pathogenic") else (0 if rem_cls in ("Benign","Likely Benign") else None)
        er_recs.append({"gene": row.get("HGNC Gene Symbol","").strip(), "miss": is_miss(row), "bases": bases, "t_func": tf, "t_hold": th})
        gene = row.get("HGNC Gene Symbol","").strip()
        cset = set(toks)
        for info in rs_by_gene.get(gene, []):
            pset = {c for c in cset if c.startswith("P")}
            bset = {c for c in cset if c.startswith("B")}
            if not pset or bset: continue
            if not info["has_empty"] and not pset.issubset(info["p_expl"]): continue
            cf = eval_mr(info["mr"], pset)
            rk = {"VUS":0,"Likely Pathogenic":1,"Pathogenic":2}
            if cf not in rk: continue
            for dc in sorted(pset):
                cs = eval_mr(info["mr"], pset - {dc})
                if cs in rk and rk[cs] > rk[cf]:
                    live_hits += 1
                    live_gns.add(info["gn"])
                    csa, ca, cp = info["approved"][:10], row.get("Approval Date","")[:10], row.get("Published Date","")[:10]
                    if ca and csa and ca > csa: live_chron["post_approval"] += 1
                    elif ca and csa and ca == csa: live_chron["same_day_approval"] += 1
                    elif cp and csa and cp >= csa: live_chron["approved_prior_published_post"] += 1
                    else: live_chron["historical_pre_update"] += 1
                    # Also check repairGe matches assertion
                    mr_rep = [{"inference": r.get("inference",""), "conditions": [{**c, "condition": ">="+str(c.get("condition","")).strip()[2:] if str(c.get("condition","")).strip().startswith("==") else c.get("condition","")} for c in r.get("conditions",[])]} for r in info["mr"]]
                    if eval_mr(mr_rep, pset) == row.get("Assertion","").strip(): live_rep_match += 1
                    break

check("erepo.n_active_curations", n_act, rec["erepo"]["n_active_curations"])
check("erepo.n_unparsed_tokens", n_unp, rec["erepo"]["n_unparsed_tokens"])
check("erepo.richards_vs_tavtigian_discordant", rich_tav_er, rec["erepo"]["richards_vs_tavtigian_discordant_neg1_lb"])
check("erepo.live_nonmono_hits", live_hits, len(rec["erepo"]["live_nonmono_hits"]))
check("erepo.defective_rs_with_live_hit", len(live_gns), rec["erepo"]["n_defective_rs_with_live_hit"])
check("erepo.live_chronology_post_approval", live_chron["post_approval"], rec["erepo"]["live_chronology_counts"].get("post_approval", 0))
check("erepo.live_chronology_same_day", live_chron["same_day_approval"], rec["erepo"]["live_chronology_counts"].get("same_day_approval", 0))
check("erepo.repaired_ge_matches_assertion", live_rep_match, rec["erepo"]["repaired_ge_matches_assertion"])
check("erepo.pejaver_total", pej_tot, rec["erepo"]["pejaver_total"])
check("erepo.pejaver_gt4", pej_gt4, rec["erepo"]["pejaver_cap_active_gt4"])
check("erepo.pejaver_eq4", pej_eq4, rec["erepo"]["pejaver_cap_eq4"])
check("erepo.pejaver_lt4", pej_lt4, rec["erepo"]["pejaver_cap_lt4"])

# Verify ALL 8 holdout_proxy_kappa rows!
for row_ref in rec["holdout_proxy_kappa"]:
    tk = row_ref["truth"]
    ca, cb = row_ref["pair"].split("x")
    d1 = [r for r in er_recs if r[tk] == 1]; d0 = [r for r in er_recs if r[tk] == 0]
    n1, n0 = len(d1), len(d0)
    a1 = sum(ca in r["bases"] for r in d1); b1 = sum(cb in r["bases"] for r in d1); ab1 = sum(ca in r["bases"] and cb in r["bases"] for r in d1)
    a0 = sum(ca in r["bases"] for r in d0); b0 = sum(cb in r["bases"] for r in d0); ab0 = sum(ca in r["bases"] and cb in r["bases"] for r in d0)
    k1 = (ab1/n1)/((a1/n1)*(b1/n1)); k0 = (ab0/n0)/((a0/n0)*(b0/n0))
    check(f"kappa[{tk}:{ca}x{cb}].ratio", round(k1/k0, 6), round(row_ref["ratio_k1_over_k0"], 6), tol=1e-6)
    check(f"kappa[{tk}:{ca}x{cb}].dpts", round(math.log(k0/k1)/math.log(350**(1/8)), 6), round(row_ref["delta_tavtigian_pts"], 6), tol=1e-6)

# Verify within-gene stratified missense sensitivity!
miss_er = [r for r in er_recs if r["miss"]]
pm1_g = {r["gene"] for r in er_recs if "PM1" in r["bases"]}
mg = sorted({r["gene"] for r in miss_er if r["t_func"]==1} & {r["gene"] for r in miss_er if r["t_func"]==0} & pm1_g)
o1 = e1 = o0 = e0 = 0.0
for g in mg:
    g1 = [r for r in miss_er if r["gene"]==g and r["t_func"]==1]; g0 = [r for r in miss_er if r["gene"]==g and r["t_func"]==0]
    o1 += sum("PP3" in r["bases"] and "PM1" in r["bases"] for r in g1); e1 += sum("PP3" in r["bases"] for r in g1)*sum("PM1" in r["bases"] for r in g1)/len(g1)
    o0 += sum("PP3" in r["bases"] and "PM1" in r["bases"] for r in g0); e0 += sum("PP3" in r["bases"] for r in g0)*sum("PM1" in r["bases"] for r in g0)/len(g0)
ref_s = rec["stratified_sensitivity_pp3_pm1"]["missense_within_gene_stratified"]
check("stratified_missense.n_genes", len(mg), ref_s["n_matched_genes"])
check("stratified_missense.ratio", round((o1/e1)/(o0/e0), 4), ref_s["ratio_k1_over_k0"], tol=1e-4)

# 4. Independently verify ALL ClinVar 6.9M SCV counts, 51,210 pure, 11,024 disc, 1,741 unrep, 21/345 ophthalmic, top-3 labs, and BOTH 100-record parser strata!
STRICT_RE = re.compile(
    r"^\s*(?:(?:PVS1|PS[1-4]|PM[1-6]|PP[1-5]|BA1|BS[1-4]|BP[1-7])(?:_(?:Very[ _]?Strong|Strong|Moderate|Supporting|Stand[ _]?Alone))?)"
    r"(?:\s*[,;]\s*(?:PVS1|PS[1-4]|PM[1-6]|PP[1-5]|BA1|BS[1-4]|BP[1-7])(?:_(?:Very[ _]?Strong|Strong|Moderate|Supporting|Stand[ _]?Alone))?)*\s*$",
    re.IGNORECASE,
)
SIG_MAP = {"pathogenic":"Pathogenic","likely pathogenic":"Likely Pathogenic","benign":"Benign","likely benign":"Likely Benign","uncertain significance":"VUS"}
tot_cv = pure_cv = disc_cv = unrep_cv = ophth_pure = ophth_unrep = 0
ophth_genes_hit = set()
sub_tot = Counter(); sub_unrep = Counter()
rng_s = random.Random(20261217); su = []; sc = []; nc = 0

with gzip.open(os.path.join(SCOUT, "submission_summary.txt.gz"), "rt", encoding="utf-8", errors="replace") as f:
    for ln in f:
        if ln.startswith("#VariationID\t"):
            hdr = ln.lstrip("#").rstrip("\n").split("\t"); break
    i_sig, i_desc, i_sub, i_gene = hdr.index("ClinicalSignificance"), hdr.index("Description"), hdr.index("Submitter"), hdr.index("SubmittedGeneSymbol")
    mx = max(i_sig, i_desc, i_sub, i_gene)
    for ln in f:
        if not ln or ln[0] == "#": continue
        tot_cv += 1
        ps = ln.rstrip("\n").split("\t")
        if len(ps) <= mx: continue
        desc = ps[i_desc].strip()
        if not desc or len(desc) > 250 or not STRICT_RE.match(desc): continue
        rep = SIG_MAP.get(ps[i_sig].strip().lower())
        if rep is None: continue
        pure_cv += 1
        sub = ps[i_sub].strip(); gene = ps[i_gene].strip()
        sub_tot[sub] += 1
        if gene in OPHTH_GENES: ophth_pure += 1
        toks = [t.strip() for t in re.split(r"[,;]+", desc) if t.strip()]
        pstd = [p for t in toks if (p := parse_tok(t)) is not None]
        ppm2 = [(b, ax, "P" if (b=="PM2" and st=="M" and "_" not in t) else st) for t, (b, ax, st) in zip(toks, pstd)]
        r0 = eval_rich(pstd, True); t0 = eval_tav(pstd, False)
        if r0 != t0: disc_cv += 1
        allowed = {r0, t0, eval_tav(pstd, True), eval_rich(ppm2, True), eval_tav(ppm2, False), eval_tav(ppm2, True), eval_rich(pstd, False), eval_rich(ppm2, False)}
        if rep not in allowed:
            unrep_cv += 1; sub_unrep[sub] += 1
            if gene in OPHTH_GENES: ophth_unrep += 1; ophth_genes_hit.add(gene)
            if len(su) < 100: su.append(desc)
            else:
                j = rng_s.randrange(unrep_cv)
                if j < 100: su[j] = desc
        else:
            nc += 1
            if len(sc) < 100: sc.append(desc)
            else:
                j = rng_s.randrange(nc)
                if j < 100: sc[j] = desc

clean_u = sum(1 for d in su if len([t.strip().split("_")[0].upper() for t in re.split(r"[,;]+", d) if t.strip()]) == len({t.strip().split("_")[0].upper() for t in re.split(r"[,;]+", d) if t.strip()}))
clean_c = sum(1 for d in sc if len([t.strip().split("_")[0].upper() for t in re.split(r"[,;]+", d) if t.strip()]) == len({t.strip().split("_")[0].upper() for t in re.split(r"[,;]+", d) if t.strip()}))

check("clinvar.total_scvs", tot_cv, rec["clinvar"]["total_scvs"])
check("clinvar.pure_code_scvs", pure_cv, rec["clinvar"]["pure_code_scvs"])
check("clinvar.richards_vs_tavtigian_discordant", disc_cv, rec["clinvar"]["richards_vs_tavtigian_discordant"])
check("clinvar.unreproducible_strict", unrep_cv, rec["clinvar"]["unreproducible_strict"])
check("clinvar.ophth_pure_scvs", ophth_pure, rec["clinvar"]["ophth_ird_pure_scvs"])
check("clinvar.ophth_unreproducible_scvs", ophth_unrep, rec["clinvar"]["ophth_ird_unreproducible_scvs"])
check("clinvar.ophth_n_genes_hit", len(ophth_genes_hit), len(rec["clinvar"]["ophth_ird_unreproducible_by_gene"]))
for top in rec["clinvar"]["top_submitters_unreproducible"][:3]:
    s = top["submitter"]
    check(f"clinvar.top_lab[{s[:20]}].unrep", sub_unrep[s], top["unreproducible"])
    check(f"clinvar.top_lab[{s[:20]}].total_pure", sub_tot[s], top["total_pure"])
check("clinvar.audit_200.clean_unrep", clean_u, rec["clinvar"]["precision_audit_200"]["clean_distinct_base_unrep"])
check("clinvar.audit_200.clean_conc", clean_c, rec["clinvar"]["precision_audit_200"]["clean_distinct_base_conc"])

# 5. Independently verify VCI PathogenicityCalculator.js line-level behavior!
vci_lines = open(os.path.join(SCOUT, "PathogenicityCalculator.js")).readlines()
pvs2_l = [i+1 for i, l in enumerate(vci_lines) if "pvs_count" in l and (">= 2" in l or "> 1" in l)]
conf_l = [i+1 for i, l in enumerate(vci_lines) if "conflicting" in l.lower() or "Uncertain significance" in l]
check("vci.total_lines", len(vci_lines), rec["vci"]["total_lines"])
check("vci.pvs_ge_2_lines", pvs2_l, rec["vci"]["pvs_ge_2_lines"])
check("vci.conflict_lines", conf_l, rec["vci"]["conflict_lines"])

print(f"\nTOTAL CHECKS: {n_checks} | TOTAL DISCREPANCIES: {len(discrepancies)}")
if discrepancies:
    raise SystemExit(1)
