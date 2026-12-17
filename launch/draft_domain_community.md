# Domain Community Draft — Lean Zulip / ClinGen SVI Working Group (STAGED DRAFT ONLY)

**Subject:** GenomeLogic: Lean 4.33.1 formal analysis (32 theorems) + zero-dependency linter for NIH/ClinGen CSpec JSON specifications

Hi everyone,

Sharing a staged preprint and open-source Lean 4.33.1 + Python audit (`GenomeLogic` / `cspec-lint`) examining the formal semantics of all 260 live RuleSets in the NIH/ClinGen CSpec JSON registry (`cspec.genome.network`), `PathogenicityCalculator.js`, 14,305 active 3-star ClinGen eRepo curations, and 6,907,064 ClinVar submissions (December 2026 pinned snapshots):

- **Lean 4.33.1 library (32 theorems, zero `sorry`, standard axioms only, `leanchecker` exit `0`):**
  - `evalRules_mono_of_allGe`, `repairGe_mono`, `evalRules_le_repairGe` (monotonicity of `>=`-only CSpec `mainRules`)
  - `evalAdditivePoints_mono`, `evalSignedPoints_mono_nonneg_added`, `orderedIntervalPartition_mono`, `orderedIntervalPartition_no_overlap` (signed five-tier point rules and complete ordered interval partitions)
  - `conservativeEnvelope_*`, `upperClosure_can_exceed_L`, `conservative_envelope_downgrades_buggy_spec` (exact dichotomy separating upward syntactic repair `repairGe` for accidental `==1` omissions from the conservative lower envelope `G` for intentional clinical caps)
  - `bayes_factor_dependence_exact`, `naive_overstates_iff`, `naive_exact_iff`, `pp3_pm1_lp_threshold_collapse`, `correlated_bayes_nonmonotone_of_strong_dependence` (exact class-conditional Bayes-factor identity `LR_AB = LR_A * LR_B * (kappa_1/kappa_0)`)
  - Individual verbatim Lean 4 witnesses (with kernel-checked 16-rule `isClinicallyAdmissible`) for `GN001`, `GFAP` (`GN157 v1.0`), `GAMT` (`GN026 v2.0`), `LZTR1` (`GN094 v1.3`), `PTEN` (`GN003 v3.2`), `MECP2` (`GN036 v7.0`), `ATM` (`GN020 v1.6`), and representative `pointRules` operator-inversion specs (`GN009`/`GN019`/`GN104` and `GN165`).
- **Key empirical findings (independently verified across 77 checks, 0 discrepancies):**
  - **19/23 templates (75/90 `mainRules` RuleSets, 83.3%)** fail admissible monotonicity; 28/7,484 governed eRepo curations (9/75 panels; 4 strictly post-approval) trigger literal CSpec downgrades.
  - **15/54 `pointRules` RuleSets (27.8%)** invert `<=` to `>=` in Rule 4 (`Likely Benign`), including *TP53* (`GN009`), Glaucoma (`GN019`, `GN104`), and X-linked IRD (`GN165`, approved Dec 4, 2026), creating an unclassified dead zone (`-6..-3` or `-6..-2`) under every evaluation semantics.
  - **Within-gene stratified missense `PP3 x PM1` dependence (32 matched genes):** `kappa_1/kappa_0 = 0.452 [0.334, 0.714]` (`+1.09` pts), while `984/1,070` (`92.0%`) live `PP3 + PM1` curations sit at or below Pejaver's 4-point ceiling.
  - **`cspec-lint --repair`** fixes all syntactic defects (`0/90` and `0/54`).

Paper + Lean 4 source + `cspec-lint`: https://github.com/hamiltoneyeinc/genomelogic | Zenodo DOI: https://doi.org/10.5281/zenodo.25349528
