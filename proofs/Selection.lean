import Mathlib.Basic.Real.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring

/-!
For the controlled meter, first reading zero, P(action zero | state) = (3/4,1/4).
The gap is P(next state zero | action zero) minus its action-one counterpart.
Both observation channels are positive. No assumption about action utility is made.
-/
namespace Meter
noncomputable section

def update (a b x : ℝ) := a * x / (a * x + b * (1 - x))
def diff (x y : ℝ) := (9/10*x + 2/5*(1-x)) - (1/5*y + 7/10*(1-y))
def imposed (p : ℝ) := diff (update (3/5) (1/10) p) (update (3/5) (1/10) p)
def observed (p : ℝ) :=
  diff (update (3/5* (3/4)) (1/10* (1/4)) p)
       (update (3/5* (1/4)) (1/10* (3/4)) p)

theorem factors (p : ℝ) (hp : 0 ≤ p) :
    imposed p = 3 * (15*p-1) / (10*(1+5*p)) ∧
    observed p = (19*p-1)*(11*p+3) / (10*(1+17*p)*(1+p)) := by
  have h : 0 < 3/5*p + 1/10*(1-p) := by linarith
  have i : 0 < 3/5*(3/4)*p + 1/10*(1/4)*(1-p) := by linarith
  have j : 0 < 3/5*(1/4)*p + 1/10*(3/4)*(1-p) := by linarith
  unfold imposed observed diff update
  constructor <;> field_simp [h.ne', i.ne', j.ne'] <;> ring_nf <;> field_simp <;> ring

private theorem neg_factor {u v : ℝ} (hv : 0 < v) :
    u * v < 0 ↔ u < 0 := by
  simpa only [zero_mul] using (mul_lt_mul_iff_left₀ hv : u*v < 0*v ↔ u < 0)

theorem window (p : ℝ) (hp : 0 ≤ p) :
    imposed p * observed p < 0 ↔ 1/19 < p ∧ p < 1/15 := by
  rw [(factors p hp).1, (factors p hp).2, div_mul_div_comm,
    div_lt_iff₀ (by positivity), zero_mul]
  have split : 3*(15*p-1)*((19*p-1)*(11*p+3)) =
      (15*p-1)*(19*p-1)*(3*(11*p+3)) := by ring
  rw [split, neg_factor (by positivity), mul_neg_iff]
  constructor
  · rintro (⟨h,i⟩ | ⟨h,i⟩) <;> constructor <;> linarith
  · intro h
    exact Or.inr ⟨by linarith [h.2], by linarith [h.1]⟩

theorem ties (p : ℝ) (hp : 0 ≤ p) :
    (imposed p = 0 ↔ p = 1/15) ∧ (observed p = 0 ↔ p = 1/19) := by
  rw [(factors p hp).1, (factors p hp).2]
  have a : (10*(1+5*p)) ≠ 0 := by positivity
  have b : (10*(1+17*p)*(1+p)) ≠ 0 := by positivity
  have c : (11*p+3) ≠ 0 := by positivity
  simp [div_eq_zero_iff, mul_eq_zero, a, b, c]
  constructor <;> constructor <;> intro h <;> linarith

/-- A further reading with positive state likelihoods preserves every strict order. -/
theorem update_order (a b x y : ℝ) (ha : 0 < a) (hb : 0 < b)
    (hx : 0 ≤ x) (hx' : x ≤ 1) (hy : 0 ≤ y) (hy' : y ≤ 1) :
    update a b x < update a b y ↔ x < y := by
  have pos : ∀ z : ℝ, 0 ≤ z → z ≤ 1 → 0 < a*z + b*(1-z) := by
    intro z hz hz'
    rcases hz.eq_or_lt with h|h
    · subst z
      simpa using hb
    exact add_pos_of_pos_of_nonneg (mul_pos ha h) (mul_nonneg hb.le (sub_nonneg.mpr hz'))
  unfold update
  rw [div_lt_div_iff₀ (pos x hx hx') (pos y hy hy')]
  have eq : a*x*(a*y+b*(1-y)) - a*y*(a*x+b*(1-x)) = (x-y)*(a*b) := by ring
  rw [← sub_neg, eq, neg_factor (mul_pos ha hb), sub_neg]

#print axioms factors
#print axioms window
#print axioms ties
#print axioms update_order
end
end Meter
