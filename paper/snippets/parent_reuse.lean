intro V W U _ _ _ _ _ _ T S hT hS
have hTi : Function.Injective T := Solved_N1 V W T hT
have hSi : Function.Injective S := Solved_N1 W U S hS
intro x y hxy
apply hTi
apply hSi
exact hxy