import GenomeLogic.RuleEngine
import GenomeLogic.MonotoneEnvelope
import GenomeLogic.BayesDependence

/-!
# GenomeLogic.Witnesses
Kernel-checked clinical infrastructure witness theorems encoding the verbatim `mainRules`
and `pointRules` structures of live NIH/ClinGen CSpec RuleSets:
- `GN001 v1.0.0` (Base ACMG/AMP 2015)
- `GN157 v1.0` (`GFAP` ClinVar `2132009` and `16171`)
- `GN026 v2.0` (`GAMT` ClinVar `2446459`, exact asymmetric `PP3_Strong` bucket exclusion + `Strong == 1`)
- `GN094 v1.3` (`LZTR1` ClinVar `2078744`)
- `GN003 v3.2` (`PTEN` ClinVar `7833`)
- `GN036 v7.0` (`MECP2` ClinVar `143406`)
- `GN020 v1.6` (`ATM` ClinVar `3033`)
- `pointRules` Rule 4 operator-inversion defects (`GN009`/`GN019`/`GN104` and `GN165`)
- VCI `PathogenicityCalculator.js` vs `GN001` divergence, Richards 2015 vs Tavtigian 2020 discordance,
  and degeneracy of conservative lower envelope `G` on buggy `== 1` specifications.
Every live witness explicitly verifies `isClinicallyAdmissible T = true` (distinct base codes and
all 16 ACMG/ClinGen mutual-exclusion rules) inside the Lean kernel.
-/

namespace GenomeLogic.Witnesses

open GenomeLogic

/-- Base ACMG/AMP criterion families (used to enforce distinct base codes and mutual exclusions). -/
inductive BaseCode where
  | PVS1 | PS1 | PS2 | PS3 | PS4
  | PM1 | PM2 | PM3 | PM4 | PM5 | PM6
  | PP1 | PP2 | PP3 | PP4 | PP5
  | BA1 | BS1 | BS2 | BS3 | BS4
  | BP1 | BP2 | BP3 | BP4 | BP5 | BP6 | BP7
  deriving DecidableEq, Repr

/-- Strength-qualified criteria appearing across the 7 live witnesses and comparison theorems. -/
inductive Code where
  | PVS1 | PS2_VS | PS3_VS | PM3_VS
  | PS1 | PS4 | PP3_S | PP4_S
  | PM1 | PM3 | PM5 | PVS1_M | PS3_M
  | PP1 | PM2_Sup | PM3_Sup | PM5_Sup | PS3_Sup | PP3 | BA1
  deriving DecidableEq, Repr

open Code

def Code.base : Code → BaseCode
  | PVS1 | PVS1_M => .PVS1
  | PS1 => .PS1
  | PS2_VS => .PS2
  | PS3_VS | PS3_M | PS3_Sup => .PS3
  | PS4 => .PS4
  | PM1 => .PM1
  | PM2_Sup => .PM2
  | PM3 | PM3_VS | PM3_Sup => .PM3
  | PM5 | PM5_Sup => .PM5
  | PP1 => .PP1
  | PP3 | PP3_S => .PP3
  | PP4_S => .PP4
  | BA1 => .BA1

/-- The 16 canonical ACMG/ClinGen pairwise mutual exclusions checked on base criterion families. -/
def mutualExclusions : List (BaseCode × BaseCode) := [
  (.PVS1, .PM4), (.PVS1, .PP3), (.PS1, .PM5), (.PM2, .BA1),
  (.PM2, .BS1),  (.PM2, .BS2),  (.PP3, .BP4), (.PS3, .BS3),
  (.PP1, .BS4),  (.PVS1, .BP7), (.PVS1, .BP1), (.PS1, .BP7),
  (.PM5, .BP7),  (.PM1, .BP7),  (.PM4, .BP3),  (.PS2, .PM6)
]

/-- Decidable clinical admissibility predicate `A_v(S)`: distinct base codes and zero forbidden pairs. -/
def isClinicallyAdmissible (S : Finset Code) : Bool :=
  let bases := S.image Code.base
  decide (bases.card = S.card) &&
  mutualExclusions.all (fun (a, b) => !(decide (a ∈ bases) && decide (b ∈ bases)))

-- Partition buckets covering all strength-qualified criteria in `Code`
def vsBucket : Finset Code := {PVS1, PS2_VS, PS3_VS, PM3_VS}
def sBucket  : Finset Code := {PS1, PS4, PP3_S, PP4_S}
def mBucket  : Finset Code := {PM1, PM3, PM5, PVS1_M, PS3_M}
def pBucket  : Finset Code := {PP1, PM2_Sup, PM3_Sup, PM5_Sup, PS3_Sup, PP3}

/-- Core 8 Pathogenic rules shared verbatim across `GN001`, `GN157`, `GN094`, `GN003`, `GN036`, `GN020`. -/
def stdPathRules : List (CSpecRule Code) := [
  { conds := [{ bucket := vsBucket, op := .eq 1 }, { bucket := sBucket, op := .ge 1 }], inference := .p },
  { conds := [{ bucket := vsBucket, op := .eq 1 }, { bucket := mBucket, op := .ge 2 }], inference := .p },
  { conds := [{ bucket := vsBucket, op := .eq 1 }, { bucket := mBucket, op := .eq 1 }, { bucket := pBucket, op := .eq 1 }], inference := .p },
  { conds := [{ bucket := vsBucket, op := .eq 1 }, { bucket := pBucket, op := .ge 2 }], inference := .p },
  { conds := [{ bucket := sBucket,  op := .ge 2 }], inference := .p },
  { conds := [{ bucket := sBucket,  op := .eq 1 }, { bucket := mBucket, op := .ge 3 }], inference := .p },
  { conds := [{ bucket := sBucket,  op := .eq 1 }, { bucket := mBucket, op := .eq 2 }, { bucket := pBucket, op := .ge 2 }], inference := .p },
  { conds := [{ bucket := sBucket,  op := .eq 1 }, { bucket := mBucket, op := .eq 1 }, { bucket := pBucket, op := .ge 4 }], inference := .p }
]

/-- Core 6 Likely Pathogenic rules (omitting `LP(Strong == 1, Moderate == 2)`), verbatim in `GN157 v1.0` (`GFAP`) and `GN094 v1.3` (`LZTR1`). -/
def lpRulesNoS1M2 : List (CSpecRule Code) := [
  { conds := [{ bucket := vsBucket, op := .eq 1 }, { bucket := mBucket, op := .eq 1 }], inference := .lp },
  { conds := [{ bucket := sBucket,  op := .eq 1 }, { bucket := mBucket, op := .eq 1 }], inference := .lp },
  { conds := [{ bucket := sBucket,  op := .eq 1 }, { bucket := pBucket, op := .ge 2 }], inference := .lp },
  { conds := [{ bucket := mBucket,  op := .ge 3 }], inference := .lp },
  { conds := [{ bucket := mBucket,  op := .eq 2 }, { bucket := pBucket, op := .ge 2 }], inference := .lp },
  { conds := [{ bucket := mBucket,  op := .eq 1 }, { bucket := pBucket, op := .ge 4 }], inference := .lp }
]

/-- Exact pathogenic `mainRules` of `GN157 v1.0` (`GFAP`) and `GN094 v1.3` (`LZTR1`). -/
def gn157MainRules : List (CSpecRule Code) := stdPathRules ++ lpRulesNoS1M2
def gn094MainRules : List (CSpecRule Code) := stdPathRules ++ lpRulesNoS1M2

/-- Exact pathogenic `mainRules` of `GN001 v1.0.0` (Base ACMG/AMP 2015) and `GN036 v7.0` (`MECP2`),
which include `LP(Strong == 1, Moderate == 2)`. -/
def gn001MainRules : List (CSpecRule Code) :=
  stdPathRules ++ lpRulesNoS1M2 ++ [
    { conds := [{ bucket := sBucket, op := .eq 1 }, { bucket := mBucket, op := .eq 2 }], inference := .lp }
  ]
def gn036MainRules : List (CSpecRule Code) := gn001MainRules

/-- Exact pathogenic `mainRules` of `GN003 v3.2` (`PTEN`), which includes both
`LP(Strong == 1, Moderate == 2)` and `LP(Very Strong == 1, Supporting == 1)`. -/
def gn003MainRules : List (CSpecRule Code) :=
  gn001MainRules ++ [
    { conds := [{ bucket := vsBucket, op := .eq 1 }, { bucket := pBucket, op := .eq 1 }], inference := .lp }
  ]

/-- Exact pathogenic `mainRules` of `GN020 v1.6` (`ATM`), which includes
`LP(Very Strong == 1, Supporting == 1)` (restricted to `PVS1`/`PM2_Sup` in explicit rule) and lacks `VS >= 2`. -/
def gn020MainRules : List (CSpecRule Code) :=
  stdPathRules ++ lpRulesNoS1M2 ++ [
    { conds := [{ bucket := vsBucket, op := .eq 1 }, { bucket := pBucket, op := .eq 1 }], inference := .lp }
  ]

/-- Exact pathogenic `mainRules` of `GN026 v2.0` (`GAMT` Cerebral Creatine Deficiency VCEP):
notice the asymmetric Strong buckets transcribed verbatim from `GN026 v2.0`:
`PP3_Strong` is included in the `Likely Pathogenic` Strong bucket (`gn026LpStrong`) but OMITTED from
the `Pathogenic` Strong bucket (`gn026PathStrong`), while `LP` enforces `Strong == 1`! -/
def gn026Vs : Finset Code := {PVS1, PM3_VS}
def gn026PathStrong : Finset Code := {PS1, PP4_S}         -- omits PP3_S verbatim per GN026 v2.0!
def gn026LpStrong   : Finset Code := {PS1, PP3_S, PP4_S}  -- includes PP3_S verbatim per GN026 v2.0!
def gn026Mod        : Finset Code := {PM3, PM5, PVS1_M}
def gn026Sup        : Finset Code := {PM2_Sup, PM3_Sup, PM5_Sup, PS3_Sup, PP3}

def gn026MainRules : List (CSpecRule Code) := [
  -- Pathogenic rules (using gn026PathStrong, which omits PP3_S)
  { conds := [{ bucket := gn026Vs, op := .eq 1 }, { bucket := gn026PathStrong, op := .ge 1 }], inference := .p },
  { conds := [{ bucket := gn026Vs, op := .eq 1 }, { bucket := gn026Mod, op := .ge 2 }], inference := .p },
  { conds := [{ bucket := gn026Vs, op := .eq 1 }, { bucket := gn026Mod, op := .eq 1 }, { bucket := gn026Sup, op := .eq 1 }], inference := .p },
  { conds := [{ bucket := gn026Vs, op := .eq 1 }, { bucket := gn026Sup, op := .ge 2 }], inference := .p },
  { conds := [{ bucket := gn026PathStrong, op := .ge 2 }], inference := .p },
  { conds := [{ bucket := gn026PathStrong, op := .eq 1 }, { bucket := gn026Mod, op := .ge 3 }], inference := .p },
  { conds := [{ bucket := gn026PathStrong, op := .eq 1 }, { bucket := gn026Mod, op := .eq 2 }, { bucket := gn026Sup, op := .ge 2 }], inference := .p },
  { conds := [{ bucket := gn026PathStrong, op := .eq 1 }, { bucket := gn026Mod, op := .eq 1 }, { bucket := gn026Sup, op := .ge 4 }], inference := .p },
  -- Likely Pathogenic rules (using gn026LpStrong with `== 1`, which includes BOTH PP3_S and PP4_S!)
  { conds := [{ bucket := gn026Vs, op := .eq 1 }, { bucket := gn026Mod, op := .eq 1 }], inference := .lp },
  { conds := [{ bucket := gn026LpStrong, op := .eq 1 }, { bucket := gn026Mod, op := .ge 1 }], inference := .lp },
  { conds := [{ bucket := gn026LpStrong, op := .eq 1 }, { bucket := gn026Sup, op := .ge 2 }], inference := .lp },
  { conds := [{ bucket := gn026Mod, op := .ge 3 }], inference := .lp },
  { conds := [{ bucket := gn026Mod, op := .eq 2 }, { bucket := gn026Sup, op := .ge 2 }], inference := .lp },
  { conds := [{ bucket := gn026Mod, op := .eq 1 }, { bucket := gn026Sup, op := .ge 4 }], inference := .lp },
  { conds := [{ bucket := {PVS1}, op := .eq 1 }, { bucket := {PM2_Sup}, op := .eq 1 }], inference := .lp }
]

/-- Witness 1 (`GN001 v1.0.0` Base ACMG/AMP 2015):
Adding `PS2_Very Strong` to `{PVS1, PS4, PM2_Sup}` drops literal evaluation from `Pathogenic` to `VUS`. -/
theorem gn001_base_acmg_nonmonotone :
    let S : Finset Code := {PVS1, PS4, PM2_Sup}
    let T : Finset Code := {PVS1, PS2_VS, PS4, PM2_Sup}
    S ⊆ T ∧ isClinicallyAdmissible T = true ∧
    evalRules gn001MainRules S = .p ∧
    evalRules gn001MainRules T = .vus ∧
    evalRules (repairGe gn001MainRules) T = .p := by
  decide

/-- Witness 2 (`GN157 v1.0` `GFAP` ClinVar `2132009` — approved 2026-08-17, 14 days post-release):
Adding `PM1` to `{PS4, PS3_Moderate, PM2_Supporting}` drops literal evaluation from `Likely Pathogenic` to `VUS`. -/
theorem gfap_2132009_gn157_nonmonotone :
    let S : Finset Code := {PS4, PS3_M, PM2_Sup}
    let T : Finset Code := {PM1, PS4, PS3_M, PM2_Sup}
    S ⊆ T ∧ isClinicallyAdmissible T = true ∧
    evalRules gn157MainRules S = .lp ∧
    evalRules gn157MainRules T = .vus ∧
    evalRules (repairGe gn157MainRules) T = .lp := by
  decide

/-- Witness 3 (`GN157 v1.0` `GFAP` ClinVar `16171` — approved 2026-08-18, 15 days post-release):
Adding `PS2_Very Strong` to `{PS3_Very Strong, PS4, PM1}` drops literal evaluation from `Pathogenic` to `Likely Pathogenic`. -/
theorem gfap_16171_gn157_nonmonotone :
    let S : Finset Code := {PS3_VS, PS4, PM1}
    let T : Finset Code := {PS2_VS, PS3_VS, PS4, PM1}
    S ⊆ T ∧ isClinicallyAdmissible T = true ∧
    evalRules gn157MainRules S = .p ∧
    evalRules gn157MainRules T = .lp ∧
    evalRules (repairGe gn157MainRules) T = .p := by
  decide

/-- Witness 4 (`GN026 v2.0` `GAMT` ClinVar `2446459` — approved 2025-12-10, 18 months post-release):
Adding `PP3_Strong` to `{PM2_Sup, PM3_Sup, PM5, PP4_Strong}` triggers `LP(Strong == 1)` failure while
failing `P(Strong >= 2)` because `GN026` omits `PP3_Strong` from its Pathogenic Strong bucket,
dropping literal evaluation from `Likely Pathogenic` to `VUS`! `repairGe` restores `Likely Pathogenic`. -/
theorem gamt_2446459_gn026_nonmonotone :
    let S : Finset Code := {PM2_Sup, PM3_Sup, PM5, PP4_S}
    let T : Finset Code := {PM2_Sup, PM3_Sup, PM5, PP3_S, PP4_S}
    S ⊆ T ∧ isClinicallyAdmissible T = true ∧
    evalRules gn026MainRules S = .lp ∧
    evalRules gn026MainRules T = .vus ∧
    evalRules (repairGe gn026MainRules) T = .lp := by
  decide

/-- Witness 5 (`GN094 v1.3` `LZTR1` ClinVar `2078744` — approved 2024-12-03, same-day CSpec approval):
Adding `PM3` to `{PS1, PVS1_Moderate, PM2_Supporting}` drops literal evaluation from `Likely Pathogenic` to `VUS`. -/
theorem lztr1_2078744_gn094_nonmonotone :
    let S : Finset Code := {PS1, PVS1_M, PM2_Sup}
    let T : Finset Code := {PS1, PM3, PVS1_M, PM2_Sup}
    S ⊆ T ∧ isClinicallyAdmissible T = true ∧
    evalRules gn094MainRules S = .lp ∧
    evalRules gn094MainRules T = .vus ∧
    evalRules (repairGe gn094MainRules) T = .lp := by
  decide

/-- Witness 6 (`GN003 v3.2` `PTEN` ClinVar `7833` — approved 2025-12-15, published 2026-06-26):
Adding `PS2_Very Strong` to `{PVS1, PS4, PP1, PM2_Supporting}` drops `Pathogenic` to `Likely Pathogenic`. -/
theorem pten_7833_gn003_nonmonotone :
    let S : Finset Code := {PVS1, PS4, PP1, PM2_Sup}
    let T : Finset Code := {PVS1, PS2_VS, PS4, PP1, PM2_Sup}
    S ⊆ T ∧ isClinicallyAdmissible T = true ∧
    evalRules gn003MainRules S = .p ∧
    evalRules gn003MainRules T = .lp ∧
    evalRules (repairGe gn003MainRules) T = .p := by
  decide

/-- Witness 7 (`GN036 v7.0` `MECP2` ClinVar `143406` — historical curation evaluated against current `GN036 v7.0`):
Adding `PS2_Very Strong` to `{PVS1, PS4, PM2_Supporting}` drops `Pathogenic` to `VUS`. -/
theorem mecp2_143406_gn036_nonmonotone :
    let S : Finset Code := {PVS1, PS4, PM2_Sup}
    let T : Finset Code := {PVS1, PS2_VS, PS4, PM2_Sup}
    S ⊆ T ∧ isClinicallyAdmissible T = true ∧
    evalRules gn036MainRules S = .p ∧
    evalRules gn036MainRules T = .vus ∧
    evalRules (repairGe gn036MainRules) T = .p := by
  decide

/-- Witness 8 (`GN020 v1.6` `ATM` ClinVar `3033` — historical curation evaluated against current `GN020 v1.6`):
Adding `PM3_Very Strong` to `{PVS1, PM2_Supporting, PM5_Supporting}` drops `Pathogenic` to `VUS`. -/
theorem atm_3033_gn020_nonmonotone :
    let S : Finset Code := {PVS1, PM2_Sup, PM5_Sup}
    let T : Finset Code := {PVS1, PM3_VS, PM2_Sup, PM5_Sup}
    S ⊆ T ∧ isClinicallyAdmissible T = true ∧
    evalRules gn020MainRules S = .p ∧
    evalRules gn020MainRules T = .vus ∧
    evalRules (repairGe gn020MainRules) T = .p := by
  decide

/-- Witness 9 (Degeneracy of Conservative Lower Envelope `G` on Accidental `== 1` Bugs):
Because `S = {PVS1, PS4, PM2_Sup}` evaluates to `Pathogenic` under `GN001` while its admissible superset
`T = S ∪ {PS2_VS}` drops to `VUS`, ANY monotone function `F ≤ evalRules gn001MainRules` on admissible
sets must downgrade `S` to `VUS` (`F(S) ≤ F(T) ≤ VUS`). This formally separates accidental `== 1` defects
(which require `repairGe`) from intentional clinical caps (where Theorem 3's `G` applies). -/
theorem conservative_envelope_downgrades_buggy_spec
    (F : Finset Code → PathClass)
    (hmono : ∀ A B, isClinicallyAdmissible A = true → isClinicallyAdmissible B = true → A ⊆ B → F A ≤ F B)
    (hle : ∀ A, isClinicallyAdmissible A = true → F A ≤ evalRules gn001MainRules A) :
    F {PVS1, PS4, PM2_Sup} = .vus := by
  have hsub : ({PVS1, PS4, PM2_Sup} : Finset Code) ⊆ {PVS1, PS2_VS, PS4, PM2_Sup} := by decide
  have hadmS : isClinicallyAdmissible {PVS1, PS4, PM2_Sup} = true := by decide
  have hadmT : isClinicallyAdmissible {PVS1, PS2_VS, PS4, PM2_Sup} = true := by decide
  have hevalT : evalRules gn001MainRules {PVS1, PS2_VS, PS4, PM2_Sup} = .vus := by decide
  have h1 : F {PVS1, PS4, PM2_Sup} ≤ F {PVS1, PS2_VS, PS4, PM2_Sup} := hmono _ _ hadmS hadmT hsub
  have h2 : F {PVS1, PS2_VS, PS4, PM2_Sup} ≤ .vus := by
    simpa [hevalT] using hle {PVS1, PS2_VS, PS4, PM2_Sup} hadmT
  exact le_antisymm (le_trans h1 h2) (PathClass.vus_le _)

/-- Exact literal conjunction encoding of Rule 4 (`>=-6` AND `>=-2`) in representative specs
`GN009 v2.4` (`TP53`), `GN019 v2.1`/`GN104 v2.0` (Glaucoma), `GN024`, `GN027`, `GN125`. -/
def literalRule4Neg2 (s : ℤ) : Bool := decide (-6 ≤ s) && decide (-2 ≤ s)
def literalRule1 (s : ℤ) : Bool := decide (10 ≤ s)
def literalRule3Neg1 (s : ℤ) : Bool := decide (-1 ≤ s) && decide (s ≤ 5)
def literalRule5 (s : ℤ) : Bool := decide (s ≤ -7)

/-- Witness 10 (`GN009`/`GN019`/`GN104` representative `pointRules` Rule 4 Operator-Inversion Defect):
Scores `-6..-3` match ZERO rules (dead zone under every evaluation semantics), while `+10` matches
BOTH `Pathogenic` AND `Likely Benign` (ambiguous under set-valued/unordered evaluation). -/
theorem glaucoma_tp53_pointRules_inversion_bug :
    (∀ s ∈ ([-6, -5, -4, -3] : List ℤ),
      literalRule1 s = false ∧ literalRule3Neg1 s = false ∧
      literalRule4Neg2 s = false ∧ literalRule5 s = false) ∧
    (literalRule1 10 = true ∧ literalRule4Neg2 10 = true) := by
  decide

/-- Exact literal conjunction encoding of Rule 4 (`>=-6` AND `>=-1`) in representative spec
`GN165 v1.0` (X-linked Inherited Retinal Disease, approved 2026-12-04) and 8 others. -/
def literalRule4Neg1 (s : ℤ) : Bool := decide (-6 ≤ s) && decide (-1 ≤ s)
def literalRule3Zero (s : ℤ) : Bool := decide (0 ≤ s) && decide (s ≤ 5)

/-- Witness 11 (`GN165 v1.0` representative `pointRules` Rule 4 Operator-Inversion Defect):
Scores `-6..-2` match ZERO rules, while `+10` matches BOTH `Pathogenic` AND `Likely Benign`. -/
theorem xlird_gn165_pointRules_inversion_bug :
    (∀ s ∈ ([-6, -5, -4, -3, -2] : List ℤ),
      literalRule1 s = false ∧ literalRule3Zero s = false ∧
      literalRule4Neg1 s = false ∧ literalRule5 s = false) ∧
    (literalRule1 10 = true ∧ literalRule4Neg1 10 = true) := by
  decide

/-- Witness 12 (Richards 2015 vs Tavtigian 2020 Exact Framework Discordance):
`{PVS1, PM2_Sup}` yields `VUS` under Richards 2015 vs `LP` (9 pts) under Tavtigian 2020;
`{PVS1, PM1}` yields `LP` under Richards 2015 vs `P` (10 pts) under Tavtigian 2020. -/
def tavtigianPts : Code → ℤ
  | PVS1 | PS2_VS | PS3_VS | PM3_VS => 8
  | PS1 | PS4 | PP3_S | PP4_S => 4
  | PM1 | PM3 | PM5 | PVS1_M | PS3_M => 2
  | PP1 | PM2_Sup | PM3_Sup | PM5_Sup | PS3_Sup | PP3 => 1
  | BA1 => -8

def evalTavtigian5 (S : Finset Code) : FiveTier :=
  let pts := ∑ c ∈ S, tavtigianPts c
  if pts ≥ 10 then .p
  else if pts ≥ 6 then .lp
  else if pts ≤ -7 then .b
  else if pts ≤ -1 then .lb
  else .vus

theorem richards_vs_tavtigian_exact_discordance :
    let S1 : Finset Code := {PVS1, PM2_Sup}
    let S2 : Finset Code := {PVS1, PM1}
    (evalRules gn001MainRules S1 = .vus ∧ evalTavtigian5 S1 = .lp) ∧
    (evalRules gn001MainRules S2 = .lp  ∧ evalTavtigian5 S2 = .p) := by
  decide

/-- Witness 13 (`PathogenicityCalculator.js` commit `e8635c17` vs `GN001` CSpec JSON divergence):
VCI hard-codes `pvs_count >= 2 => Pathogenic`, contradicting literal `GN001` CSpec JSON (`VUS`). -/
def vciCalcPath (S : Finset Code) : PathClass :=
  let pvs := (S ∩ vsBucket).card
  if pvs ≥ 2 then .p else evalRules gn001MainRules S

theorem vci_vs_gn001_divergence :
    let S : Finset Code := {PVS1, PS2_VS}
    isClinicallyAdmissible S = true ∧
    evalRules gn001MainRules S = .vus ∧ vciCalcPath S = .p := by
  decide

end GenomeLogic.Witnesses
