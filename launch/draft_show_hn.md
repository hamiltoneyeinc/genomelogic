# Show HN Draft — GenomeLogic (STAGED DRAFT ONLY — DO NOT AUTO-POST)

**Title:** Show HN: GenomeLogic – Lean 4 formal audit & linter for NIH/ClinGen clinical genetics JSON rules

**Body:**
Hi HN,

I built `cspec-lint` and a 32-theorem Lean 4.33.1 proof suite (`GenomeLogic`) after auditing all 260 live RuleSets in the NIH/ClinGen Criteria Specification (CSpec) JSON registry (`cspec.genome.network`), ClinGen's Variant Curation Interface calculator (`PathogenicityCalculator.js`), all 14,305 active 3-star ClinGen eRepo curations, and all 6.9M ClinVar submissions (Dec 2026 snapshots).

Four concrete findings:

1. **83.3% of CSpec `mainRules` fail monotonicity (19/23 templates, 75/90 RuleSets):** Because conditions encode exact counts (`==1`, `==2`, `==3`) instead of `>=`, adding valid pathogenic evidence can downgrade a variant from Pathogenic or Likely Pathogenic to VUS—even after enforcing all 16 ACMG/ClinGen mutual-exclusion rules. Across 7,484 active curations governed by those 75 RuleSets, 28 live 3-star curations trigger literal CSpec downgrades (including 4 strictly post-release curations in *GFAP* and *GAMT*).
2. **27.8% of `pointRules` invert `<=` to `>=` in Rule 4 (`Likely Benign`):** 15/54 published specifications—including *TP53* (`GN009`), two Glaucoma specs (`GN019`, `GN104`), and X-linked Inherited Retinal Disease (`GN165`, approved Dec 4, 2026)—encode `>=-6` AND `>=-2` (or `>=-1`). Scores `-6..-3` match zero rules under every evaluation semantics, and score `+10` matches both `Pathogenic` and `Likely Benign` under unordered set evaluation.
3. **`PP3 x PM1` evidence double-counting below Pejaver's 4-point ceiling:** Using functional-assay (`PS3`/`BS3`) proxy labels independent of `{PP3, BP4, PM2, PM1, PP2}` yields `kappa_1/kappa_0 = 0.328 [0.244, 0.454]` (`+1.52` Tavtigian points), persisting under within-gene stratified missense restriction across 32 matched genes (`0.452 [0.334, 0.714]`, `+1.09` pts), while 984/1,070 (92.0%) live `PP3 + PM1` curations sit at or below the 4-point cap.
4. **ClinVar reproducibility gap:** 1,741/51,210 (3.40%) pure structured-code submissions are unreproducible from their reported criterion lists under any standard variant of Richards 2015 or Tavtigian 2020 (200-sample parser audit: 100/100 unreproducible and 100/100 concordant clean distinct-base parses).

Note: ClinGen's production VCI runs `PathogenicityCalculator.js` (as an editable suggestion) rather than executing CSpec JSON directly, so these registry defects affect published specifications, downstream parsers, and upcoming point-based pipelines.

`cspec-lint` (zero-dependency Python CLI, MIT) audits any CSpec JSON and `--repair` applies `repairGe` (`==` -> `>=`) plus Rule 4 upper-bound repair, reducing syntactic defects to `0/90` and `0/54`. Everything is verified by `leanchecker` (exit 0) and an independent 77-check verifier (0 discrepancies).

Repo + Paper: https://github.com/hamiltoneyeinc/genomelogic | Zenodo DOI: https://doi.org/10.5281/zenodo.25349528
