import Mathlib.Data.Finset.Basic
import Mathlib.Data.Finset.Card
import Mathlib.Algebra.Order.BigOperators.Group.Finset

/-!
# GenomeLogic.RuleEngine
General formal semantics and monotonicity theorems for ClinGen CSpec `mainRules`,
`repairGe` monotonic transformation, additive `pointRules`, and interval-overlap detection.
-/

namespace GenomeLogic

/-- Pathogenic classification lattice (total linear order). -/
inductive PathClass where
  | vus : PathClass
  | lp  : PathClass
  | p   : PathClass
  deriving DecidableEq, Repr

namespace PathClass

def toNat : PathClass → ℕ
  | vus => 0
  | lp  => 1
  | p   => 2

instance : LinearOrder PathClass where
  le a b := a.toNat ≤ b.toNat
  lt a b := a.toNat < b.toNat
  le_refl a := Nat.le_refl _
  le_trans a b c := Nat.le_trans
  le_antisymm a b h1 h2 := by
    cases a <;> cases b <;> simp_all [toNat]
  le_total a b := Nat.le_total _ _
  toDecidableLE a b := inferInstanceAs (Decidable (a.toNat ≤ b.toNat))
  toDecidableEq := inferInstance
  toDecidableLT a b := inferInstanceAs (Decidable (a.toNat < b.toNat))
  lt_iff_le_not_ge a b := by omega

lemma le_iff_toNat {a b : PathClass} : a ≤ b ↔ a.toNat ≤ b.toNat := Iff.rfl

@[simp] lemma vus_le (x : PathClass) : PathClass.vus ≤ x := by
  cases x <;> decide

@[simp] lemma le_p (x : PathClass) : x ≤ PathClass.p := by
  cases x <;> decide

end PathClass

/-- Comparison operators appearing in ClinGen CSpec `mainRules` JSON. -/
inductive CmpOp where
  | eq : ℕ → CmpOp
  | ge : ℕ → CmpOp
  deriving DecidableEq, Repr

def CmpOp.eval (op : CmpOp) (n : ℕ) : Bool :=
  match op with
  | .eq k => decide (n = k)
  | .ge k => decide (k ≤ n)

def CmpOp.isGe : CmpOp → Prop
  | .ge _ => True
  | .eq _ => False

def CmpOp.toGe : CmpOp → CmpOp
  | .eq k => .ge k
  | .ge k => .ge k

lemma CmpOp.toGe_isGe (op : CmpOp) : op.toGe.isGe := by
  cases op <;> trivial

lemma CmpOp.eval_ge_mono {k m n : ℕ} (h : m ≤ n) :
    (CmpOp.ge k).eval m = true → (CmpOp.ge k).eval n = true := by
  simp only [CmpOp.eval, decide_eq_true_eq]
  exact fun hk => le_trans hk h

lemma CmpOp.eval_le_toGe (op : CmpOp) (n : ℕ) :
    op.eval n = true → op.toGe.eval n = true := by
  cases op with
  | eq k =>
    simp only [CmpOp.eval, CmpOp.toGe, decide_eq_true_eq]
    intro h; omega
  | ge k =>
    simp only [CmpOp.toGe]
    exact id

/-- A single condition in a CSpec rule: a bucket of applicable codes and a count constraint. -/
structure RuleCond (α : Type*) [DecidableEq α] where
  bucket : Finset α
  op     : CmpOp

/-- A single CSpec rule: conjunction of conditions yielding a target pathogenic class. -/
structure CSpecRule (α : Type*) [DecidableEq α] where
  conds     : List (RuleCond α)
  inference : PathClass

def RuleCond.holds {α : Type*} [DecidableEq α] (c : RuleCond α) (S : Finset α) : Bool :=
  c.op.eval (S ∩ c.bucket).card

def CSpecRule.fires {α : Type*} [DecidableEq α] (r : CSpecRule α) (S : Finset α) : Bool :=
  r.conds.all (fun c => c.holds S)

/-- Evaluate a list of pathogenic rules by taking the strongest firing inference (defaulting to VUS). -/
def evalRules {α : Type*} [DecidableEq α] (rules : List (CSpecRule α)) (S : Finset α) : PathClass :=
  rules.foldl (fun acc r => if r.fires S then max acc r.inference else acc) PathClass.vus

/-- A rule list is `≥`-only when every condition uses `.ge`. -/
def AllGe {α : Type*} [DecidableEq α] (rules : List (CSpecRule α)) : Prop :=
  ∀ r ∈ rules, ∀ c ∈ r.conds, c.op.isGe

/-- Syntactic monotonic repair: replace every `== k` condition with `>= k`. -/
def repairGe {α : Type*} [DecidableEq α] (rules : List (CSpecRule α)) : List (CSpecRule α) :=
  rules.map fun r =>
    { conds := r.conds.map (fun c => { bucket := c.bucket, op := c.op.toGe }),
      inference := r.inference }

lemma repairGe_allGe {α : Type*} [DecidableEq α] (rules : List (CSpecRule α)) :
    AllGe (repairGe rules) := by
  intro r hr c hc
  simp only [repairGe, List.mem_map] at hr
  rcases hr with ⟨r0, _, rfl⟩
  simp only [List.mem_map] at hc
  rcases hc with ⟨c0, _, rfl⟩
  exact c0.op.toGe_isGe

private lemma foldl_max_mono {α : Type*} [DecidableEq α]
    (rules : List (CSpecRule α)) (S T : Finset α) (init1 init2 : PathClass)
    (hinit : init1 ≤ init2)
    (hfires : ∀ r ∈ rules, r.fires S = true → r.fires T = true) :
    rules.foldl (fun acc r => if r.fires S then max acc r.inference else acc) init1 ≤
    rules.foldl (fun acc r => if r.fires T then max acc r.inference else acc) init2 := by
  induction rules generalizing init1 init2 with
  | nil => exact hinit
  | cons r rs ih =>
    simp only [List.foldl_cons]
    apply ih
    · by_cases hS : r.fires S = true
      · have hT : r.fires T = true := hfires r List.mem_cons_self hS
        simp only [hS, hT, ite_true]
        exact max_le_max hinit (le_refl _)
      · simp only [hS, Bool.false_eq_true, ite_false]
        by_cases hT : r.fires T = true
        · simp only [hT, ite_true]
          exact le_trans hinit (le_max_left _ _)
        · simp only [hT, Bool.false_eq_true, ite_false]
          exact hinit
    · intro r' hr'
      exact hfires r' (List.mem_cons_of_mem r hr')

/-- Theorem 1 (General Monotonicity of `≥`-Only RuleSets):
Any CSpec rule list whose conditions use only `≥` lower bounds is monotone under set inclusion. -/
theorem evalRules_mono_of_allGe {α : Type*} [DecidableEq α]
    (rules : List (CSpecRule α)) (hge : AllGe rules)
    {S T : Finset α} (hST : S ⊆ T) :
    evalRules rules S ≤ evalRules rules T := by
  unfold evalRules
  apply foldl_max_mono rules S T PathClass.vus PathClass.vus (le_refl _)
  intro r hr hfire
  simp only [CSpecRule.fires, List.all_eq_true] at hfire ⊢
  intro c hc
  have h1 := hfire c hc
  have hop : c.op.isGe := hge r hr c hc
  cases hcop : c.op with
  | eq k => rw [hcop] at hop; exact False.elim hop
  | ge k =>
    unfold RuleCond.holds at h1 ⊢
    rw [hcop] at h1 ⊢
    have hcard : (S ∩ c.bucket).card ≤ (T ∩ c.bucket).card :=
      Finset.card_le_card (Finset.inter_subset_inter_right hST)
    exact CmpOp.eval_ge_mono hcard h1

/-- Theorem 2 (Soundness & Dominance of `repairGe`):
Replacing every `== k` condition with `>= k` produces a provably monotone ruleset
that never downgrades any classification compared to the original ruleset. -/
theorem repairGe_mono {α : Type*} [DecidableEq α]
    (rules : List (CSpecRule α)) {S T : Finset α} (hST : S ⊆ T) :
    evalRules (repairGe rules) S ≤ evalRules (repairGe rules) T :=
  evalRules_mono_of_allGe (repairGe rules) (repairGe_allGe rules) hST

private lemma foldl_map_repairGe_ge {α : Type*} [DecidableEq α]
    (rules : List (CSpecRule α)) (S : Finset α) (init1 init2 : PathClass)
    (hinit : init1 ≤ init2) :
    rules.foldl (fun acc r => if r.fires S then max acc r.inference else acc) init1 ≤
    (repairGe rules).foldl (fun acc r => if r.fires S then max acc r.inference else acc) init2 := by
  induction rules generalizing init1 init2 with
  | nil => exact hinit
  | cons r rs ih =>
    simp only [repairGe, List.map_cons, List.foldl_cons]
    apply ih
    have hfire_imp : r.fires S = true →
        (CSpecRule.mk (r.conds.map fun c => { bucket := c.bucket, op := c.op.toGe }) r.inference).fires S = true := by
      simp only [CSpecRule.fires, List.all_eq_true, List.mem_map]
      intro h c hc
      rcases hc with ⟨c0, hc0, rfl⟩
      exact CmpOp.eval_le_toGe c0.op _ (h c0 hc0)
    by_cases h1 : r.fires S = true
    · have h2 := hfire_imp h1
      simp only [h1, h2, ite_true]
      exact max_le_max hinit (le_refl _)
    · simp only [h1, Bool.false_eq_true, ite_false]
      by_cases h2 : (CSpecRule.mk (r.conds.map fun c => { bucket := c.bucket, op := c.op.toGe }) r.inference).fires S = true
      · simp only [h2, ite_true]
        exact le_trans hinit (le_max_left _ _)
      · simp only [h2, Bool.false_eq_true, ite_false]
        exact hinit

theorem evalRules_le_repairGe {α : Type*} [DecidableEq α]
    (rules : List (CSpecRule α)) (S : Finset α) :
    evalRules rules S ≤ evalRules (repairGe rules) S :=
  foldl_map_repairGe_ge rules S PathClass.vus PathClass.vus (le_refl _)

/-- Theorem 3 (General Monotonicity of Additive Point Rules):
Any non-negative additive point score composed with a monotone threshold map is monotone. -/
def evalAdditivePoints {α : Type*} (w : α → ℕ) (τ : ℕ → PathClass) (S : Finset α) : PathClass :=
  τ (∑ c ∈ S, w c)

theorem evalAdditivePoints_mono {α : Type*} [DecidableEq α]
    (w : α → ℕ) (τ : ℕ → PathClass) (hτ : Monotone τ)
    {S T : Finset α} (hST : S ⊆ T) :
    evalAdditivePoints w τ S ≤ evalAdditivePoints w τ T := by
  unfold evalAdditivePoints
  apply hτ
  exact Finset.sum_le_sum_of_subset_of_nonneg hST (fun _ _ _ => Nat.zero_le _)

/-- Interval-based `pointRules` overlap ambiguity characterization (5-tier ClinGen schema). -/
inductive FiveTier where
  | b   : FiveTier
  | lb  : FiveTier
  | vus : FiveTier
  | lp  : FiveTier
  | p   : FiveTier
  deriving DecidableEq, Repr

namespace FiveTier

def toNat : FiveTier → ℕ
  | b   => 0
  | lb  => 1
  | vus => 2
  | lp  => 3
  | p   => 4

instance : LinearOrder FiveTier where
  le x y := x.toNat ≤ y.toNat
  lt x y := x.toNat < y.toNat
  le_refl x := Nat.le_refl _
  le_trans _ _ _ := Nat.le_trans
  le_antisymm x y h1 h2 := by
    cases x <;> cases y <;> simp_all [toNat]
  le_total x y := Nat.le_total _ _
  toDecidableLE x y := inferInstanceAs (Decidable (x.toNat ≤ y.toNat))
  toDecidableEq := inferInstance
  toDecidableLT x y := inferInstanceAs (Decidable (x.toNat < y.toNat))
  lt_iff_le_not_ge x y := by omega

end FiveTier

/-- Signed five-tier additive point classifier over `ℤ`: adding any subset of non-negative
(pathogenic) criteria to a signed evidence set never decreases the five-tier classification
whenever the score threshold map `τ : ℤ → FiveTier` is monotone. -/
def evalSignedPoints {α : Type*} (w : α → ℤ) (τ : ℤ → FiveTier) (S : Finset α) : FiveTier :=
  τ (∑ c ∈ S, w c)

theorem evalSignedPoints_mono_nonneg_added {α : Type*} [DecidableEq α]
    (w : α → ℤ) (τ : ℤ → FiveTier) (hτ : Monotone τ)
    {S T : Finset α} (hST : S ⊆ T) (hnonneg : ∀ c ∈ T, c ∉ S → 0 ≤ w c) :
    evalSignedPoints w τ S ≤ evalSignedPoints w τ T := by
  unfold evalSignedPoints
  apply hτ
  exact Finset.sum_le_sum_of_subset_of_nonneg hST hnonneg

structure PointIntervalRule where
  lo        : Option ℤ
  hi        : Option ℤ
  inference : FiveTier
  deriving DecidableEq, Repr

def PointIntervalRule.fires (r : PointIntervalRule) (s : ℤ) : Bool :=
  (match r.lo with | none => true | some a => decide (a ≤ s)) &&
  (match r.hi with | none => true | some b => decide (s ≤ b))

def HasIntervalOverlap (rules : List PointIntervalRule) : Prop :=
  ∃ s : ℤ, ∃ r₁ ∈ rules, ∃ r₂ ∈ rules,
    r₁.inference ≠ r₂.inference ∧ r₁.fires s = true ∧ r₂.fires s = true

/-- An ordered, complete, disjoint `PointIntervalRule` partition of `ℤ` induces a unique
monotone classification map `τ : ℤ → FiveTier`. -/
def IsOrderedIntervalPartition (rules : List PointIntervalRule) (τ : ℤ → FiveTier) : Prop :=
  (∀ s : ℤ, ∃ r ∈ rules, r.fires s = true ∧ r.inference = τ s) ∧
  (∀ s : ℤ, ∀ r ∈ rules, r.fires s = true → r.inference = τ s) ∧
  (∀ s₁ s₂ : ℤ, s₁ ≤ s₂ →
    ∀ r₁ ∈ rules, ∀ r₂ ∈ rules, r₁.fires s₁ = true → r₂.fires s₂ = true →
      r₁.inference ≤ r₂.inference)

theorem orderedIntervalPartition_mono (rules : List PointIntervalRule) (τ : ℤ → FiveTier)
    (hpart : IsOrderedIntervalPartition rules τ) : Monotone τ := by
  intro s₁ s₂ hle
  rcases hpart.1 s₁ with ⟨r₁, hr₁, hf₁, heq₁⟩
  rcases hpart.1 s₂ with ⟨r₂, hr₂, hf₂, heq₂⟩
  rw [← heq₁, ← heq₂]
  exact hpart.2.2 s₁ s₂ hle r₁ hr₁ r₂ hr₂ hf₁ hf₂

theorem orderedIntervalPartition_no_overlap (rules : List PointIntervalRule) (τ : ℤ → FiveTier)
    (hpart : IsOrderedIntervalPartition rules τ) : ¬ HasIntervalOverlap rules := by
  rintro ⟨s, r₁, hr₁, r₂, hr₂, hne, hf₁, hf₂⟩
  have h1 := hpart.2.1 s r₁ hr₁ hf₁
  have h2 := hpart.2.1 s r₂ hr₂ hf₂
  exact hne (h1.trans h2.symm)

end GenomeLogic
