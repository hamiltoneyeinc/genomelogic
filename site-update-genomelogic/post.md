---
title: "GenomeLogic: Formal Analysis and Structural Audit of NIH/ClinGen and ClinVar Variant Classification Specifications"
date: 2026-12-17
author: "Christopher Hamilton, O.D."
orcid: "0009-0007-5367-8615"
tags: ["clinical-genomics", "lean4", "formal-verification", "clingen", "clinvar", "ophthalmic-genetics"]
status: "staged"
---

We audited all 260 live RuleSets in the NIH/ClinGen Criteria Specification (CSpec) JSON registry (`cspec.genome.network`), ClinGen's Variant Curation Interface calculator (`PathogenicityCalculator.js`), all 14,305 active 3-star ClinGen eRepo curations, and all 6,907,064 ClinVar submissions (December 2026 pinned snapshots), backed by 32 machine-checked theorems in Lean 4.33.1 (`leanchecker` exit `0`) and an independent 77-check second-implementation verifier (`0` discrepancies).

## Headline Findings

- **19/23 templates (75/90 `mainRules` RuleSets, 83.3%) fail admissible monotonicity:** Adding valid pathogenic evidence downgrades Pathogenic or Likely Pathogenic sets to VUS even under all 16 ACMG/ClinGen mutual-exclusion rules, triggered by 28/7,484 governed active eRepo curations across 9/75 specifications (including 4 strictly post-release curations in *GFAP* and *GAMT*).
- **15/54 published `pointRules` RuleSets (27.8%) invert `<=` to `>=` in Rule 4 (`Likely Benign`):** Including *TP53* (`GN009`), two Glaucoma specifications (`GN019`, `GN104`), and X-linked Inherited Retinal Disease (`GN165`, approved December 4, 2026), creating an unclassified dead zone (`-6..-3` or `-6..-2`) under every evaluation semantics.
- **Within-gene stratified missense `PP3 x PM1` dependence (`0.452 [0.334, 0.714]`, `+1.09` pts across 32 matched genes):** Persists beneath Pejaver's 4-point ceiling, where `984/1,070` (`92.0%`) live `PP3 + PM1` curations sit at or below 4 points.
- **ClinVar structured-code reproducibility (`1,741 / 51,210`, `3.40%`):** Unreproducible from reported criterion lists under any standard Richards 2015 or Tavtigian 2020 variant, including `21/345` across a 39-gene ophthalmic Mendelian disease panel.

## Downloads (Backfill URLs After Owner Approval)

- Preprint PDF: `https://doi.org/10.5281/zenodo.25349528`
- GitHub Repository & `cspec-lint` CLI (MIT): `https://github.com/hamiltoneyeinc/genomelogic`
