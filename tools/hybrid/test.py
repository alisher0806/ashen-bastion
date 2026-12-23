"""Chromium regression tests. CI uses HTTP and real localStorage."""
import os,json,threading,functools,shutil,http.server,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hybrid-results';OUT.mkdir(exist_ok=True)
R={'checks':[],'errors':[],'screens':[],'viewports':[]}
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)));threading.Thread(target=server.serve_forever,daemon=True).start()
SHIM=bool(os.environ.get('HY_SANDBOX'));URL=f'http://127.0.0.1:{server.server_port}/'
R['origin']='set_content/storage shim' if SHIM else 'HTTP/real localStorage'
def ck(ok,name,data=None):
 R['checks'].append({'name':name,'pass':bool(ok),'data':data});print(('PASS ' if ok else 'FAIL ')+name,flush=True)
 if not ok:raise AssertionError(name+': '+str(data))
def load(p,baseline=False,storage=None):
 p.set_default_timeout(7000);p.on('pageerror',lambda e:R['errors'].append(str(e)))
 name='baseline.html' if baseline else 'index.html'
 if SHIM:
  p.evaluate("(v)=>Object.defineProperty(window,'localStorage',{configurable:true,value:{d:v||{},getItem(k){return this.d[k]??null},setItem(k,v){this.d[k]=String(v)},removeItem(k){delete this.d[k]},clear(){this.d={}}}})",storage or {})
  html=(ROOT/name).read_text().replace("if(new URLSearchParams(location.search).has('test'))window.ABTest=","window.ABTest=");p.set_content(html,wait_until='load')
 else:
  p.goto(URL+name+'?test',wait_until='load')
  if storage is not None:p.evaluate('(v)=>{localStorage.clear();for(const [k,s] of Object.entries(v))localStorage.setItem(k,s)}',storage);p.reload(wait_until='load')
 p.wait_for_function('!!window.ABTest');p.wait_for_timeout(80)
def fresh(p,rich=True):
 p.evaluate("""rich=>{if(rewardState){revealReward();closeReward()}if(hy.modal)hyCloseModal();if(commandPage)closeCommand();let s=ABTest.newSave(),m=ABTest.newMeta();s.lang='ru';s.mute=true;s.auto=false;s.ts=0;if(rich){s.stage=9;s.wave=4;s.coins=150000;s.lv={wall:11,rifle:12,flame:1,cannon:1,heavy:1,rocket:1,psyker:1,tech:1,beam:5,squad:5};m.best=85;m.shards=50;m.crates=5;m.seals=5}ABTest.replaceState(s,m);hy.paused=true;hy.lastStats='';hy.buyMode=1;hy.dismissedCards=null;hy.preferences.hints={welcome:true,manual:true,sortie:true};document.getElementById('hyHint')?.remove();hyRelabel();hySync(true);adm.speed=1;adm.god=false}""",rich);p.wait_for_timeout(70)
def shot(p,n):p.screenshot(path=str(OUT/n));R['screens'].append(n)
def drag(p,x,y,dy):
 c=p.context.new_cdp_session(p);c.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y,'id':1}]})
 for i in range(1,13):c.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y+dy*i/12,'id':1}]});p.wait_for_timeout(18)
 c.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});p.wait_for_timeout(180);c.detach()
with sync_playwright() as pw:
 exe=os.environ.get('BROWSER_EXECUTABLE') or (shutil.which('chromium') if SHIM else None)
 b=pw.chromium.launch(headless=True,**({'executable_path':exe} if exe else {}),args=['--no-sandbox']);R['browser']=b.version
 try:
  for w,h in [(320,568),(360,800),(390,844),(430,932),(768,1024),(1366,768),(1920,1080)]:
   c=b.new_context(viewport={'width':w,'height':h},has_touch=w<960,is_mobile=w<600);p=c.new_page();load(p);fresh(p)
   g=p.evaluate("""()=>({overflow:document.documentElement.scrollWidth>innerWidth,boxes:['hyHud','hyCombatTools','hyField','hyAbilities','hyUpgradePanel','hyNav'].map(id=>({id,...document.getElementById(id).getBoundingClientRect().toJSON()})),buttons:[...document.querySelectorAll('#hyHud button,#hyCombatTools>button,#hyAbilities>button,#hyNav>button')].map(x=>({w:x.offsetWidth,h:x.offsetHeight,text:x.textContent}))})""");R['viewports'].append({'width':w,'height':h,**g})
   ck(not g['overflow'],f'{w}: no page overflow')
   for x in g['boxes']:ck(x['x']>=-1 and x['right']<=w+1 and x['y']>=-1 and x['bottom']<=h+1,f'{w}: {x["id"]} within screen')
   ck(all(x['w']>=44 and x['h']>=44 for x in g['buttons']),f'{w}: primary hit areas >=44px',g['buttons']);ck(p.locator('.hy-upgrade').count()==16,f'{w}: 16 upgrade cards')
   if w<960:
    heights=[]
    for n in range(3):
     p.evaluate('n=>{hySetSnap(n);hySync(true)}',n);p.wait_for_timeout(60);q=p.evaluate("""()=>({h:hyEl.upgradePanel.offsetHeight,field:hyEl.field.offsetHeight,ok:hyEl.upgradePanel.getBoundingClientRect().bottom<=hyEl.nav.getBoundingClientRect().top+1})""");heights.append(q['h']);ck(q['ok'] and q['field']>=98,f'{w}: snap {n} no overlap')
    ck(heights[0]+4<heights[1] and heights[1]+4<heights[2],f'{w}: distinct snaps',heights)
    p.evaluate('hySetSnap(2)');p.wait_for_timeout(80);q=p.locator('#hyUpgradeScroll').bounding_box();old=p.evaluate('save.lv.rifle');drag(p,q['x']+q['width']*.5,q['y']+q['height']*.8,-min(110,q['height']*.65));ck(p.evaluate('hyEl.list.scrollTop')>25,f'{w}: touch scrolling');ck(p.evaluate('save.lv.rifle')==old,f'{w}: scrolling never buys')
   else:
    p.locator('#hyUpgradeScroll').hover();p.mouse.wheel(0,500);p.wait_for_timeout(150);ck(p.evaluate('hyEl.list.scrollTop')>100 and p.evaluate('scrollY')==0,f'{w}: independent wheel scrolling')
   p.evaluate("""()=>{hyEl.list.scrollTop=0;hySetSnap(innerHeight<650?0:1);hy.paused=false;document.getElementById('hyHint')?.remove();st.ws='spawn';st.queue=[];st.spawnT=100;for(let i=0;i<28;i++){let e=ABTest.spawnTest(i%9===0?'brute':'crawler',i%4);e.x=120+i%12*18;e.ly=5+i%5*10;e.sy=LANE0+e.ly;e.dy=e.sy;e.cy=e.sy-8;e.visibleAge=1;e.enteredAt=0}for(let i=0;i<10;i++)update(1/60);hySync(true);draw()}""");shot(p,f'battle_{w}x{h}.png');p.evaluate('hy.paused=true')
   for k in ['legion','talents','heritage','headquarters']:
    p.evaluate('k=>openCommand(k)',k);q=p.locator('#command').bounding_box();ck(p.locator('#command').is_visible() and q['y']+q['height']<=h-40,f'{w}: {k} screen and nav accessible')
   c.close()
  c=b.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True);p=c.new_page();load(p);fresh(p);p.evaluate("()=>{hySetSnap(2);hyEl.list.scrollTop=200;window.row=hy.rows.get('wall').row}")
  for mode in [1,10,'MAX']:
   q=p.evaluate("""m=>{hy.buyMode=m;hy.lastStats='';hySync(true);let a={lv:save.lv.wall,coins:save.coins,scroll:hyEl.list.scrollTop},quote=hyQuote('wall'),ok=hyBuy('wall');return {ok,quote,a,lv:save.lv.wall,coins:save.coins,scroll:hyEl.list.scrollTop,same:row===hy.rows.get('wall').row}}""",mode)
   ck(q['ok'] and q['lv']==q['a']['lv']+q['quote']['n'] and abs(q['a']['coins']-q['coins']-q['quote']['cost'])<.001,f'Purchase {mode} exact price/levels');ck(q['same'] and abs(q['scroll']-q['a']['scroll'])<=1,f'Purchase {mode} stable DOM/scroll')
  fresh(p);p.evaluate('hySetSnap(2)');btn=p.locator('[data-buy=rifle]');btn.scroll_into_view_if_needed();q=btn.bounding_box();old=p.evaluate('save.lv.rifle');p.mouse.move(q['x']+20,q['y']+20);p.mouse.down();p.wait_for_timeout(780);p.mouse.up();p.wait_for_timeout(80);v=p.evaluate('save.lv.rifle');ck(v>old+1,'Hold purchase repeats');p.wait_for_timeout(300);ck(p.evaluate('save.lv.rifle')==v,'Hold stops on release')
  fresh(p);p.evaluate('hySetSnap(2)');p.locator('[data-buy=rifle]').scroll_into_view_if_needed();q=p.locator('[data-buy=rifle]').bounding_box();old=p.evaluate('save.lv.rifle');drag(p,q['x']+20,q['y']+40,-80);ck(p.evaluate('save.lv.rifle')==old,'Swipe starting on purchase does not buy')
  fresh(p,False);p.evaluate('hySetSnap(2)');ck(p.locator('[data-upgrade=rocket]').count()==1 and p.locator('[data-buy=rocket]').is_disabled(),'Locked upgrades visible with disabled purchase');ck(bool(p.locator('[data-upgrade=rocket] .hy-lockreason').inner_text()),'Lock reason provided')
  p.evaluate("()=>{save.lv={wall:1,rifle:25,flame:16,cannon:11,heavy:11,rocket:1,psyker:0,tech:0,beam:1,squad:1};save.coins=100000;layout();hySync(true)}");ck(p.evaluate("hyQuote('flame').n===0"),'Capacity gate respected')
  fresh(p,False);p.evaluate("()=>{save.stage=2;save.coins=2000;hySetSnap(2);hySync(true)}");p.locator('[data-buy=hire]').click();p.wait_for_timeout(100);ck(p.locator('#hyModal [data-choice]').count()==2,'Recruit has two choices');p.locator('#hyModal [data-choice="0"]').click();ck(p.evaluate('unlocked()')==1,'Recruit updates real class')
  p.evaluate('()=>{rollCards();hySync(true)}');ck(p.locator('#hyModal').is_visible(),'Talent popup appears');ck(p.locator('#hyModal').get_attribute('data-mode')=='choices','Choice dialog uses dedicated styling');layout=p.evaluate("""()=>({width:innerWidth,items:[...document.querySelectorAll('#hyModal .hy-choice')].map(b=>({x:b.getBoundingClientRect().x,right:b.getBoundingClientRect().right,height:b.getBoundingClientRect().height,icon:b.querySelector('.hy-choice-symbol')?.getBoundingClientRect().x,text:b.querySelector('.hy-choice-copy')?.getBoundingClientRect().x}))})""");ck(len(layout['items'])==3 and all(v['x']>=0 and v['right']<=layout['width'] and v['height']<=120 for v in layout['items']),'Three compact talent choices fit mobile width',layout);ck(len({round(v['text']) for v in layout['items']})==1 and len({round(v['icon']) for v in layout['items']})==1,'Talent sprites and text share aligned columns');p.locator('#hyModal .hy-modal-head button').click();ck(not p.locator('#hyModal').is_visible(),'Talent popup closes');ck(p.locator('#hyNav .hy-badge').filter(has_text='!').is_visible(),'Pending talent badge');p.evaluate("openCommand('talents')");p.locator('#command .ui-primary').click();p.locator('#hyModal [data-choice="0"]').click();ck(p.evaluate("st.ws!=='cards'"),'Talent can reopen and apply')
  fresh(p);features=p.evaluate('HY_FEATURES.map(f=>({id:f[0],group:f[4]}))');R['features']=features
  for f in features:
   p.evaluate('g=>openCommand(g)',f['group']);p.locator('[data-feature="'+f['id']+'"]').click();ck(p.locator('#hyModal:not([hidden]) .hy-modal-body>*').count()+p.locator('#command:not([hidden]) .command-content>*').count()>0,'Feature route '+f['id']);p.evaluate('()=>{if(hy.modal)hyCloseModal();if(commandPage)closeCommand()}')
  fresh(p);p.evaluate('hy.paused=false');p.locator('#hyCombatTools button').nth(0).click();p.locator('#hyModal .hy-choice').first.click();ck(p.evaluate('!!st.manual&&!controlledSortie()'),'Garrison control');ck(p.locator('#hyManual').is_visible() and not p.locator('#hyUpgradePanel').is_visible(),'Manual replaces mobile panel');p.locator('#hyExitManual').click();ck(p.locator('#hyUpgradePanel').is_visible(),'Return to upgrades');p.locator('#hyCombatTools button').nth(0).click();ck(p.locator('#hyManual').is_visible(),'Restore manual controls');p.locator('#hyCombatTools button').nth(2).click();ck(not p.evaluate('!!st.manual'),'Return to auto')
  p.evaluate('()=>{hy.paused=true;st.cd[0]=0;useSkill(0);r4Sorties(1.8);hySync(true)}');p.locator('#hyCombatTools button').nth(1).click();p.locator('#hyModal .hy-choice:not([disabled])').first.click();ck(p.evaluate('!!controlledSortie()'),'Sortie control');p.evaluate('hy.paused=false');q=p.locator('#hyJoystick').bounding_box();x,y=q['x']+q['width']/2,q['y']+q['height']/2;old=p.evaluate('controlledSortie().x');p.mouse.move(x,y);p.mouse.down();p.mouse.move(x+27,y,steps=5);p.wait_for_timeout(240);p.mouse.up();ck(p.evaluate('controlledSortie().x')>old,'Joystick moves warrior');q=p.locator('#hyFire').bounding_box();p.mouse.move(q['x']+30,q['y']+30);p.mouse.down();p.wait_for_timeout(100);ck(p.evaluate('st.fireId!==null'),'Sword held input');p.mouse.up();ck(p.evaluate('st.fireId===null'),'Sword release');shot(p,'manual_sortie_mobile.png');p.evaluate('hy.paused=true');p.locator('#hyCombatTools button').nth(2).click()
  q=p.locator('#hyAbilities button').nth(1).bounding_box();p.mouse.move(q['x']+20,q['y']+20);p.mouse.down();p.wait_for_timeout(560);p.mouse.up();ck(p.locator('#hyModal .hy-floor').count()==1,'Hold ability description');p.locator('#hyModal .hy-modal-head button').click()
  p.locator('#hySettings').click();p.locator('#hyModal .hy-settings-row').filter(has_text='Язык').locator('button').click();ck(p.locator('#hyModalTitle').inner_text()=='Settings','English settings');p.locator('#hyModal .hy-settings-row').filter(has_text='Language').locator('button').click();p.locator('#hyModal .hy-modal-head button').click()
  p.evaluate("openMeta('crates')");p.get_by_role('button',name='Открыть сундук',exact=True).click();ck(p.locator('#rewardOverlay').is_visible(),'Chest overlay');p.locator('#rewardOverlay button').click();ck(p.locator('#rewardOverlay button').inner_text()=='Закрыть','Chest reveal');shot(p,'reward_mobile.png');p.locator('#rewardOverlay button').click();ck(p.evaluate("metaPage==='crates'&&commandPage==='meta'"),'Reward restores screen');p.evaluate('closeCommand()')
  p.locator('#hySettings').click();p.once('dialog',lambda d:d.accept('0806'));p.locator('#hyModal .hy-settings-row').filter(has_text='Тестирование').locator('button').click();ck(p.evaluate("commandPage==='debug'"),'Admin password');p.locator('#command .debug-grid button').first.click();p.locator('#command .debug-grid button').first.click();ck(p.evaluate("commandPage==='debug'"),'Admin repeated actions')
  p.evaluate('closeCommand()');fresh(p);p.evaluate('()=>{hySetSnap(2);hy.buyMode=10;hyPref();save.coins=12345;save.lv.rifle=17;save.stage=8;save.wave=6;persist();metaPersist()}');saved=p.evaluate("({ab2_save:localStorage.getItem('ab2_save'),ab2_account_v20:localStorage.getItem('ab2_account_v20'),ab_hybrid_ui_v1:localStorage.getItem('ab_hybrid_ui_v1')})");c2=b.new_context(viewport={'width':390,'height':844});p2=c2.new_page();load(p2,storage=saved);ck(p2.evaluate('save.coins===12345&&save.lv.rifle===17&&save.stage===8&&save.wave===6'),'Save-load progression');ck(p2.evaluate('hy.snap===2&&hy.buyMode===10'),'UI preferences separate');c2.close()
  cb=b.new_context();base=cb.new_page();load(base,True)
  compare="""()=>{ABTest.setSimulating(true);let s=ABTest.newSave(),m=ABTest.newMeta();s.mute=true;s.auto=true;s.stage=4;s.wave=4;s.lv.wall=18;s.lv.rifle=16;s.lv.squad=11;s.lv.beam=10;s.lv.flame=8;s.lv.cannon=8;ABTest.replaceState(s,m);let seed=123456;const old=Math.random;Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};try{for(let i=0;i<1200;i++)ABTest.update(1/60);const {save,st,E,WRS}=ABTest.state();return JSON.stringify({lv:save.lv,coins:save.coins,wave:save.wave,stage:save.stage,wall:st.wall,ws:st.ws,over:st.over,E:E.map(e=>[e.type,e.x,e.hp,e.st]),WRS:WRS.map(w=>[w.x,w.hp,w.life]),career:save.career})}finally{Math.random=old;ABTest.setSimulating(false)}}"""
  ck(base.evaluate(compare)==p.evaluate(compare),'Identical seeded 20-second battle to Reforged');cb.close()
  # Focused regression: the controlled sortie is not restricted to the AI front line.
  fresh(p)
  movement=p.evaluate("""()=>{save.mute=true;hy.paused=false;st.ws='spawn';st.queue=[];st.spawnT=100;
    st.cd[0]=0;useSkill(0);r4Sorties(2);const w=WRS.find(x=>!x.drop&&!x.evac);
    if(!w)return {error:'No sortie spawned'};w.life=200;w.hp=Math.max(w.hp,100);
    st.manual=w.key;st.showUpgrades=false;w.sw=0;w.atk=100;w.x=SORTIE_FRONT-10;
    st.joy={active:true,dx:40,dy:0};for(let i=0;i<160;i++)r4Sorties(1/60);
    const beyond=w.x>SORTIE_FRONT+5;
    for(let i=0;i<250;i++)r4Sorties(1/60);
    const right=w.x,edge=W-18;st.joy.dx=-40;
    for(let i=0;i<700;i++)r4Sorties(1/60);
    const left=w.x;
    st.manual=null;st.joy=null;w.x=W+30;r4Sorties(1/60);
    return {beyond,right,left,edge,auto:w.x,front:SORTIE_FRONT,leftBound:WALLX+30};
  }""")
  ck('error' not in movement and movement['beyond'] and abs(movement['right']-movement['edge'])<1.1 and abs(movement['left']-18)<1.1,'Controlled sortie crosses front line and reaches both screen edges',movement)
  ck(movement['auto']<=movement['front']+0.01 and movement['auto']>=movement['leftBound']-0.01,'AI sorties keep original range',movement)
  shake=p.evaluate("""()=>{hy.preferences.shake=true;const samples=[...Array(500)].map((_,i)=>hyShakeOffset(i/60,.5));const max=Math.max(...samples.flat().map(Math.abs));hy.preferences.shake=false;hyPref();return {max,disabled:[hyShakeOffset(.1,.5),hyShakeOffset(.5,.9)],persisted:JSON.parse(localStorage.getItem(HY_UI_KEY)).shake}}""")
  ck(shake['max']<=2.401 and shake['max']>.25 and all(v==[0,0] for v in shake['disabled']) and shake['persisted'] is False,'Shake bounded, fully disabled, preference saved',shake)
  p.locator('#hySettings').click()
  ck(p.locator('#hyModal .hy-settings-row').filter(has_text='Тряска камеры').count()==1,'Shake option visible in settings')
  p.locator('#hyModal .hy-settings-row').filter(has_text='Тряска камеры').locator('button').click()
  ck(p.evaluate('hy.preferences.shake===true && JSON.parse(localStorage.getItem(HY_UI_KEY)).shake===true'),'Settings toggle works and persists')
  p.locator('#hyModal .hy-modal-head button').click()
  perf=p.evaluate("""()=>{hy.paused=true;let s=ABTest.newSave(),m=ABTest.newMeta();s.mute=true;s.stage=14;s.wave=9;for(const k in s.lv)s.lv[k]=50;ABTest.replaceState(s,m);st.ws='spawn';st.spawnT=1000;st.queue=[];for(let i=0;i<180;i++){let e=ABTest.spawnTest(i%11===0?'brute':'crawler',i%4);e.x=80+i%15*18;e.ly=i%50;e.visibleAge=1;e.hp*=30;e.max=e.hp}const times=[];for(let i=0;i<90;i++){const t=performance.now();update(1/60);hySync(true);draw();times.push(performance.now()-t)}times.sort((a,b)=>a-b);return {entities:180,frames:90,median_ms:times[45],p95_ms:times[85],finite:Number.isFinite(st.wall)&&E.every(e=>Number.isFinite(e.hp))}}""");R['performance']=perf;ck(perf['finite'],'Stress scene finite',perf);c.close();ck(not R['errors'],'No JavaScript exceptions',R['errors']);R['status']='passed'
 except Exception as e:R['status']='failed';R['failure']=str(e);R['traceback']=traceback.format_exc();raise
 finally:
  (OUT/'ui-tests.json').write_text(json.dumps(R,ensure_ascii=False,indent=2));print(json.dumps({'status':R['status'],'checks':len(R['checks']),'failure':R.get('failure'),'performance':R.get('performance')}));b.close();server.shutdown()
