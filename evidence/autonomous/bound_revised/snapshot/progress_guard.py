"""Blocks exact repeated lookups only; never decides mathematical impossibility."""
class LookupGuard:
 def __init__(self):self.seen=set()
 def reserve(self,action,query):
  if action not in {'search','inspect'}:return True
  key=(action,query)
  if key in self.seen:return False
  self.seen.add(key);return True
