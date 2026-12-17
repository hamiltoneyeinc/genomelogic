# Cover Letter — Target Journal: *Nature Medicine* / *American Journal of Human Genetics* / *Genetics in Medicine*

Dear Editors,

We submit for consideration our manuscript, *"Formal Analysis and Structural Audit of Clinical Variant Classification Specifications: Non-Monotonicity, Operator-Inversion Defects, and Proxy-Labelled Evidence Double-Counting in NIH/ClinGen and ClinVar"*, accompanied by a machine-checked Lean 4.33.1 theorem library (32 theorems), an independent 77-check verification suite (0 discrepancies), and the open-source `cspec-lint` JSON auditing and repair utility.

As clinical genomics scales automated germline interpretation and prepares for point-based ACMG/AMP specifications, machine-readable NIH/ClinGen Criteria Specification (CSpec) JSON files (`cspec.genome.network`) increasingly serve as normative specifications. Auditing all 260 live CSpec RuleSets (252 SVI documents), the pinned Variant Curation Interface calculator (`PathogenicityCalculator.js`), all 14,305 active 3-star ClinGen eRepo curations, and all 6,907,064 ClinVar submissions (December 15, 2026 release) reveals four concrete structural vulnerabilities:

1. **Template-Inherited Admissible Non-Monotonicity (`mainRules`):** Under schema partition semantics and 16 ACMG/ClinGen mutual-exclusion rules, 19 of 23 distinct templates (75/90 RuleSets, 83.3%) violate monotonicity when valid pathogenic evidence is added, triggered by 28 of 7,484 active 3-star curations governed by those specifications (across 9/75 panels, including 4 strictly post-release curations in *GFAP* and *GAMT*).
2. **Published Registry Operator-Inversion Defect (`pointRules`):** Exactly 15/54 (27.8%) published `pointRules` specifications—including *TP53* (`GN009`), two Glaucoma specifications (`GN019`, `GN104`), and the December 4, 2026 X-linked Inherited Retinal Disease specification (`GN165`)—invert `<=` to `>=` in Rule 4 (`Likely Benign`), creating an unclassified dead zone on scores `-6..-3` (or `-6..-2`) under every evaluation semantics and matching both `Likely Benign` and `Pathogenic` at scores `>= 10` under unordered set evaluation.
3. **Proxy-Labelled `PP3 x PM1` Double-Counting Beneath Pejaver's 4-Point Ceiling:** Excluding computational and hotspot criteria from proxy ground-truth labels yields `PP3 x PM1` inflation under functional-assay truth (`kappa_1/kappa_0 = 0.328 [0.244, 0.454]`, `+1.52` Tavtigian points), which persists under within-gene stratified missense restriction across 32 matched genes (`0.452 [0.334, 0.714]`, `+1.09` points), while 984/1,070 (92.0%) live `PP3 + PM1` curations sit at or below Pejaver's 4-point ceiling (`825` strictly below, `159` at 4 points).
4. **ClinVar Structured-Code Reproducibility Gap:** Among 51,210 pure structured-code ClinVar submissions, 11,024 (21.53%) change tier between Richards 2015 and Tavtigian 2020 and 1,741 (3.40%; 100/100 unreproducible and 100/100 concordant clean distinct-base parses in a 200-sample audit) are unreproducible from their reported criterion lists, including 21/345 across a 39-gene ophthalmic Mendelian disease panel.

All empirical analyses use exclusively de-identified public registries (zero patient PHI) and are accompanied by `cspec-lint`, whose `repairGe` and Rule 4 patches eliminate syntactic non-monotonicity and interval inversions (`0/90` and `0/54`). We confirm that this manuscript is original, has not been published elsewhere, and has no competing financial interests.

An open preprint archive and full Lean 4 / code reproducibility package are available on Zenodo (https://doi.org/10.5281/zenodo.25349528) and GitHub (https://github.com/hamiltoneyeinc/genomelogic).

Sincerely,

Christopher Hamilton, O.D.
Independent Clinical Researcher (ORCID `0009-0007-5367-8615`)
`christopherhamiltonresearch@gmail.com`
