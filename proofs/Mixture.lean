import Mathlib.Basic.Real.Basic
import Mathlib.Tactic.Linarith

/-!
The random transition is selected independently of the state.
Assume its expected cost equals the weighted branch costs minus J.
The entropy calculation identifying J belongs to the model.
These statements concern real costs and exact attainable intervals.
-/
namespace Meter.Mixture

/-- A single gap coordinate must satisfy both strict comparisons. -/
theorem window (a b m w J : ℝ) (hw : 0 < w) (hw' : w < 1)
    (balance : m = w * a + (1 - w) * b - J) :
    (m < a ∧ m < b) ↔ -J / (1 - w) < a - b ∧ a - b < J / w := by
  rw [div_lt_iff₀ (sub_pos.mpr hw'), lt_div_iff₀ hw]
  constructor <;> rintro ⟨h, k⟩ <;> constructor <;> linarith

/-- Equal endpoint costs alone need not imply a simultaneous tie. -/
theorem triple (a b m w J : ℝ) (balance : m = w * a + (1 - w) * b - J) :
    (m = a ∧ m = b) ↔ (a = b ∧ J = 0) := by
  constructor
  · rintro ⟨rfl, rfl⟩
    exact ⟨rfl, by linarith⟩
  · rintro ⟨rfl, rfl⟩
    constructor <;> linarith

/-- A closed attainable interval can be a single point. -/
theorem uniform (a b l u : ℝ) (hab : a ≤ b) :
    (∀ g : ℝ, a ≤ g → g ≤ b → l < g ∧ g < u) ↔ l < a ∧ b < u := by
  constructor
  · intro h
    exact ⟨(h a le_rfl hab).1, (h b hab le_rfl).2⟩
  · rintro ⟨hl, hu⟩ g ha hb
    exact ⟨hl.trans_le ha, hb.trans_lt hu⟩

/-- Contact with only an endpoint of the winning window is insufficient. -/
theorem reachable (a b l u : ℝ) (hab : a ≤ b) :
    (∃ g : ℝ, a ≤ g ∧ g ≤ b ∧ l < g ∧ g < u) ↔ l < u ∧ l < b ∧ a < u := by
  constructor
  · rintro ⟨g, ha, hb, hl, hu⟩
    exact ⟨hl.trans hu, hl.trans_le hb, ha.trans_lt hu⟩
  · rintro ⟨h, hl, hu⟩
    by_cases ha : l < a
    · exact ⟨a, le_rfl, hab, ha, hu⟩
    by_cases hb : b < u
    · exact ⟨b, hab, le_rfl, hl, hb⟩
    exact ⟨(l + u)/2, by linarith, by linarith, by linarith, by linarith⟩

#print axioms window
#print axioms triple
#print axioms uniform
#print axioms reachable
end Meter.Mixture
