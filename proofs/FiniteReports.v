(* A finite report with integer losses and channel counts.
   Clearing denominators is explicit. No real-number axioms are needed. *)
From Coq Require Import List Arith Lia.
Import ListNotations.

Fixpoint total {X : Type} (xs : list X) (f : X -> nat) : nat :=
  match xs with
  | [] => 0
  | x :: rest => f x + total rest f
  end.

Section Sums.
Context {X Y : Type}.

Lemma total_plus (xs : list X) (f g : X -> nat) :
  total xs (fun x => f x + g x) = total xs f + total xs g.
Proof. induction xs; simpl; lia. Qed.

Lemma total_zero (xs : list X) : total xs (fun _ => 0) = 0.
Proof. induction xs; simpl; auto. Qed.

Lemma total_scale (xs : list X) (f : X -> nat) k :
  total xs (fun x => f x * k) = total xs f * k.
Proof. induction xs; simpl; [reflexivity|]. now rewrite Nat.mul_add_distr_r, IHxs. Qed.

Lemma total_product (xs : list X) (f g : X -> nat) d
  (scale : forall x, In x xs -> f x = d) :
  total xs (fun x => f x * g x) = d * total xs g.
Proof.
  induction xs as [|x tail ih]; simpl; [now rewrite Nat.mul_0_r|].
  rewrite (scale x (or_introl eq_refl)), Nat.mul_add_distr_l.
  rewrite ih; [reflexivity|]. intros u hu. apply scale. now right.
Qed.
End Sums.

Section Comparison.
Context {X Y : Type}.

Lemma transpose (xs : list X) (ys : list Y) (f : X -> Y -> nat) :
  total xs (fun x => total ys (f x)) =
  total ys (fun y => total xs (fun x => f x y)).
Proof.
  induction xs as [|x xs ih]; simpl.
  - symmetry. induction ys; simpl; auto.
  - rewrite total_plus, ih. reflexivity.
Qed.

Lemma compare_total (xs : list X) (f g : X -> nat)
  (le : forall x, In x xs -> f x <= g x) :
  total xs f <= total xs g /\
  (total xs f = total xs g <-> forall x, In x xs -> f x = g x).
Proof.
  induction xs as [|x xs ih]; simpl in *.
  - intuition.
  - specialize (ih (fun u h => le u (or_intror h))).
    pose proof (le x (or_introl eq_refl)) as hx.
    destruct ih as [bound [forward backward]].
    split; [lia|]. split.
    + intros eq u [<-|hu]; [lia|]. apply forward; [lia|assumption].
    + intro all. rewrite (all x (or_introl eq_refl)).
      rewrite (backward (fun u h => all u (or_intror h))). reflexivity.
Qed.

Lemma gap_at (xs : list X) (f g : X -> nat) k
  (le : forall x, In x xs -> f x <= g x) :
  forall x, In x xs -> f x + k <= g x -> total xs f + k <= total xs g.
Proof.
  induction xs as [|a xs ih]; simpl in *; [tauto|].
  pose proof (le a (or_introl eq_refl)) as h.
  assert (t : forall u, In u xs -> f u <= g u) by intuition.
  pose proof (proj1 (compare_total xs f g t)).
  intros x [<-|hx] loss; [lia|]. specialize (ih t x hx loss). lia.
Qed.
End Comparison.

Section Decisions.
Context {A : Type} (first : A) (rest : list A).
Definition available := first :: rest.
Fixpoint pick (v : A -> nat) (xs : list A) : A :=
  match xs with
  | [] => first
  | a :: tail => let b := pick v tail in if v a <=? v b then a else b
  end.
Definition chosen v := pick v rest.
Definition best v := v (chosen v).

Lemma optimal (v : A -> nat) :
  In (chosen v) available /\ forall a, In a available -> best v <= v a.
Proof.
  unfold best, chosen, available. induction rest as [|a xs ih]; simpl.
  - split; [auto|]. intros b [<-|[]]. auto.
  - destruct ih as [inside bound]. simpl in inside, bound.
    destruct (v a <=? v (pick v xs)) eqn:test.
    + apply Nat.leb_le in test. split; [auto|].
      intros b [hb|[<-|hb]]; [|auto|]; apply (Nat.le_trans _ _ _ test); apply bound; auto.
    + apply Nat.leb_gt in test. split; [tauto|].
      intros b [hb|[<-|hb]]; [apply bound;auto|lia|apply bound;auto].
Qed.
End Decisions.

Section Channel.
Context {Y Z A : Type} (ys : list Y) (zs : list Z) (first : A) (rest : list A).
Variable J : Y -> A -> nat.
Variable G : Y -> Z -> nat.
Variable D : nat.
Hypothesis rows : forall y, In y ys -> total zs (G y) = D.

Definition risk := total ys (fun y => best first rest (J y)).
Definition pool z a := total ys (fun y => G y z * J y a).
Definition lower z := total ys (fun y => G y z * best first rest (J y)).
Definition upper z := best first rest (pool z).
Definition grouped := total zs upper.
Definition common z a :=
  In a (available first rest) /\
  forall y, In y ys -> 0 < G y z -> J y a = best first rest (J y).

Lemma baseline : total zs lower = D * risk.
Proof.
  unfold lower, risk.
  rewrite (transpose zs ys (fun z y => G y z * best first rest (J y))).
  transitivity (total ys (fun y => total zs (G y) * best first rest (J y))).
  - generalize ys as indices. intro indices.
    induction indices as [|a tail ih]; [reflexivity|].
    simpl. now rewrite total_scale, ih.
  - apply total_product. exact rows.
Qed.

Lemma compare_action z a (ha : In a (available first rest)) :
  lower z <= pool z a /\ (lower z = pool z a <-> common z a).
Proof.
  unfold lower, pool.
  assert (bound : forall y, In y ys ->
    G y z * best first rest (J y) <= G y z * J y a).
  { intros y _. apply Nat.mul_le_mono_l. exact (proj2 (optimal first rest (J y)) a ha). }
  destruct (compare_total _ _ _ bound) as [le eq]. split; [exact le|].
  rewrite eq. split.
  - intro terms. split; [assumption|].
    intros y hy positive. specialize (terms y hy). nia.
  - intros [_ all] y hy. destruct (Nat.eq_dec (G y z) 0) as [zero|nz].
    + now rewrite zero.
    + now rewrite (all y hy ltac:(lia)).
Qed.

Lemma single z :
  lower z <= upper z /\ (lower z = upper z <-> exists a, common z a).
Proof.
  destruct (optimal first rest (pool z)) as [inside minimal].
  destruct (compare_action z _ inside) as [le eq].
  change (lower z <= upper z) in le.
  split; [exact le|]. split.
  - intro same. exists (chosen first rest (pool z)). now apply eq.
  - intros [a [ha h]]. apply Nat.le_antisymm; [exact le|].
    apply Nat.le_trans with (pool z a); [exact (minimal a ha)|].
    apply Nat.eq_le_incl. symmetry. apply (proj2 (compare_action z a ha)). now split.
Qed.

Theorem loss_and_equality :
  D * risk <= grouped /\
  (D * risk = grouped <-> forall z, In z zs -> exists a, common z a).
Proof.
  rewrite <- baseline. unfold grouped.
  destruct (compare_total zs lower upper (fun z _ => proj1 (single z))) as [le eq].
  split; [assumption|]. rewrite eq. split; intros all z hz.
  - apply (proj2 (single z)). now apply all.
  - apply (proj2 (single z)). now apply all.
Qed.

(* Each candidate decision can fail on a different incoming row.
   The witness is charged only for the decision actually selected. *)
Theorem obstruction z k (hz : In z zs)
  (witness : forall a, In a (available first rest) ->
     exists y, In y ys /\ G y z * best first rest (J y) + k <= G y z * J y a) :
  D * risk + k <= grouped.
Proof.
  rewrite <- baseline. unfold grouped.
  apply (gap_at zs lower upper k (fun u _ => proj1 (single u)) z hz).
  destruct (optimal first rest (pool z)) as [ha _].
  destruct (witness _ ha) as [y [hy gap]].
  unfold lower, upper, best at 2, pool.
  eapply gap_at; [|exact hy|exact gap].
  intros u _. apply Nat.mul_le_mono_l. exact (proj2 (optimal first rest (J u)) _ ha).
Qed.
End Channel.

Print Assumptions optimal.
Print Assumptions baseline.
Print Assumptions loss_and_equality.
Print Assumptions obstruction.

(* The certificate uses the exact joint losses in units of 1/1200. *)
Definition meter := [0;1;2].
Definition messages := [0;1].
Definition losses (table : list (list nat)) y a := nth a (nth y table []) 0.
Definition table0 := [[32;528;140];[64;264;82];[224;88;78]].
Definition table1 := [[76;264;85];[152;132;71];[532;44;144]].
Definition merge01 (y z : nat) :=
  if (if y =? 2 then 1 else 0) =? z then 1 else 0.

Example channel_count y : In y meter -> total messages (merge01 y) = 1.
Proof. intros [<-|[<-|[<-|[]]]]; reflexivity. Qed.

Example control_zero :
  risk meter 0 [1;2] (losses table0) = 174 /\
  grouped meter messages 0 [1;2] (losses table0) merge01 = 174.
Proof. split; reflexivity. Qed.

Example control_one :
  risk meter 0 [1;2] (losses table1) = 191 /\
  grouped meter messages 0 [1;2] (losses table1) merge01 = 200.
Proof. split; reflexivity. Qed.

Example sharp_bound :
  1 * risk meter 0 [1;2] (losses table1) + 9 <=
  grouped meter messages 0 [1;2] (losses table1) merge01.
Proof.
  apply (obstruction meter messages 0 [1;2] (losses table1) merge01 1 channel_count 0 9).
  - now left.
  - intros a [<-|[<-|[<-|[]]]].
    + exists 1. split; [right;now left|simpl;lia].
    + exists 1. split; [right;now left|simpl;lia].
    + exists 0. split; [now left|simpl;lia].
Qed.

Print Assumptions control_zero.
Print Assumptions control_one.
Print Assumptions sharp_bound.
