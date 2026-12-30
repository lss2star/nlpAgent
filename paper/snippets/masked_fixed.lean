intro V W U _ _ _ _ _ _ T S hT hS x y h
change S (T x) = S (T y) at h
apply L2 V x y
apply L3 V W U T S hT hS (x - y)
rw [map_sub, map_sub, h, sub_self]