"""AB-003 exact-candidate Chromium integration QA; isolated contexts and test saves."""
import hashlib,json,os,threading,functools,http.server,statistics,time
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'living-horde-results';OUT.mkdir(exist_ok=True)
R={'checks':[],'errors':[],'performance':[],'screenshots':[]}
def check(ok,name,data=None):
 R['checks'].append(dict(name=name,passed=bool(ok),data=data))
 print(('PASS ' if ok else 'FAIL ')+name,flush=True)
 if not ok:raise AssertionError(name+': '+str(data))
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
URL='http://127.0.0.1:'+str(srv.server_port)
base=(ROOT/'baseline.html').read_bytes();head=(ROOT/'index.html').read_bytes()
def blob(x):return hashlib.sha1(b'blob '+str(len(x)).encode()+b'\0'+x).hexdigest()
R['base_blob']=blob(base);R['head_blob']=blob(head);R['sha256']=hashlib.sha256(head).hexdigest()
check(R['base_blob']=='7e0c468fbecf4839e06c47910c7214d69c45bd47','Pinned baseline verified')
check((ROOT/'rebuilt.html').read_bytes()==head,'Reproducible build byte for byte')
def init(p,path):
 p.on('pageerror',lambda e:R['errors'].append(str(e)))
 p.goto(URL+'/'+path+'?test',wait_until='load')
 p.wait_for_function('typeof loaded!=="undefined" && loaded>=names.length && !!window.ABTest && hy.ready',timeout=30000)
 p.evaluate("""()=>{hy.paused=true;let s=DEF(),m=freshMeta();s.mute=true;s.auto=false;s.stage=9;s.wave=4;s.ts=0;s.coins=10000;ABTest.replaceState(s,m);hy.paused=true;st.ws='spawn';st.queue=[];st.spawnT=100;hySync(true);document.getElementById('hyHint')?.remove()}""")
def battle(p,f,n):
 return p.evaluate("""([f,n])=>{
 E=[];PR=[];merging=[];WRS=[];let initial=0;
 // Identical deterministic RNG in baseline and candidate; include elite crawlers.
 const random=Math.random;let seed=123456+f*100+n;Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
 try{for(let i=0;i<n;i++){spawnEnemy('crawler',f);const e=E.at(-1);e.x=230+i%5;e.ly=12+i%4*7;e.sy=LANE0+e.ly;e.dy=e.sy;e.cy=e.sy-5;e.st='walk';e.t=2;e.ph=.123456+i*.013;e.hp=e.max=100+i;e.dmg=3+i/10;e.el=i%7===0;initial+=e.hp;}}finally{Math.random=random;}
 mergeCrowds();const h=E[0];if(!h||h.type!=='horde')return {error:'merge failed',entities:E.length};
 let pooled=h.hp+h.survivors.reduce((a,e)=>a+e.hp,0);
 let result={entities:E.length,count:h.count,initial,pooled,hp:h.hp,max:h.max,dmg:h.dmg,gold:h.gold,survivors:h.survivors.length};
 merging=[];h.x=110;h.vx=110;h.ly=30;h.sy=LANE0+30;h.dy=h.sy;h.vy=h.sy;h.cy=h.sy-18;h.t=2;h.st='wait';h.visibleAge=2;h.vturn=0;h.vhp=1;st.tr=1;st.ws='spawn';
 return result;
 }""",[f,n])
def screenshot(p,name):
 p.screenshot(path=str(OUT/name));R['screenshots'].append(name)
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,executable_path=os.environ.get('BROWSER_EXECUTABLE') or None,args=['--no-sandbox'])
 R['browser']=b.version
 try:
  c=b.new_context(viewport={'width':1366,'height':768});p=c.new_page();init(p,'index.html')
  atlas=p.evaluate("""()=>{let groups=[],bytes=0,hashes=new Set();for(let f=0;f<4;f++)for(let n of LH45_SIZES)for(let v=0;v<3;v++){let a=[];for(let k=0;k<8;k++){let c=IMG[lh45Key(f,n,v,k)],d=c.getContext('2d').getImageData(0,0,c.width,c.height).data,h=2166136261,solid=0,partial=0;for(let i=0;i<d.length;i++){h=Math.imul(h^d[i],16777619);if(i%4===3){if(d[i]===255)solid++;else if(d[i])partial++;}}bytes+=d.length;a.push({hash:h>>>0,solid,partial});hashes.add(h>>>0);}groups.push({f,n,v,frames:a});}return {groups,bytes,unique:hashes.size,keys:Object.keys(LH45_ATLAS).filter(k=>k.startsWith('lh45_')).length}}""")
  R['atlas']=atlas
  check(atlas['keys']==288,'288 cached composite canvases')
  check(atlas['unique']==288,'Every composite frame unique',atlas['unique'])
  for g in atlas['groups']:
   check(len(set(x['hash'] for x in g['frames']))==8 and all(x['solid']>100 and x['partial']==0 for x in g['frames']),f"f{g['f']} size{g['n']} variant{g['v']}: eight opaque-pixel transparent frames")
  layout=p.evaluate("""()=>{let r=[];for(let f=0;f<4;f++)for(let n of LH45_SIZES)for(let v=0;v<3;v++){const c=IMG[lh45Key(f,n,v,0)],u=lh45Layout(f,n,v,c.width,c.height);r.push({f,n,v,count:u.length,layers:new Set(u.map(x=>x.layer)).size,phases:new Set(u.map(x=>x.phase)).size,moving:u.filter(x=>new Set(Array.from({length:8},(_,k)=>JSON.stringify(lh45Pose(f,x,k)))).size>1).length});}return r}""")
  check(all(x['count']==x['n'] and x['layers']==3 and x['phases']>=3 and x['moving']==x['n'] for x in layout),'All 36 layouts have independent motion, 3 layers and exact population')
  bc=b.new_context(viewport={'width':1366,'height':768});bp=bc.new_page();init(bp,'baseline.html')
  for f in range(4):
   for n in (10,15,20):
    a=battle(p,f,n);z=battle(bp,f,n)
    check(a==z and a.get('entities')==1 and a.get('count')==n and a.get('initial')==a.get('pooled'),f'f{f} n{n}: identical merge, HP, damage, rewards and survivor count',{'candidate':a,'baseline':z})
    q=p.evaluate("""()=>{const e=E[0];let names=[],draws=[];for(let k=0;k<8;k++){st.t=2+(k+.1)/LH45_FPS[e.fac];names.push(lh45SpriteName(e,st.t));ctx.imageSmoothingEnabled=true;drawEnemy(e);draws.push(ctx.imageSmoothingEnabled);}return {unique:new Set(names).size,state:e.st,restored:draws.every(Boolean),hp:e.hp,entities:E.length}}""")
    check(q['unique']==8 and q['state']=='wait' and q['restored'] and q['entities']==1 and q['hp']==a['hp'],f'f{f} n{n}: stationary animation, unchanged entity and Canvas state',q)
    s=p.evaluate("""()=>{let e=E[0],old=e.survivors.reduce((v,x)=>v+x.hp,0);E=[];releaseCrowd(e);return {count:E.length,hp:E.reduce((v,x)=>v+x.hp,0),expected:old}}""")
    check(s['count']==a['survivors'] and s['hp']==s['expected'],f'f{f} n{n}: release preserves survivor HP',s)
   battle(p,f,20);p.evaluate('()=>{st.t=3;draw();hySync(true)}');screenshot(p,f'desktop_faction_{f}.png')
  bc.close();c.close()
  for w,h in [(320,568),(390,844),(768,1024),(1366,768),(1920,1080)]:
   c=b.new_context(viewport={'width':w,'height':h},has_touch=w<960,is_mobile=w<600);p=c.new_page();init(p,'index.html');battle(p,3,20)
   q=p.evaluate("""()=>{draw();hySync(true);const a=document.getElementById('hyField').getBoundingClientRect(),c=cv.getBoundingClientRect();return {field:a.toJSON(),canvas:c.toJSON(),overflow:document.documentElement.scrollWidth>innerWidth,brand:document.querySelector('.hy-brand small').textContent}}""")
   check(q['field']['width']>0 and q['field']['height']>0 and not q['overflow'] and 'BATTLEFIELD FIRST' in q['brand'],f'{w}x{h}: Battlefield First renders with horde',q)
   if w==390:screenshot(p,'mobile.png')
   if w in (390,1366):
    perf=p.evaluate("""async()=>{const e=E[0];E=Array.from({length:100},(_,i)=>({...e,fac:i%4,ph:i*.013,count:[10,15,20][i%3],x:65+i%20*12,vx:65+i%20*12,sy:LANE0+i%5*12,dy:LANE0+i%5*12,vy:LANE0+i%5*12}));const times=[],work=[];let last=performance.now();for(let i=0;i<120;i++){await new Promise(requestAnimationFrame);let now=performance.now();times.push(now-last);last=now;st.t+=1/60;let start=performance.now();draw();work.push(performance.now()-start);}times.sort((a,b)=>a-b);work.sort((a,b)=>a-b);return {entities:E.length,drawMedian:work[60],drawP95:work[114],rafP95:times[114],fps:1000/(times.reduce((a,b)=>a+b,0)/times.length)}}""")
    R['performance'].append({'viewport':[w,h],**perf});check(perf['entities']==100 and perf['drawP95']<100,f'{w}: 100 composite render stress under 100ms P95',perf)
   c.close()
  check(not R['errors'],'No uncaught JavaScript errors',R['errors'])
  R['status']='passed'
 except Exception as e:
  R['status']='failed';R['failure']=repr(e);raise
 finally:
  (OUT/'report.json').write_text(json.dumps(R,ensure_ascii=False,indent=2));b.close()
srv.shutdown()
