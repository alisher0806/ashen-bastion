"""Idempotent UI-only release refinements."""
from pathlib import Path
root=Path(__file__).resolve().parent
path=root/'runtime.js';s=path.read_text()
old="return [82,Math.min(max,Math.max(140,innerHeight*.30)),Math.min(max,innerHeight*.65)];"
new="return [82,Math.min(82+(max-82)*.65,Math.max(140,innerHeight*.30)),Math.min(max,innerHeight*.65)];"
if old in s:s=s.replace(old,new)
else:assert new in s,'Unexpected resize implementation'
path.write_text(s)
print('UI refinement applied: three distinct panel positions on small portrait screens')
