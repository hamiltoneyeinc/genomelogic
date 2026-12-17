import Mathlib.Data.Finset.Lattice.Fold
import Mathlib.Data.Fintype.Basic

/-!
# GenomeLogic.MonotoneEnvelope
Conservative Monotone Envelope Repair Theorem (Universal Property on Admissible Subposets)
and dual Upper Monotone Closure, with explicit safety-gap witness.
-/

namespace GenomeLogic

section Envelope

variable {P : Type*} [PartialOrder P] [Fintype P] [DecidableLE P]
variable {C : Type*} [LinearOrder C]

/-- The finite set of all admissible states at or above `S`. -/
def upperAdmissible (A : P → Prop) [DecidablePred A] (S : P) : Finset P :=
  Finset.univ.filter (fun T => S ≤ T ∧ A T)

lemma mem_upperAdmissible {A : P → Prop} [DecidablePred A] {S T : P} :
    T ∈ upperAdmissible A S ↔ S ≤ T ∧ A T := by
  simp [upperAdmissible]

lemma upperAdmissible_nonempty {A : P → Prop} [DecidablePred A] {S : P} (hS : A S) :
    (upperAdmissible A S).Nonempty :=
  ⟨S, mem_upperAdmissible.mpr ⟨le_refl S, hS⟩⟩

lemma upperAdmissible_subset {A : P → Prop} [DecidablePred A] {S T : P} (hST : S ≤ T) :
    upperAdmissible A T ⊆ upperAdmissible A S := by
  intro U hU
  rw [mem_upperAdmissible] at hU ⊢
  exact ⟨le_trans hST hU.1, hU.2⟩

/-- Conservative Monotone Envelope:
`G(S) = min { L(T) | S ≤ T ∧ A(T) }` for admissible `S`. -/
def conservativeEnvelope (A : P → Prop) [DecidablePred A] (L : P → C)
    (S : P) (hS : A S) : C :=
  (upperAdmissible A S).inf' (upperAdmissible_nonempty hS) L

/-- Theorem 4a (Monotonicity of `G` on the admissible subposet). -/
theorem conservativeEnvelope_mono (A : P → Prop) [DecidablePred A] (L : P → C)
    {S T : P} (hS : A S) (hT : A T) (hST : S ≤ T) :
    conservativeEnvelope A L S hS ≤ conservativeEnvelope A L T hT := by
  unfold conservativeEnvelope
  apply Finset.le_inf'
  intro U hU
  exact Finset.inf'_le L (upperAdmissible_subset hST hU)

/-- Theorem 4b (Conservativity: `G` never exceeds `L` on admissible states). -/
theorem conservativeEnvelope_le (A : P → Prop) [DecidablePred A] (L : P → C)
    {S : P} (hS : A S) :
    conservativeEnvelope A L S hS ≤ L S := by
  unfold conservativeEnvelope
  exact Finset.inf'_le L (mem_upperAdmissible.mpr ⟨le_refl S, hS⟩)

/-- Theorem 4c (Universal Property: `G` is the unique greatest monotone function bounded above by `L`). -/
theorem conservativeEnvelope_greatest (A : P → Prop) [DecidablePred A] (L : P → C)
    (H : (S : P) → A S → C)
    (hH_mono : ∀ {S T : P} (hS : A S) (hT : A T), S ≤ T → H S hS ≤ H T hT)
    (hH_le : ∀ {S : P} (hS : A S), H S hS ≤ L S)
    {S : P} (hS : A S) :
    H S hS ≤ conservativeEnvelope A L S hS := by
  unfold conservativeEnvelope
  apply Finset.le_inf'
  intro T hT
  rw [mem_upperAdmissible] at hT
  exact le_trans (hH_mono hS hT.2 hT.1) (hH_le hT.2)

/-- Theorem 4d (Uniqueness of the Conservative Monotone Envelope). -/
theorem conservativeEnvelope_unique (A : P → Prop) [DecidablePred A] (L : P → C)
    (G' : (S : P) → A S → C)
    (hG'_mono : ∀ {S T : P} (hS : A S) (hT : A T), S ≤ T → G' S hS ≤ G' T hT)
    (hG'_le : ∀ {S : P} (hS : A S), G' S hS ≤ L S)
    (hG'_great : ∀ (H : (S : P) → A S → C),
      (∀ {S T : P} (hS : A S) (hT : A T), S ≤ T → H S hS ≤ H T hT) →
      (∀ {S : P} (hS : A S), H S hS ≤ L S) →
      ∀ {S : P} (hS : A S), H S hS ≤ G' S hS)
    {S : P} (hS : A S) :
    G' S hS = conservativeEnvelope A L S hS :=
  le_antisymm
    (conservativeEnvelope_greatest A L G' hG'_mono hG'_le hS)
    (hG'_great (conservativeEnvelope A L)
      (fun h1 h2 hle => conservativeEnvelope_mono A L h1 h2 hle)
      (fun h1 => conservativeEnvelope_le A L h1) hS)

/-- Dual Upper Monotone Closure: `U(S) = max { L(T) | T ≤ S ∧ A(T) }`. -/
def lowerAdmissible (A : P → Prop) [DecidablePred A] (S : P) : Finset P :=
  Finset.univ.filter (fun T => T ≤ S ∧ A T)

lemma mem_lowerAdmissible {A : P → Prop} [DecidablePred A] {S T : P} :
    T ∈ lowerAdmissible A S ↔ T ≤ S ∧ A T := by
  simp [lowerAdmissible]

lemma lowerAdmissible_nonempty {A : P → Prop} [DecidablePred A] {S : P} (hS : A S) :
    (lowerAdmissible A S).Nonempty :=
  ⟨S, mem_lowerAdmissible.mpr ⟨le_refl S, hS⟩⟩

def upperClosure (A : P → Prop) [DecidablePred A] (L : P → C)
    (S : P) (hS : A S) : C :=
  (lowerAdmissible A S).sup' (lowerAdmissible_nonempty hS) L

theorem upperClosure_mono (A : P → Prop) [DecidablePred A] (L : P → C)
    {S T : P} (hS : A S) (hT : A T) (hST : S ≤ T) :
    upperClosure A L S hS ≤ upperClosure A L T hT := by
  unfold upperClosure
  apply Finset.sup'_le
  intro U hU
  rw [mem_lowerAdmissible] at hU
  exact Finset.le_sup' L (mem_lowerAdmissible.mpr ⟨le_trans hU.1 hST, hU.2⟩)

theorem le_upperClosure (A : P → Prop) [DecidablePred A] (L : P → C)
    {S : P} (hS : A S) :
    L S ≤ upperClosure A L S hS := by
  unfold upperClosure
  exact Finset.le_sup' L (mem_lowerAdmissible.mpr ⟨le_refl S, hS⟩)

/-- Safety Contrast Theorem: on a non-monotone poset, upper closure `U` can strictly exceed `L`
(potentially over-calling above a conservative clinical lower bound), whereas `G` never exceeds `L`. -/
theorem upperClosure_can_exceed_L :
    ∃ (L : Bool → ℕ),
      L true < upperClosure (fun _ => True) L true trivial ∧
      conservativeEnvelope (fun _ => True) L true trivial ≤ L true := by
  let L : Bool → ℕ := fun b => if b then 0 else 2
  refine ⟨L, ?_, ?_⟩
  · have hmem : false ∈ lowerAdmissible (fun _ : Bool => True) true :=
      mem_lowerAdmissible.mpr ⟨by decide, trivial⟩
    have h2 : L false ≤ upperClosure (fun _ => True) L true trivial :=
      Finset.le_sup' L hmem
    have hLf : L false = 2 := rfl
    have hLt : L true = 0 := rfl
    omega
  · exact conservativeEnvelope_le (fun _ => True) L trivial

end Envelope

end GenomeLogic
