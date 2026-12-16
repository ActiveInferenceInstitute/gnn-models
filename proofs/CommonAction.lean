import Mathlib.Basic.Real.Basic
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Data.Finset.Max

/-!
For a finite table of joint risks, garbling is lossless exactly when
each output admits an action that is optimal for every incoming report
of positive weight. The witnesses may depend on the output.
-/
namespace CommonAction
open Finset
noncomputable section

variable {Y Z A : Type} [Fintype Y] [Fintype Z] [Fintype A] [Nonempty A]

def best (v : A → ℝ) : A :=
  Classical.choose (Finset.exists_min_image univ v univ_nonempty)

theorem best_le (v : A → ℝ) (a : A) : v (best v) ≤ v a :=
  (Classical.choose_spec (Finset.exists_min_image univ v univ_nonempty)).2 a (mem_univ a)

def risk (J : Y → A → ℝ) := ∑ y, J y (best (J y))
def coarse (J : Y → A → ℝ) (G : Y → Z → ℝ) (z : Z) (a : A) :=
  ∑ y, G y z * J y a

variable (J : Y → A → ℝ) (G : Y → Z → ℝ)
def regret (z : Z) (y : Y) : ℝ :=
  G y z * (J y (best (coarse J G z)) - J y (best (J y)))

theorem exact_loss (hn : ∀ y, ∑ z, G y z = 1) :
    risk (coarse J G) - risk J = ∑ z, ∑ y, regret J G z y := by
  have conserve : ∑ z, ∑ y, G y z * J y (best (J y)) = risk J := by
    rw [Finset.sum_comm]
    simp only [← Finset.sum_mul, hn, one_mul, risk]
  simp only [regret, mul_sub, Finset.sum_sub_distrib, conserve]
  rfl

omit [Fintype Z] in
theorem nonnegative (hp : ∀ y z, 0 ≤ G y z) (z : Z) (y : Y) :
    0 ≤ regret J G z y :=
  mul_nonneg (hp y z) (sub_nonneg.mpr (best_le _ _))

theorem risk_mono (hp : ∀ y z, 0 ≤ G y z) (hn : ∀ y, ∑ z, G y z = 1) :
    risk J ≤ risk (coarse J G) := by
  rw [← sub_nonneg, exact_loss J G hn]
  exact Finset.sum_nonneg fun z _ => Finset.sum_nonneg fun y _ => nonnegative J G hp z y

/-- No second recoding can undo a strict loss at the first step. -/
theorem two_steps {W : Type} [Fintype W] (H : Z → W → ℝ)
    (gp : ∀ y z, 0 ≤ G y z) (gn : ∀ y, ∑ z, G y z = 1)
    (hp : ∀ z w, 0 ≤ H z w) (hn : ∀ z, ∑ w, H z w = 1) :
    risk (coarse (coarse J G) H) = risk J ↔
    risk (coarse J G) = risk J ∧ risk (coarse (coarse J G) H) = risk (coarse J G) := by
  have h := risk_mono J G gp gn
  have k := risk_mono (coarse J G) H hp hn
  constructor
  · intro e
    exact ⟨le_antisymm (k.trans e.le) h, le_antisymm (e.le.trans h) k⟩
  · rintro ⟨e, f⟩
    exact f.trans e

theorem preserves_iff (hp : ∀ y z, 0 ≤ G y z) (hn : ∀ y, ∑ z, G y z = 1) :
    risk (coarse J G) = risk J ↔
    ∀ z, ∃ a, ∀ y, 0 < G y z → ∀ b, J y a ≤ J y b := by
  rw [← sub_eq_zero, exact_loss J G hn]
  have h (z : Z) : 0 ≤ ∑ y, regret J G z y :=
    Finset.sum_nonneg (fun y _ => nonnegative J G hp z y)
  rw [Finset.sum_eq_zero_iff_of_nonneg (fun z _ => h z)]
  constructor
  · intro eq z
    refine ⟨best (coarse J G z), ?_⟩
    intro y hy b
    have hz := eq z (mem_univ z)
    have zero := (Finset.sum_eq_zero_iff_of_nonneg
      (fun i _ => nonnegative J G hp z i)).mp hz y (mem_univ y)
    have same := sub_eq_zero.mp ((mul_eq_zero.mp zero).resolve_left hy.ne')
    exact same.le.trans (best_le (J y) b)
  · intro all z _
    obtain ⟨a, ha⟩ := all z
    have eq : coarse J G z a = ∑ y, G y z * J y (best (J y)) := by
      apply Finset.sum_congr rfl
      intro y _
      rcases (hp y z).eq_or_lt with h0 | hpos
      · rw [← h0, zero_mul, zero_mul]
      · rw [le_antisymm (ha y hpos (best (J y))) (best_le (J y) a)]
    apply le_antisymm _ (h z)
    simp only [regret, mul_sub, Finset.sum_sub_distrib]
    exact sub_nonpos.mpr ((best_le (coarse J G z) a).trans eq.le)

end
end CommonAction

#print axioms CommonAction.best_le
#print axioms CommonAction.exact_loss
#print axioms CommonAction.nonnegative
#print axioms CommonAction.risk_mono
#print axioms CommonAction.two_steps
#print axioms CommonAction.preserves_iff
