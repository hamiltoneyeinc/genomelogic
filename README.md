# GenomeLogic

**Formal Analysis and Structural Audit of Clinical Variant Classification Specifications: Non-Monotonicity, Operator-Inversion Defects, and Proxy-Labelled Evidence Double-Counting in NIH/ClinGen and ClinVar**

**Author:** Christopher Hamilton, O.D. (ORCID `0009-0007-5367-8615`)  
**Zenodo DOI:** [10.5281/zenodo.25349528](https://doi.org/10.5281/zenodo.25349528) | **Repository:** [https://github.com/hamiltoneyeinc/genomelogic](https://github.com/hamiltoneyeinc/genomelogic)

## Key Verified Results (December 2026 Pinned Snapshots)

1. **Template-Inherited Admissible Non-Monotonicity (`mainRules`):** Under schema partition semantics and 16 ACMG/ClinGen mutual-exclusion rules (`A_v(S)`), **19 of 23 distinct templates** (**75 / 90 RuleSets**, `83.3%`: 60 RuleSets with `P -> VUS` and 15 with `LP -> VUS`; 55/70 explicit-code VCEP RuleSets + 20/20 partition-level RuleSets including root `GN001`) fail monotonicity, alongside `7 / 90` (`3 / 23` templates) benign non-monotonicities. Across `7,484` active 3-star ClinGen eRepo curations governed by those 75 RuleSets (`14,305` total active curations, `0` unparsed), **28 clinically admissible curations** (spanning `9 / 75` specifications, including 4 strictly post-release curations in *GFAP* `2132009`/`16171` under `GN157 v1.0` and *GAMT* `2446459`/`1312506` under `GN026 v2.0`, 1 same-day curation in *LZTR1* `2078744` under `GN094 v1.3`, and 1 approved-prior/published-post curation in *PTEN* `7833` under `GN003 v3.2`) trigger literal CSpec downgrades.
2. **Published Registry Operator-Inversion Defect (`pointRules`):** **15 of 54** (`27.8%`) published `pointRules` RuleSets—including *TP53* (`GN009`), two Glaucoma specifications (`GN019`, `GN104`), and the December 4, 2026 X-linked Inherited Retinal Disease specification (`GN165`)—invert `<=` to `>=` in Rule 4 (`Likely Benign`), creating an unclassified dead zone on scores `-6..-3` (6 specs) or `-6..-2` (9 specs) under every evaluation semantics and matching both `Likely Benign` and `Pathogenic` at scores `>= 10` under unordered set evaluation.
3. **Proxy-Labelled `PP3 x PM1` Dependence & 92.0% Pejaver-Cap Coverage Gap:** Excluding `{PP3, BP4, PM2, PM1, PP2}` from proxy labels estimates `PP3 x PM1` class-conditional inflation under functional-assay truth (`PS3` vs. `BS3`, `n1 = 1,855`, `n0 = 311`): `kappa_1 / kappa_0 = 0.328` (95% CI `[0.244, 0.454]`, `+1.52` Tavtigian points). Restricting to missense variants and stratifying *within genes* across all `32` matched genes preserves the effect: `kappa_1 / kappa_0 = 0.452` (95% CI `[0.334, 0.714]`, `+1.09` points). Meanwhile, **984 / 1,070 (`92.0%`)** live `PP3 + PM1` eRepo curations sit at or below Pejaver's 4-point ceiling (`825` strictly below, `159` at exactly 4 points).
4. **ClinVar Structured-Code Reproducibility (`6,907,064` SCVs):** Among `51,210` (`0.74%`) pure structured-code submissions, `11,024` (`21.53%`) change class between standard Richards 2015 and Tavtigian 2020, and **1,741 (`3.40%`)** are unreproducible from their reported criterion lists under any standard variant of either framework (200-sample deterministic parser audit: `100/100` unreproducible and `100/100` concordant clean distinct-base parses, Clopper–Pearson 95% CI `[0.9638, 1.0000]` each), including `21 / 345` across a 39-gene ophthalmic Mendelian disease panel.

## Repository Contents

- `paper/genomelogic_paper.pdf` & `paper/paper.typ` — 8-page publication manuscript (Typst, JSON-bound to receipts).
- `lean/` — Lean 4.33.1 + Mathlib formal library (**32 kernel-checked theorems**, zero `sorry`, standard axioms `[propext, Classical.choice, Quot.sound]` only, `leanchecker` exit `0`).
- `tool/cspec_lint.py` — Zero-dependency Python CLI for CSpec JSON auditing and syntactic repair (`--repair`, applying `repairGe` on `mainRules` and restoring `<=` in Rule 4 `pointRules`, reducing defects to `0/90` and `0/54`).
- `scripts/run_genomelogic_audit.py` & `scripts/make_figures.py` — Deterministic empirical audit and vector figure pipeline.
- `verifier/independent_verify_genomelogic.py` — Independent second-implementation verifier (**77 checks, 0 discrepancies**).
- `receipts/` — Master JSON receipts, Lean axiom inventory, `leanchecker` log, and verifier transcript.
- `figures/` — Three vector PDF figures and `visual_proof_card.png` (`1280x720`).

## Quick Reproduction

```bash
# 1. Verify Lean 4.33.1 theorems and kernel axioms
cd lean && lake build && lake env lean CheckAxioms.lean && lake env leanchecker GenomeLogic

# 2. Run independent 77-check second-implementation verifier
python3 verifier/independent_verify_genomelogic.py

# 3. Audit and repair any ClinGen CSpec JSON file
python3 tool/cspec_lint.py path/to/cspec.json --repair path/to/repaired.json

# 4. Verify staged release checksums (zero network calls)
bash launch/launch_genomelogic.sh --verify
```

## License

MIT License (`LICENSE`).
