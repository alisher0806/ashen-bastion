from pathlib import Path
from playwright.sync_api import sync_playwright
import json, os, sys, hashlib
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'test-results';OUT.mkdir(exist_ok=True)
HTML=(ROOT/'index.html').read_text(encoding='utf-8')
assert 'const R4_VERSION=4;' in HTML, 'Reforged build missing'
HTML=HTML.replace("if(new URLSearchParams(location.search).has('test'))window.ABTest=",'window.ABTest=')
SHIM="window.__s=new Map();Object.defineProperty(window,'localStorage',{value:{getItem:k=>window.__s.get(k)||null,setItem:(k,v)=>window.__s.set(k,String(v)),removeItem:k=>window.__s.delete(k)}});window.requestAnimationFrame=()=>0;"
FUNCTIONAL=r'''()=>{const A=ABTest,checks=[];function ok(x,msg){if(!x)throw Error(msg);checks.push(msg)};A.setSimulating(true);let {save:s,meta:m,st}=A.state();s.mute=true;s.lang='ru';
 ok(document.getElementById('difficultyGate').hidden,'no difficulty gate');ok(s.difficulty==='campaign','one campaign');
 for(const [n,v] of [[1000,'1K'],[1500,'1.5K'],[1e6,'1M'],[1e9,'1B'],[1e12,'1T'],[1e15,'1Qa'],[1e18,'1Qi']])ok(A.fmt(n)===v,'format '+n);
 for(const w of [1,5,10,15,20,80,140,201]){s.stage=Math.floor((w-1)/10)+1;s.wave=(w-1)%10+1;A.reset(false);const q=A.buildWave().flat();ok(w%10===0?q.includes('titan'):w%5===0?q.includes('champion'):!q.includes('titan')&&!q.includes('champion'),'boss schedule '+w)};
 s.stage=1;s.wave=1;A.reset(false);let e=A.spawnTest('crawler',0),hp=e.hp;A.damage(e,1e8,true);A.dot(e,1e8,true);ok(e.hp===hp,'offscreen immune to shot and dot');e.x=320;A.r4VisibleTick(e,.15);A.damage(e,1e8);ok(e.hp===hp,'entry grace');A.r4VisibleTick(e,.2);A.damage(e,1);ok(e.hp<hp,'on-screen takes damage');
 for(const l of [1,10,50,100,150,200]){s.lv.wall=l;s.lv.rifle=l;ok(A.wallMax()<1e6&&A.rifleDmg()<1e6,'grounded stats level '+l)};
 s.lv.wall=s.lv.rifle=s.lv.squad=1;s.auto=false;A.reset(false);let x=A.state();x.st.cd[0]=0;A.useSkill(0);ok(x.WRS.length===2,'two deployed');for(let i=0;i<100;i++)A.update(1/60);let w=A.state().WRS[0];ok(w&&!w.drop,'capsule lands');ok(A.r4Select(w),'select sortie');const x0=w.x;let st1=A.state().st;st1.joy={active:true,dx:30,dy:0};A.r4Sorties(.3);ok(w.x>x0,'joystick movement');st1.joy=null;const target=A.spawnTest('brute',0);target.x=w.x+20;target.ly=w.ly;target.sy=322+w.ly;target.cy=target.sy-13;target.visibleAge=1;const h=target.hp;A.setManualFire(123);for(let i=0;i<40;i++)A.r4Sorties(1/60);ok(target.hp<h,'manual sword hit');A.setManualFire(null);w.life=.01;A.r4Sorties(.03);ok(w.evac&&A.state().st.evacs.length===1,'ship summoned on timeout');ok(A.state().st.manual===null,'control safely released');for(let i=0;i<360;i++)A.r4Sorties(1/60);ok(!A.state().WRS.some(z=>z.key===w.key),'extraction removes soldier');ok(!A.state().st.evacs.length,'ship departs');
 s=A.state().save;s.stage=9;s.wave=1;s.career.kills=123;s.coins=999;s.lv.rifle=55;const retained=JSON.stringify(A.state().meta.cards);A.reset(false);ok(A.r4Draft(),'draft opens');const ids=A.state().meta.rebirthDraft.ids.slice();ok(ids.length===3&&new Set(ids).size===3,'three unique contracts');A.r4Draft();ok(A.state().meta.rebirthDraft.ids.join()===ids.join(),'draft cannot reroll');for(const c of A.contracts)ok(c.bonus!==c.cost,'separate axes '+c.id);ok(!A.r4CompleteRebirth('fake'),'reject outside draft');const seal=A.state().meta.seals;ok(A.r4CompleteRebirth(ids[0]),'select contract');ok(A.state().save.stage===1&&A.state().save.lv.rifle===1&&A.state().save.cycleCard===ids[0],'new cycle applied');ok(A.state().save.career.kills===123&&JSON.stringify(A.state().meta.cards)===retained,'persistent collection preserved');ok(A.state().meta.seals===seal+2,'rebirth reward once');ok(!A.r4CompleteRebirth(ids[0]),'repeat confirm blocked');
 s=A.state().save;for(const k in s.lv)s.lv[k]=20;A.reset(false);s.cycleCard=null;const rifle=A.rifleDmg(),wall=A.wallMax(),hpS=A.wHP();s.cycleCard='bloodsteel';ok(Math.abs(A.rifleDmg()/rifle-1.25)<1e-8,'literal contract damage');s.cycleCard='gilded';ok(Math.abs(A.wallMax()/wall-.82)<1e-8,'contract fortification cost');s.cycleCard='siege';ok(Math.abs(A.wHP()/hpS-.75)<1e-8,'contract sortie health cost');s.cycleCard=null;
 A.setAdapt(10000);ok(A.adaptiveFactor()<=1.35,'director has bounded HP');A.setAdapt(0);
 return checks;}'''
OLD={'stage':14,'wave':5,'difficulty':'chaos','coins':2500000,'lv':{'wall':150,'rifle':130,'flame':120,'cannon':110,'heavy':70,'rocket':45,'psyker':30,'tech':20,'beam':130,'squad':120},'career':{'waves':134,'kills':50000,'bosses':13,'beamKills':6000,'hordes':300,'upgrades':500,'quests':{'first':True},'ranks':{'1':True}},'run':{'perk':{'pact':1},'corr':10},'adapt':120}
REPORT={'functional':[], 'browser':{},'snapshots':[], 'progression':[], 'errors':[]}

def new_page(browser,old=None,width=390,height=844):
    page=browser.new_page(viewport={'width':width,'height':height},device_scale_factor=2,is_mobile=True,has_touch=True)
    page.on('pageerror',lambda e:REPORT['errors'].append(str(e)))
    shim=SHIM
    if old is not None:shim+="window.__s.set('ab2_save',"+json.dumps(json.dumps(old))+');'
    page.set_content(HTML.replace('<script>','<script>'+shim+'</script><script>',1))
    page.wait_for_timeout(180)
    page.evaluate("ABTest.state().save.lang='ru';ABTest.state().save.mute=true")
    return page

with sync_playwright() as p:
    args={'headless':True,'args':['--no-sandbox']}
    if os.environ.get('CHROMIUM_PATH'):args['executable_path']=os.environ['CHROMIUM_PATH']
    browser=p.chromium.launch(**args)
    page=new_page(browser)
    REPORT['functional']=page.evaluate(FUNCTIONAL)
    page.close()
    page=new_page(browser)
    page.evaluate("()=>{const A=ABTest,s=A.state().save;s.stage=5;s.wave=5;s.lv.wall=15;s.lv.rifle=25;s.lv.squad=20;s.auto=false;A.reset(false);const st=A.state().st;st.pt=100;st.cd[0]=0;A.useSkill(0);for(let i=0;i<100;i++)A.update(1/60);A.draw();}")
    pos=page.evaluate("()=>{const w=ABTest.state().WRS[0],r=document.querySelector('canvas').getBoundingClientRect();return {x:r.x+w.x*r.width/360,y:r.y+(322+w.ly-18)*r.height/640};}")
    page.touchscreen.tap(pos['x'],pos['y']);page.wait_for_timeout(200);page.evaluate('ABTest.draw()')
    assert page.evaluate('!!ABTest.controlledSortie()'),'real touch selection'
    page.screenshot(path=str(OUT/'manual-sortie.png'))
    page.evaluate("()=>{const A=ABTest;A.state().st.manual=null;for(const w of A.state().WRS){w.life=.01;A.r4Evacuate(w);}for(let i=0;i<110;i++)A.r4Sorties(1/60);A.draw();}")
    page.screenshot(path=str(OUT/'evacuation.png'))
    page.evaluate('ABTest.state().save.stage=9;ABTest.state().save.wave=1;ABTest.reset(false);ABTest.r4Draft()')
    assert page.locator('.r4-contract').count()==3,'three rendered cards'
    assert not page.evaluate("document.querySelector('.command-content').scrollWidth>document.querySelector('.command-content').clientWidth"),'horizontal overflow'
    page.screenshot(path=str(OUT/'rebirth-cards.png'))
    page.close();page=new_page(browser,OLD)
    migration=page.evaluate("()=>{const A=ABTest,s=A.state().save,coins=s.coins;A.r4Migrate();return {stage:s.stage,wave:s.wave,wallLevel:s.lv.wall,wall:A.wallMax(),coins:s.coins,same:coins===s.coins,adapt:s.adapt,backup:!!localStorage.getItem('ab4_backup_save'),schema:s.schemaVersion,difficulty:s.difficulty,kills:s.career.kills};}")
    assert migration['stage']==14 and migration['wallLevel']==150 and migration['same'] and migration['backup'] and migration['wall']<1e6 and migration['adapt']==0,migration
    migrated=page.evaluate('JSON.parse(localStorage.getItem("ab2_save"))')
    page.close();page=new_page(browser,migrated)
    assert page.evaluate('ABTest.state().save.coins')==migration['coins'],'idempotent reload migration'
    page.evaluate('ABTest.draw()');page.screenshot(path=str(OUT/'migrated-game.png'))
    screens=['cards','skillcards','specializations','legions','relics','research','scout','legacy','legacyShop','crates','expeditions','adapt','achievements','rush','daily','guide','sortie']
    for name in screens:
        page.evaluate('(name)=>ABTest.openMeta(name)',name)
        assert page.locator('.command-content').count()==1,name
    page.evaluate('ABTest.state().meta.crates=3;ABTest.openMeta("crates");ABTest.openCrates(1);ABTest.revealReward();')
    assert page.locator('#rewardOverlay').is_visible()
    page.get_by_role('button',name='Закрыть',exact=True).click()
    assert not page.locator('#rewardOverlay').is_visible()
    page.set_viewport_size({'width':844,'height':390});page.evaluate('ABTest.openMeta("legacy");ABTest.r4Draft()')
    page.screenshot(path=str(OUT/'landscape-cards.png'))
    REPORT['browser']={'touch':True,'migration':migration,'screens':screens,'rewardPopup':True,'portraitAndLandscape':True}
    page.close();page=new_page(browser)
    page.evaluate('ABTest.setSimulating(true)')
    REPORT['snapshots']=page.evaluate("""()=>{const A=ABTest,out=[];for(const [wave,level] of [[20,12],[40,25],[80,45],[140,75],[200,110],[220,130],[140,150]]){let s=A.newSave(),m=A.newMeta();s.mute=true;s.stage=Math.floor((wave-1)/10)+1;s.wave=(wave-1)%10+1;for(const k in s.lv)s.lv[k]=level;s.auto=true;A.replaceState(s,m);const st=A.state().st;let i=0;for(;i<10800&&!st.over&&((s.stage-1)*10+s.wave)===wave;i++)A.update(1/60);if(!Number.isFinite(st.wall)||A.state().E.some(e=>!Number.isFinite(e.hp)))throw Error('nonfinite');out.push({wave,level,seconds:Math.round(i/60),result:st.over?'loss':((s.stage-1)*10+s.wave)>wave?'win':'timeout',wall:Math.round(A.wallMax()),hp:st.wall/A.wallMax(),life:st.lifeAvg});}return out;}""")
    assert not any(x['result']=='timeout' for x in REPORT['snapshots']),'snapshot timeout'
    # A simple automated strategy spends only enemy/wave earnings, not admin gold.
    # It approximates upgrade choice; this is not proof of human balance.
    page.evaluate("""()=>{const A=ABTest;s=A.newSave();s.mute=true;A.replaceState(s,A.newMeta());window.agentShop=()=>{const {save:s,st,SOL}=A.state();if(st.over)return;const n=(s.stage-1)*10+s.wave,ids=['flame','cannon','heavy','rocket','psyker','tech'],gates=[5,15,30,50,75,105],prices=[350,1600,5500,14000,32000,65000];let u=ids.filter(k=>s.lv[k]>0).length;if(u<6&&n>=gates[u]&&s.coins>=prices[u]&&SOL.length<Math.min(20,(3+Math.floor((s.lv.wall-1)/5))*4)){s.coins-=prices[u];s.lv[ids[u]]=1;}const weights={wall:st.wall/A.wallMax()<.6?1.3:.65,rifle:1,beam:.85,squad:.8,flame:1.1,cannon:.8,heavy:1,rocket:.9,psyker:.7,tech:.7};const opts=Object.keys(s.lv).filter(k=>s.lv[k]>0).map(k=>({k,score:s.lv[k]/(weights[k]||1),cost:A.r4UpgradePrice(k)})).sort((a,b)=>a.score-b.score);let bought=0;for(const o of opts){if(s.coins<o.cost)continue;const old=A.wallMax();s.coins-=o.cost;s.lv[o.k]++;if(o.k==='wall')st.wall+=A.wallMax()-old;if(++bought>=2)break;}if(st.ws==='cards'&&st.cards){const i=st.cards.findIndex(c=>!c.cur);A.pickCard(i>=0?i:0);}};}""")
    for batch in range(22):
        rows=page.evaluate("""()=>{const A=ABTest,out=[];for(let j=0;j<10;j++){const {save:s,st}=A.state(),wave=(s.stage-1)*10+s.wave;let t=0;for(;t<10800&&!st.over&&((s.stage-1)*10+s.wave)===wave;t++){if(t%60===0)agentShop();A.update(1/60);}if(!Number.isFinite(st.wall)||!Number.isFinite(s.coins))throw Error('nonfinite progression');const r={wave,seconds:Math.round(t/60),result:st.over?'loss':((s.stage-1)*10+s.wave)>wave?'win':'timeout',levels:{...s.lv},coins:Math.round(s.coins),life:st.lifeAvg,hp:st.wall/A.wallMax()};out.push(r);if(st.over)A.reset(true);if(r.result==='timeout')break;}return out;}""")
        REPORT['progression'].extend(rows)
        print('Batch',batch,'wave',rows[-1]['wave'],'losses',sum(x['result']=='loss' for x in rows),flush=True)
        if any(x['result']=='timeout' for x in rows):break
    assert not REPORT['errors'],REPORT['errors']
    assert not any(x['result']=='timeout' for x in REPORT['progression']),'progression timeout'
    assert max(x['wave'] for x in REPORT['progression'])>=140,'agent did not finish campaign'
    browser.close()
REPORT['html_sha256']=hashlib.sha256((ROOT/'index.html').read_bytes()).hexdigest()
(OUT/'results.json').write_text(json.dumps(REPORT,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'functional':len(REPORT['functional']),'screens':len(REPORT['browser']['screens']),'progression_attempts':len(REPORT['progression']),'max_wave':max(x['wave'] for x in REPORT['progression']),'losses':sum(x['result']=='loss' for x in REPORT['progression']),'errors':REPORT['errors']},ensure_ascii=False))
