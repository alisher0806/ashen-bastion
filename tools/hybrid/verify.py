"""Run the unchanged regression assertions with a race-free storage fixture.

The old fixture loaded a fresh game, wrote a saved game, then reloaded. The
fresh game's pagehide autosave overwrote that fixture. Seed storage before any
game script executes instead. This changes test setup only, not game saving.
"""
from pathlib import Path
import runpy

path = Path(__file__).with_name('test.py')
source = path.read_text(encoding='utf-8')
old = """ else:
  p.goto(URL+name+'?test',wait_until='load')
  if storage is not None:p.evaluate('(v)=>{localStorage.clear();for(const [k,s] of Object.entries(v))localStorage.setItem(k,s)}',storage);p.reload(wait_until='load')
"""
new = """ else:
  if storage is not None:
   p.add_init_script('(()=>{localStorage.clear();const values='+json.dumps(storage)+';for(const [k,v] of Object.entries(values))localStorage.setItem(k,v);})()')
  p.goto(URL+name+'?test',wait_until='load')
"""
if old in source:
    assert source.count(old) == 1
    path.write_text(source.replace(old, new, 1), encoding='utf-8')
else:
    assert new in source, 'Unexpected storage fixture; inspect before modifying'
runpy.run_path(str(path), run_name='__main__')
