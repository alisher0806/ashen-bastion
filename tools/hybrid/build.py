from pathlib import Path
import hashlib, json, sys
ROOT=Path(__file__).resolve().parent
base=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent.parent/'baseline.html'
out=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT.parent.parent/'index.html'
s=base.read_text(encoding='utf-8');before=s
assert 'const HY_UI_KEY=' not in s,'Build from Reforged baseline only'
b=s.encode();sha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
assert sha=='2d5f53ca436af7257e8edf137df5cebda62fe37f',sha
changes=[]
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b,1);changes.append(a[:80])
def function_range(text,name):
 start=text.index('function '+name+'(');a=text.index('{',start);depth=1;i=a+1;quote=None;escape=False
 while depth:
  c=text[i]
  if quote:
   if escape:escape=False
   elif c=='\\':escape=True
   elif c==quote:quote=None
  elif c in "'\"`":quote=c
  elif c=='{':depth+=1
  elif c=='}':depth-=1
  i+=1
 return start,i
def fn(name,new):
 a,b=function_range(s,name);rep(s[a:b],new)
rep('<title>Ashen Bastion 4.0 - Reforged</title>','<title>Ashen Bastion 4.1 - Ashen Hybrid</title>')
rep('<body>\n<canvas','<body>\n<div id="hyShell"></div><div id="legacyUI" hidden>\n<canvas')
rep('<section id="command" class="command" hidden aria-label="Bastion command"></section>','</div>\n<section id="command" class="command" hidden aria-label="Bastion command"></section>\n<section id="hyModal" hidden role="dialog" aria-modal="true" aria-labelledby="hyModalTitle"></section>\n<div id="hyNotice" hidden role="status" aria-live="polite"></div>')
rep('</style>',(ROOT/'style.css').read_text()+'\n</style>')
rep('let sc=1;','let sc=1,hyView={scale:1,x:0,y:0,dpr:1};')
fn('fit', '''function fit(){const field=document.getElementById('hyField');if(!field)return;const r=field.getBoundingClientRect();if(r.width<=0||r.height<=0)return;const dpr=Math.min(window.devicePixelRatio||1,2),scale=Math.min(r.width/360,r.height/304);hyView={scale,x:(r.width-360*scale)/2,y:(r.height-304*scale)/2-92*scale,dpr};sc=scale*dpr;const w=Math.max(1,Math.round(r.width*dpr)),h=Math.max(1,Math.round(r.height*dpr));if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h;}cv.style.width=r.width+'px';cv.style.height=r.height+'px';}''')
fn('pt',"function pt(e){const r=cv.getBoundingClientRect();return [(e.clientX-r.left-hyView.x)/hyView.scale,(e.clientY-r.top-hyView.y)/hyView.scale];}")
a,b=function_range(s,'draw');old=s[a:b];cut=old.index('  r4DrawEvacuations();')+len('  r4DrawEvacuations();');new=old[:cut]
new=new.replace('ctx.setTransform(sc,0,0,cv.height/H,0,0);ctx.imageSmoothingEnabled=false;', '''ctx.setTransform(1,0,0,1,0,0);ctx.fillStyle='#101318';ctx.fillRect(0,0,cv.width,cv.height);
 const bg=BIO[st.loc],ambient=ctx.createLinearGradient(0,0,0,cv.height);ambient.addColorStop(0,bg.sky[0]);ambient.addColorStop(.72,bg.sky[1]);ambient.addColorStop(1,bg.gnd[2]);ctx.fillStyle=ambient;ctx.fillRect(0,0,cv.width,cv.height);ctx.globalAlpha=.28;ctx.imageSmoothingEnabled=false;ctx.drawImage(FAR[st.loc],0,cv.height*.35,cv.width,cv.height*.45);ctx.globalAlpha=.45;ctx.drawImage(GND[st.loc],0,cv.height*.82,cv.width,cv.height*.18);ctx.globalAlpha=1;
 ctx.setTransform(sc,0,0,sc,hyView.x*hyView.dpr,hyView.y*hyView.dpr);ctx.imageSmoothingEnabled=false;ctx.save();ctx.beginPath();ctx.rect(0,92,W,304);ctx.clip();''')
new+='''
 if(st.manual&&!controlledSortie()){const q=SOL.find(x=>x.key===st.manual);if(q){ctx.strokeStyle='#E5B65A';ctx.lineWidth=1;ctx.strokeRect(q.x-9,q.y-23,20,25);ctx.globalAlpha=.38;ctx.beginPath();ctx.moveTo(q.x+17,q.y-10);ctx.lineTo(q.x+17+310*Math.cos(st.angle),q.y-10+310*Math.sin(st.angle));ctx.stroke();ctx.globalAlpha=1;}}
 if(st.bannerT>0){ctx.globalAlpha=smooth(st.bannerT*2)*smooth((2.2-st.bannerT)*5);label(st.banner,W/2,150,16,st.bannerC,'center',700,320);ctx.globalAlpha=1;}
 if(welcome){ctx.globalAlpha=Math.min(1,welcome.t);label(T('welcome')+' +'+fmt(welcome.g),180,182,12,'#E5B65A','center',650,320);ctx.globalAlpha=1;}
 ctx.restore();
}'''
rep(old,new)
a=s.index("cv.addEventListener('pointerdown',e=>{");b=s.index("document.addEventListener('visibilitychange'",a)
rep(s[a:b],'''cv.addEventListener('pointerdown',hyWorldPointer,{passive:false});
cv.addEventListener('pointermove',e=>{if(st.drag!==e.pointerId)return;e.preventDefault();setBeam(pt(e)[0]);},{passive:false});
const endDrag=e=>{if(st.drag===e.pointerId){st.drag=null;persist();}};
for(const event of ['pointerup','pointercancel','lostpointercapture'])cv.addEventListener(event,endDrag);
''')
fn('openCommand', '''function openCommand(page){if(rewardState)return;if(hy.modal)hyCloseModal();hyClearInputs();hy.menu=false;hyEl.tacticsMenu.hidden=true;hyEl.tactics.setAttribute('aria-expanded','false');if(commandPage){const old=command.querySelector('.command-content');if(old)hy.scrolls.set(hy.currentPageKey,old.scrollTop);}else commandOpener=document.activeElement;const alias={army:'legion',growth:'heritage',worldHub:'headquarters',rewards:'headquarters'};page=alias[page]||page;commandPage=page;commandSlot=0;command.hidden=false;hy.currentPageKey=page+(page==='meta'?':'+metaPage:'');hyVisit(page==='meta'?metaPage:page);hyEl.workspace.inert=true;sfx('click');renderCommand(hy.scrolls.get(hy.currentPageKey)||0);hySync(true);command.querySelector('.command-exit')?.focus();}''')
fn('closeCommand', '''function closeCommand(){if(rewardState)return;const body=command.querySelector('.command-content');if(body)hy.scrolls.set(hy.currentPageKey,body.scrollTop);command.hidden=true;commandPage=null;hyEl.workspace.inert=false;st.menu=null;hyClearInputs();sfx('click');hySync(true);if(commandOpener instanceof HTMLElement&&commandOpener.isConnected&&!commandOpener.closest('[hidden]'))commandOpener.focus();else cv.focus();}''')
fn('renderCommand','function renderCommand(scroll=0){hyRenderCommand(scroll);}')
fn('openFloors','function openFloors(){hyFloors();}')
fn('syncBattleUI','function syncBattleUI(force=false){if(hy.ready)hySync(force);}')
fn('setQuickOpen',"function setQuickOpen(open,focus=false){quickOpen=false;if(hy.ready){hy.menu=!!open;hyEl.tacticsMenu.hidden=!hy.menu;hyEl.tactics.setAttribute('aria-expanded',String(hy.menu));}}")
a=s.index("document.addEventListener('keydown',event=>{");b=s.index('\nfunction commandIcon',a)
rep(s[a:b],'''document.addEventListener('keydown',event=>{if(rewardState){if(event.key==='Escape'){event.preventDefault();if(rewardState.revealed)closeReward();else revealReward();}else if(event.key==='Tab'){event.preventDefault();rewardState.close.focus();}}});''')
rep('if(!difficultyPending&&!adm.open&&!st.menu&&!commandPage&&!rewardState){','if(!difficultyPending&&!adm.open&&!st.menu&&!commandPage&&!rewardState&&!hy.paused&&!hy.modalBlock&&!document.hidden){')
rep('    syncBattleUI();\n    animateUnits(dt);','    hySync();\n    animateUnits(dt);')
rep('if(commandPage||rewardState)return;const key=e.key.length===1?','if(commandPage||rewardState||hy.modal||hy.paused)return;const key=e.key.length===1?')
rep('rewardOverlay.hidden=false;command.inert=true;cv.inert=true;','rewardOverlay.hidden=false;hySetInert(true);cv.inert=true;')
rep('rewardOverlay.replaceChildren();command.inert=false;cv.inert=false;','rewardOverlay.replaceChildren();hySetInert(!!hy.modal);cv.inert=false;')
js='\n'.join((ROOT/f).read_text() for f in ['i18n.js','runtime.js','menus.js'])
rep('// Run the real fixed-step engine on isolated synthetic loadouts;',js+'\n// Run the real fixed-step engine on isolated synthetic loadouts;')
rep('r4Migrate();reset(false);initBattleUI();syncBattleUI(true);','r4Migrate();reset(false);hyBuildShell();')
rep('window.ABTest={setSimulating:',"window.ABTest={Hybrid:{state:()=>hy,refs:()=>hyEl,sync:hySync,buy:hyBuy,quote:hyQuote,stat:hyStat,snap:hySetSnap,limits:hyPanelLimits,open:openCommand,meta:openMeta,close:closeCommand,modal:hyOpenModal,closeModal:hyCloseModal,choose:hyShowChoices,manual:hySelectControl,controls:hyControlPicker,exitManual:hyLeaveManual,floors:hyFloors,features:HY_FEATURES,settings:hySettings,resize:fit,pause:hyPause,point:(x,y)=>({x:cv.getBoundingClientRect().x+hyView.x+x*hyView.scale,y:cv.getBoundingClientRect().y+hyView.y+y*hyView.scale}),key:HY_UI_KEY,legacyBuy:buyUpgrade,legacyUpgrades:visibleUpgrades,layout},setSimulating:")
# UX-only manual sortie bounds and deterministic, low-amplitude camera feedback.
rep('w.x=Math.max(WALLX+30,Math.min(SORTIE_FRONT,w.x));w.ly=Math.max(4,Math.min(LANEH-4,w.ly));',
    'w.x=manual?Math.max(18,Math.min(W-18,w.x)):Math.max(WALLX+30,Math.min(SORTIE_FRONT,w.x));w.ly=Math.max(4,Math.min(LANEH-4,w.ly));')
rep('const amp=Math.min(1,Math.max(0,st.shake)*3)*1.6;\\n   const sx=Math.sin(t*55)*amp,sy=Math.sin(t*71)*amp*0.55;',
    'const [sx,sy]=hyShakeOffset(t,st.shake);')
protected=['DEF','difficulty','retryRelief','hpScale','dmgScale','unitDmg','rifleDmg','flameDmg','cannonDmg','wallMax','beamDps','wHP','wDmg','sortieCD','starMul','r4Power','r4Health','r4Bonus','r4UpgradePrice','update','damage','dot','ignite','onKill','killCheck','spawnEnemy','startWave','buildWave','waveDone','r4WaveQueue','enemyGold','rewardGold','buyUpgrade','hireUnit','pickCard','useSkill','skillCD','specialAttack','r4Director','r4Migrate','r4CompleteRebirth','persist','metaPersist','fmt','startSide','finishSide','claimExpedition','setReserve','loadPreset']
checked={}
for name in protected:
 if 'function '+name+'(' in before:
  a,b=function_range(before,name);x,y=function_range(s,name);assert before[a:b]==s[x:y],name;text=s[x:y]
 else:
  x=next(l for l in before.splitlines() if l.startswith('const '+name+'='));y=next(l for l in s.splitlines() if l.startswith('const '+name+'='));assert x==y,name;text=y
 checked[name]=hashlib.sha256(text.encode()).hexdigest()
out.write_text(s,encoding='utf-8');results=out.parent/'hybrid-results';results.mkdir(exist_ok=True)
report={'baseline_blob':sha,'protected_functions':checked,'patch_count':len(changes),'ui_changes':changes,'sha256':hashlib.sha256(s.encode()).hexdigest()}
(results/'integrity.json').write_text(json.dumps(report,indent=2));print('Built',len(s.encode()),'bytes;',len(checked),'protected systems unchanged')
