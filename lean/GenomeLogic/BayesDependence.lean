import Mathlib.Data.Real.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith

/-!
# GenomeLogic.BayesDependence
Exact class-conditional likelihood-ratio dependence identity (`LR_AB = LR_A * LR_B * (κ₁ / κ₀)`),
exact overstatement criterion (`κ₁ < κ₀`), and posterior-odds collapse bounds over `ℝ`.
-/

namespace GenomeLogic

section BayesDependence

variable (pA1 pB1 pAB1 pA0 pB0 pAB0 : ℝ)

/-- Exact likelihood ratio for a single criterion `A`. -/
noncomputable def lrSingle (p1 p0 : ℝ) : ℝ := p1 / p0

/-- Class-conditional dependence factor `κ_d = P(A, B | D = d) / (P(A | D = d) * P(B | D = d))`. -/
noncomputable def kappa (pAB pA pB : ℝ) : ℝ := pAB / (pA * pB)

/-- Theorem 5a (Exact Class-Conditional Bayes-Factor Factorization):
`LR_{AB} = LR_A * LR_B * (κ₁ / κ₀)` for any positive class-conditional probabilities. -/
theorem bayes_factor_dependence_exact
    (hA1 : 0 < pA1) (hB1 : 0 < pB1)
    (hA0 : 0 < pA0) (hB0 : 0 < pB0) (hAB0 : 0 < pAB0) :
    lrSingle pAB1 pAB0 =
      lrSingle pA1 pA0 * lrSingle pB1 pB0 *
        (kappa pAB1 pA1 pB1 / kappa pAB0 pA0 pB0) := by
  unfold lrSingle kappa
  have hA1' : pA1 ≠ 0 := ne_of_gt hA1
  have hB1' : pB1 ≠ 0 := ne_of_gt hB1
  have hA0' : pA0 ≠ 0 := ne_of_gt hA0
  have hB0' : pB0 ≠ 0 := ne_of_gt hB0
  have hAB0' : pAB0 ≠ 0 := ne_of_gt hAB0
  field_simp

/-- Theorem 5b (Exact Inflation Criterion):
Naive multiplication `LR_A * LR_B` strictly overstates pathogenic evidence (`LR_{AB} < LR_A * LR_B`)
if and only if `κ₁ < κ₀`. Positive dependence alone (`κ₁ > 1`) does not determine bias direction. -/
theorem naive_overstates_iff
    (hA1 : 0 < pA1) (hB1 : 0 < pB1)
    (hA0 : 0 < pA0) (hB0 : 0 < pB0) (hAB0 : 0 < pAB0) :
    lrSingle pAB1 pAB0 < lrSingle pA1 pA0 * lrSingle pB1 pB0 ↔
      kappa pAB1 pA1 pB1 < kappa pAB0 pA0 pB0 := by
  rw [bayes_factor_dependence_exact pA1 pB1 pAB1 pA0 pB0 pAB0 hA1 hB1 hA0 hB0 hAB0]
  have hLRpos : 0 < lrSingle pA1 pA0 * lrSingle pB1 pB0 := by
    unfold lrSingle; positivity
  have hk0pos : 0 < kappa pAB0 pA0 pB0 := by
    unfold kappa; positivity
  constructor
  · intro h
    have hlt1 : kappa pAB1 pA1 pB1 / kappa pAB0 pA0 pB0 < 1 := by
      nlinarith
    exact (div_lt_one hk0pos).mp hlt1
  · intro h
    have hlt1 : kappa pAB1 pA1 pB1 / kappa pAB0 pA0 pB0 < 1 :=
      (div_lt_one hk0pos).mpr h
    nlinarith

/-- Theorem 5c (Exact Cancellation Criterion):
Naive multiplication is exact if and only if `κ₁ = κ₀` (even when `κ₁ = κ₀ ≠ 1`). -/
theorem naive_exact_iff
    (hA1 : 0 < pA1) (hB1 : 0 < pB1)
    (hA0 : 0 < pA0) (hB0 : 0 < pB0) (hAB0 : 0 < pAB0) :
    lrSingle pAB1 pAB0 = lrSingle pA1 pA0 * lrSingle pB1 pB0 ↔
      kappa pAB1 pA1 pB1 = kappa pAB0 pA0 pB0 := by
  rw [bayes_factor_dependence_exact pA1 pB1 pAB1 pA0 pB0 pAB0 hA1 hB1 hA0 hB0 hAB0]
  have hLRpos : 0 < lrSingle pA1 pA0 * lrSingle pB1 pB0 := by
    unfold lrSingle; positivity
  have hk0pos : 0 < kappa pAB0 pA0 pB0 := by
    unfold kappa; positivity
  constructor
  · intro h
    have heq1 : kappa pAB1 pA1 pB1 / kappa pAB0 pA0 pB0 = 1 :=
      mul_left_cancel₀ (ne_of_gt hLRpos) (by simpa [mul_one] using h)
    exact (div_eq_one_iff_eq (ne_of_gt hk0pos)).mp heq1
  · intro h
    rw [h, div_self (ne_of_gt hk0pos), mul_one]

/-- Theorem 5d (Posterior-Odds Threshold Collapse under Class-Conditional Double-Counting):
If naive posterior odds equal `O_naive ≥ 9` (the ACMG/Tavtigian 90% Likely Pathogenic threshold,
corresponding to 6 Tavtigian points at prior 0.10) and `κ₁ / κ₀ < τ / O_naive`, the true
posterior odds drop strictly below `τ`. In particular, for `O_naive = 9` and `κ₁ / κ₀ < 1 / 2`
(as observed for `PP3 × PM1` in both functional-assay `0.328` and holdout `0.146` audits),
true posterior odds fall strictly below `9 / 2` (< 81.8%, crossing from Likely Pathogenic to VUS). -/
theorem posterior_odds_collapse
    (O_naive k1 k0 thresh : ℝ) (hO : 0 < O_naive)
    (hratio : k1 / k0 < thresh / O_naive) :
    O_naive * (k1 / k0) < thresh := by
  have h := mul_lt_mul_of_pos_left hratio hO
  have hO' : O_naive ≠ 0 := ne_of_gt hO
  calc O_naive * (k1 / k0) < O_naive * (thresh / O_naive) := h
    _ = thresh := by field_simp

/-- Concrete ACMG/Tavtigian LP-threshold collapse corollary at `κ₁ / κ₀ ≤ 1 / 2` and `O_naive = 9`:
true posterior probability satisfies `O_true / (1 + O_true) ≤ 9 / 11` and strictly `< 9 / 10`
(falling below the 90% Likely Pathogenic threshold). -/
theorem pp3_pm1_lp_threshold_collapse
    (k1 k0 : ℝ) (hk1 : 0 < k1) (hk0 : 0 < k0) (hbound : k1 / k0 ≤ 1 / 2) :
    let O_true := (9 : ℝ) * (k1 / k0)
    O_true / (1 + O_true) ≤ 9 / 11 ∧ O_true / (1 + O_true) < 9 / 10 := by
  intro O_true
  have hOpos : 0 < O_true := by
    dsimp [O_true]; positivity
  have hOub : O_true ≤ 9 / 2 := by
    dsimp [O_true]; linarith
  have hden : 0 < 1 + O_true := by linarith
  constructor
  · rw [div_le_div_iff₀ hden (by norm_num : (0 : ℝ) < 11)]
    linarith
  · rw [div_lt_div_iff₀ hden (by norm_num : (0 : ℝ) < 10)]
    linarith

/-- Coherent Bayesian updating is NOT monotone under strong positive benign-class correlation:
whenever `LR_B * (κ₁ / κ₀) < 1`, adding a marginally pathogenic criterion `B` (`LR_B > 1`)
strictly decreases the joint likelihood ratio (`LR_{AB} < LR_A`). -/
theorem correlated_bayes_nonmonotone_of_strong_dependence
    (hA1 : 0 < pA1) (hB1 : 0 < pB1)
    (hA0 : 0 < pA0) (hB0 : 0 < pB0) (hAB0 : 0 < pAB0)
    (hdep : lrSingle pB1 pB0 * (kappa pAB1 pA1 pB1 / kappa pAB0 pA0 pB0) < 1) :
    lrSingle pAB1 pAB0 < lrSingle pA1 pA0 := by
  rw [bayes_factor_dependence_exact pA1 pB1 pAB1 pA0 pB0 pAB0 hA1 hB1 hA0 hB0 hAB0]
  have hLA : 0 < lrSingle pA1 pA0 := by unfold lrSingle; positivity
  rw [mul_assoc]
  nlinarith

end BayesDependence

end GenomeLogic
