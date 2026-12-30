intro h
have hi : Function.Injective (0 : ℝ →ₗ[ℝ] ℝ) := h 0 (by simp)
have he : (0 : ℝ) = 1 := hi (by simp)
norm_num at he