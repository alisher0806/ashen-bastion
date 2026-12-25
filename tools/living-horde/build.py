"""AB-003: build from the immutable Pixel Clarity 4.4 baseline."""
from pathlib import Path
import sys, hashlib
base=Path(sys.argv[1]).read_bytes()
assert hashlib.sha1(b'blob '+str(len(base)).encode()+b'\0'+base).hexdigest()=='7e0c468fbecf4839e06c47910c7214d69c45bd47','Wrong baseline blob'
s=base.decode('utf8')
mod=Path(__file__).with_name('living_horde.js').read_text(encoding='utf8')
def rep(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
rep('ab43Install();','ab43Install();\n\n'+mod)
rep('name=ab43SpriteName(e,fr,legacyName),im=IMG[name]',"name=(e.type==='horde'||e.count)?lh45SpriteName(e,t):ab43SpriteName(e,fr,legacyName),im=IMG[name]")
# Keep the original composite footprint, render path, health bar and pixel sampling.
s=s.replace("n.startsWith('ab44_horde_')","(n.startsWith('ab44_horde_')||n.startsWith('lh45_'))")
s=s.replace("name.startsWith('ab44_horde_')","(name.startsWith('ab44_horde_')||name.startsWith('lh45_'))")
assert s.count("n.startsWith('lh45_')")==1 and s.count("name.startsWith('lh45_')")==2
# Existing wall pile artwork is retained for unmerged climbers only. A merged
# horde already has its own animated composite and must not be covered twice.
rep("e.fac===fac&&e.st==='climb'&&e.hp>0);if(pile.length<3)", "e.fac===fac&&e.st==='climb'&&e.hp>0&&e.type!=='horde'&&!e.count);if(pile.length<3)")
Path(sys.argv[2]).write_bytes(s.encode('utf8'))
print('AB-003 built',len(s.encode('utf8')),'bytes')
