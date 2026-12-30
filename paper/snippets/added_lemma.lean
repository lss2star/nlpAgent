intro V W _ _ _ _ T hT
intro x y hxy
have hzero : T (x - y) = 0 := by
  rw [map_sub, hxy, sub_self]
have hsub : x - y = 0 := hT (x - y) hzero
exact sub_eq_zero.mp hsub