# X / Twitter Thread Draft — GenomeLogic (STAGED DRAFT ONLY — DO NOT AUTO-POST)

**Attach to Tweet 1:** `figures/visual_proof_card.png`
**Recommended window:** `09:00–11:00 ET` (Tuesday–Thursday)

---

**Tweet 1/6**
We audited all 260 live NIH/ClinGen CSpec RuleSets, 14,305 3-star eRepo curations, and 6.9M ClinVar submissions—and formalized the rule semantics in Lean 4.33.1.

Two headline bugs in published clinical genetics JSON:
• 75/90 `mainRules` (83.3%, 19/23 templates) fail monotonicity
• 15/54 `pointRules` (27.8%) invert `<=` to `>=` in Rule 4

[Attach figures/visual_proof_card.png]

**Tweet 2/6**
Look at `pointRules` Rule 4 (`Likely Benign`) in 15 published specs—including TP53 (`GN009`), two Glaucoma specs (`GN019`, `GN104`), and X-linked Inherited Retinal Disease (`GN165`, approved Dec 4, 2026):

It encodes `>=-6` AND `>=-2` (or `>=-1`) instead of `<=`.
• Scores `-6..-3` match ZERO rules under every semantics.
• Score `+10` matches BOTH `Pathogenic` and `Likely Benign` under unordered evaluation.

**Tweet 3/6**
In `mainRules`, exact-equality operators (`1,721` `==1`, `229` `==2`, `6` `==3`) mean adding valid pathogenic evidence can drop a variant from Pathogenic or Likely Pathogenic to VUS—even after enforcing all 16 ACMG/ClinGen mutual exclusions.

28 live 3-star eRepo curations trigger this on current CSpec JSON, including 4 strictly post-release curations in *GFAP* (Aug 2026) and *GAMT* (Dec 2025).

**Tweet 4/6**
We also measured `PP3 x PM1` evidence double-counting using proxy labels independent of `{PP3, BP4, PM2, PM1, PP2}`.

Under `PS3`/`BS3` functional labels: `kappa_1/kappa_0 = 0.328 [0.244, 0.454]` (`+1.52` pts).
Stratifying *within genes* on missense variants (32 matched genes): `0.452 [0.334, 0.714]` (`+1.09` pts).
Yet 984/1,070 (92.0%) live `PP3+PM1` curations sit at or below Pejaver's 4-point cap!

**Tweet 5/6**
Across 51,210 pure structured-code ClinVar submissions (out of 6.9M SCVs):
• 11,024 (21.53%) change tier between Richards 2015 and Tavtigian 2020
• 1,741 (3.40%) are unreproducible from their reported criterion lists (200-sample parser audit: 100/100 + 100/100 clean parses), including 21/345 across a 39-gene ophthalmic Mendelian disease panel.

**Tweet 6/6**
We formalized 32 theorems in Lean 4.33.1 (`leanchecker` exit 0), reproduced all 77 checks in an independent second implementation (0 discrepancies), and released `cspec-lint` (MIT), whose `--repair` flag eliminates all syntactic defects (`0/90` and `0/54`).

Paper + Lean 4 proofs + CLI: https://github.com/hamiltoneyeinc/genomelogic | DOI: https://doi.org/10.5281/zenodo.25349528
