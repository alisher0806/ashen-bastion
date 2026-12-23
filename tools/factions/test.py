"""Browser verification of visual-only faction roster for Ashen Bastion 4.2."""
import json, pathlib, threading, functools, http.server, shutil, os
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[2]
OUT=ROOT/'factions-results'
OUT.mkdir(exist_ok=True)
class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
result={'checks':[],'errors':[],'screenshots':[]}
def test(name,good,details=None):
 result['checks'].append({'name':name,'passed':bool(good),'details':details})
 print(('PASS' if good else 'FAIL')+' '+name,flush=True)
 if not good:raise AssertionError(name+': '+str(details))
try:
 with sync_playwright() as pw:
  exe=os.environ.get('BROWSER_EXECUTABLE') or shutil.which('chromium')
  browser=pw.chromium.launch(headless=True,args=['--no-sandbox'],**({'executable_path':exe} if exe else {}))
  page=browser.new_page(viewport={'width':1280,'height':900})
  page.on('pageerror',lambda err:result['errors'].append(str(err)))
  page.goto(f'http://127.0.0.1:{srv.server_port}/index.html?test',wait_until='load')
  page.wait_for_function('!!window.ABTest')
  d=page.evaluate("""()=>({count:Object.keys(IMG).filter(x=>x.startsWith('ab42_')).length,small:AB42_SMALL.length,medium:AB42_MEDIUM.length,factions:AB42_FACTIONS.map(x=>x.name),bits:AB42_FACTIONS.every((f,i)=>!!IMG['ab42_'+i+'_titan_2_2']&&!!IMG['ab42_'+i+'_champion_0_1']),distinct:AB42_FACTIONS.map((_,i)=>IMG['ab42_'+i+'_scout_0_1'].toDataURL()).length})""")
  test('Four distinct world factions',len(d['factions'])==4,d)
  test('128 prebaked sprites, eight minor and five elite roles',d['count']==128 and d['small']==8 and d['medium']==5,d)
  test('Four bosses with extra visual variations',d['bits'],d)
  d2=page.evaluate("""()=>{const roles=[...new Set([...AB42_SMALL,...AB42_MEDIUM]),'champion','titan'];return roles.map(k=>({role:k,registered:AB42_FACTIONS.every((_,i)=>IMG['ab42_'+i+'_'+k+'_0_1']?.width>0),animated:IMG['ab42_3_'+k+'_0_1']?.toDataURL()!==IMG['ab42_3_'+k+'_0_2']?.toDataURL()}))}""")
  test('All faction archetypes have renderable frames',all(x['registered'] for x in d2),d2)
  test('Animated walking frames are distinct',sum(x['animated'] for x in d2)>=8,d2)
  page.evaluate("""()=>{st.ws='spawn';st.queue=[];st.spawnT=1e6;E=[];st.shake=0;hy.paused=true;const facs=[0,1,2,3];for(const fac of facs){for(let i=0;i<7;i++){const type=i===6?'titan':i===5?'champion':i===4?'brute':'crawler';spawnEnemy(type,fac);const e=E.at(-1);e.x=110+(fac*58)+(i%2)*16;e.ly=8+(i%4)*12;e.sy=LANE0+e.ly;e.dy=e.sy;e.cy=e.sy-ET[type].h/2;e.t=4;e.visibleAge=4}}draw()}""")
  test('Twenty-eight simultaneous enemies from four factions render',page.evaluate('E.length')==28)
  for name,fac in [('swarm',0),('orcs',1),('cult',2),('necrotech',3)]:
   page.evaluate("""fac=>{E=[];for(let i=0;i<18;i++){const type=i%9===0?'titan':i%5===0?'champion':i%4===0?'brute':'crawler';spawnEnemy(type,fac);const e=E.at(-1);e.x=92+i%9*28;e.ly=6+Math.floor(i/9)*33;e.sy=LANE0+e.ly;e.dy=e.sy;e.cy=e.sy-ET[type].h/2;e.t=4;e.visibleAge=4;}draw()}""",fac)
   path=OUT/f'{name}_battle.png'
   page.screenshot(path=str(path))
   result['screenshots'].append(str(path.relative_to(ROOT)))
   test('Battle render: '+name,path.stat().st_size>10000)
  test('No browser exceptions',not result['errors'],result['errors'])
  page.set_viewport_size({'width':390,'height':844})
  page.evaluate("""()=>{E=[];spawnEnemy('titan',3);let e=E.at(-1);e.x=230;e.ly=23;e.sy=LANE0+e.ly;e.dy=e.sy;e.cy=e.sy-30;e.visibleAge=3;e.t=3;draw()}""")
  path=OUT/'necrotech_mobile.png';page.screenshot(path=str(path));result['screenshots'].append(str(path.relative_to(ROOT)))
  test('Mobile visual screenshot',path.stat().st_size>10000)
  browser.close()
  result['status']='passed'
finally:
 (OUT/'visual-tests.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
 srv.shutdown()
