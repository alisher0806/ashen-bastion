// Ashen Bastion 4.0: one campaign, grounded progression, finite sorties.
const R4_VERSION=4;
const R4_COST={wall:24,rifle:18,flame:30,cannon:42,beam:28,squad:38,heavy:32,rocket:36,psyker:34,tech:30};
const R4_CONTRACTS=[
 {id:'bloodsteel',name:['Bloodsteel oath','Клятва стали'],good:['Army damage +25%','Урон армии +25%'],bad:['Enemy gold -20%','Золото за врагов -20%'],bonus:'damage',cost:'income',damage:1.25,gold:.80,icon:'i_sword'},
 {id:'gilded',name:['Gilded march','Золотой марш'],good:['Enemy gold +30%','Золото за врагов +30%'],bad:['Bastion health -18%','Здоровье бастиона -18%'],bonus:'income',cost:'fortress',gold:1.30,wall:.82,icon:'coin'},
 {id:'vanguard',name:['Last drop','Последний десант'],good:['Sortie damage +30%, time +20%','Урон десанта +30%, время +20%'],bad:['Bastion healing -25%','Лечение бастиона -25%'],bonus:'sortie',cost:'healing',sortie:1.30,duration:1.20,healing:.75,icon:'w0a'},
 {id:'beacon',name:['Beacon covenant','Завет маяка'],good:['Beam damage +35%','Урон луча +35%'],bad:['Garrison attack speed -10%','Скорострельность гарнизона -10%'],bonus:'beam',cost:'tempo',beam:1.35,tempo:.9,icon:'i_beam'},
 {id:'citadel',name:['Walking citadel','Живая цитадель'],good:['Bastion health +25%','Здоровье бастиона +25%'],bad:['New class recruitment +25% cost','Открытие нового класса дороже на 25%'],bonus:'fortress',cost:'recruitment',wall:1.25,hire:1.25,icon:'i_aegis'},
 {id:'ritual',name:['Forbidden rite','Запретный ритуал'],good:['Skill cooldowns -18%','Перезарядка навыков -18%'],bad:['Upgrade prices +15%','Цена улучшений +15%'],bonus:'skills',cost:'upgrades',cooldown:.82,upgrade:1.15,icon:'i_curse'},
 {id:'siege',name:['Siege covenant','Осадный договор'],good:['Sniper and rocket damage +30%','Урон снайпера и ракетчика +30%'],bad:['Sortie health -25%','Здоровье десантников -25%'],bonus:'artillery',cost:'sortieHP',artillery:1.30,sortieHP:.75,icon:'i_bomb'},
 {id:'ironrain',name:['Iron rain','Железный дождь'],good:['Rifle and heavy damage +25%','Урон стрелка и пулемётчика +25%'],bad:['Enemy ranged damage +20%','Дальнобойные враги наносят +20% урона'],bonus:'rifles',cost:'enemyArtillery',rifles:1.25,ranged:1.20,icon:'tro1'}
];
const R4_FALLBACK={};
function r4Contract(){return R4_CONTRACTS.find(c=>c.id===save.cycleCard)||R4_FALLBACK;}
function r4Mod(k){return r4Contract()[k]??1;}
function r4Safe(n){return Number.isFinite(n)?Math.max(0,Math.min(1e90,n)):0;}
function r4Tail(n){return Math.pow(1+Math.max(0,n-199)/70,2.5);}
function r4Power(level){const n=Math.max(0,Math.min(1e6,level)-1);return (1+.09*n+.0048*n*n)*r4Tail(n);}
function r4Health(level){const n=Math.max(0,Math.min(1e6,level)-1);return (100+32*n+1.75*n*n)*r4Tail(n);}
function r4Bonus(k,garrison=true){
 let b=(metaUnit(k)-1)+(starMul(k)-1)+.35*!!PK('pact');
 if(garrison)b+=.06*Math.min(5,save.stock.forge||0)+(save.stock.ammo?.25:0)+(st?.drive>0?.25:0);
 b+=k==='flame'?.2*PK('inferno'):k==='cannon'?.2*PK('overwatch'):k==='heavy'?.16*PK('spinmaster'):k==='rocket'?.20*PK('warhead'):k==='psyker'?.16*PK('conduit'):k==='squad'?.25*PK('shock')+.3*!!PK('banner'):k==='beam'?.3*PK('lum')+.18*PK('capacitor')+.65*!!PK('maw'):0;
 // Diminishing returns inside one bonus group. Cycle contracts remain literal multipliers.
 let result=1+b/(1+Math.max(0,b)/2.2);const c=r4Contract();
 result*=c.damage||1;if(k==='squad')result*=c.sortie||1;if(k==='beam')result*=c.beam||1;if(['cannon','rocket'].includes(k))result*=c.artillery||1;if(['rifle','heavy'].includes(k))result*=c.rifles||1;
 return result;
}
function r4UpgradePrice(k,l=save.lv[k]){const n=Math.max(0,l);return Math.max(1,Math.round((R4_COST[k]||30)*(1+.14*n+.017*n*n)*Math.pow(1+Math.max(0,n-199)/80,1.5)*(1-.06*Math.min(3,PK('forgecraft')))*r4Mod('upgrade')));}
function r4Visible(e){const d=ET[e.type];return !e.dead&&e.hp>0&&e.x<=W-Math.max(14,d.h*.5)&&e.x>=-30;}
function r4Hittable(e){return r4Visible(e)&&(e.visibleAge||0)>=.30;}
function r4VisibleTick(e,dt){if(r4Visible(e)){e.visibleAge=(e.visibleAge||0)+dt;if(e.enteredAt==null)e.enteredAt=st.t;}}
function r4Sample(e){if(e.released||e.enteredAt==null||ET[e.type].boss||(!ET[e.type].small&&!e.count))return;
 const age=Math.max(.01,Math.min(30,e.visibleAge||st.t-e.enteredAt));const weight=e.count?Math.min(4,e.count/5):1;
 for(let i=0;i<weight;i++){st.lifeAvg=st.lifeSamples?st.lifeAvg*.88+age*.12:age;st.lifeSamples=(st.lifeSamples||0)+1;}st.lastLifeSample=st.t;
 st.visibleKills=(st.visibleKills||0)+weight;
}
function r4Director(dt,spawning){
 st.adaptClock=(st.adaptClock||0)+dt;if(st.adaptClock<1)return;const step=st.adaptClock;st.adaptClock=0;
 if(idxNow()<10){setAdapt(0);st.adaptMode=local(['learning','обучение']);return;}
 const living=E.filter(e=>r4Visible(e)&&!ET[e.type].air),near=living.filter(e=>e.x<WALLX+55).reduce((s,e)=>s+Math.min(4,e.count||1),0),hp=st.wall/wallMax();
 const leak=Math.max(0,(st.waveDamage||0)-(st.adaptLastDamage||0))/wallMax();st.adaptLastDamage=st.waveDamage||0;
 const oldest=living.filter(e=>ET[e.type].small||e.count).reduce((m,e)=>Math.max(m,e.visibleAge||0),0);let rate=0;
 if(hp<.45||near>=8||leak>.04)rate=-.07;else if(hp<.7||near>=4||oldest>10)rate=-.035;
 else if(st.lifeSamples>=6&&st.t-st.lastLifeSample<4){if(st.lifeAvg<2.4&&spawning)rate=.022;else if(st.lifeAvg>5)rate=-.018;}
 setAdapt((save.adapt||0)+rate*step);st.adaptMode=local(rate>0?['pressure rising','натиск растёт']:rate<0?['pressure easing','натиск снижается']:['steady','стабильно']);
}
function r4WaveQueue(){
 if(save.side?.kind==='rush')return [['titan']];const n=idxNow(),w=save.wave,rand=waveRandom(),q=[],threat=save.adapt||0;
 const count=Math.min(146,42+Math.floor(n*.55)+(w-1)*2),medium=Math.min(14,1+Math.floor(n/11)+Math.floor((w-1)/4));
 let types=n<10?['brute']:n<20?['brute','runner','spitter']:n<35?['bulwark','runner','spitter','reaver']:['bulwark','mortar','guardian','necromancer','phantom','suicide','siege'];
 if(regionRule())types=types.concat(regionRule().types);if(n>25&&threat>.55)types.push('guardian','necromancer');
 for(let i=0;i<count;i+=7){const end=Math.min(count,i+7);if(i===21&&w===5)q.push(['champion']);if(i===21&&w===10)q.push(['titan']);
  const heavies=Math.floor(end*medium/count)-Math.floor(i*medium/count);for(let j=0;j<heavies;j++)q.push([types[Math.floor(rand()*types.length)]]);
  const p=Array.from({length:end-i},()=> 'crawler');if(n>2&&i%21===14)p[p.length-1]='bat';if(n>18&&i%28===0)p[p.length-1]='mite';q.push(p);
 }
 if(waveEvent()==='rare')q.push(['guardian']);if(waveEvent()==='ambush')q.push(['runner','runner','runner']);return q;
}
function r4BossInit(e){
 if(e.type==='titan'){e.overlord=!save.side&&(idxNow()+1)%20===0;if(e.overlord){e.hp*=1.3;e.max=e.hp;e.dmg*=1.1;}e.pulseT=7;e.siegeCast=0;}
 if(e.type==='champion'){e.pulseT=5;e.el=true;}
}
function r4BossTick(e,dt){if(!r4Hittable(e))return;
 if(e.type==='champion'){e.pulseT-=dt;if(e.pulseT<=0){e.pulseT=6;e.sp*=1.04;for(const w of WRS)if(!w.evac&&Math.abs(w.x-e.x)<44){w.hp-=e.dmg*2;w.fl=.15;}burst(e.x,e.cy,['#ffaf62','#ffe0a5'],10,70,12);}}
 if(e.type==='titan'&&idxNow()>=19){if(e.siegeCast>0){e.siegeCast-=dt;if(e.siegeCast<=0)PR.push({k:'spit',x:e.x-6,y:e.cy,t:0,dur:1.1,dmg:e.dmg*2.4,source:'titan',col:'#ffb45e'});}else{e.siegeShot=(e.siegeShot??6)-dt;if(e.siegeShot<=0){e.siegeShot=8;e.siegeCast=1;burst(e.x,e.cy,['#ffb45e','#fff3cc'],8,25,4);}}}
 if(e.type==='titan'&&e.overlord&&e.phase>=2){e.pulseT-=dt;if(e.pulseT<=0){e.pulseT=7;st.strikes.push({x:e.x,t:0});for(const w of WRS)if(!w.evac&&Math.abs(w.x-e.x)<55)w.hp-=e.dmg*1.5;spawnEnemy('runner',e.fac);}}
}
function sortieDuration(){return Math.min(24,(15+(PK('banner')?2:0)+(meta.spec.squad==='utility'?3:0))*r4Mod('duration'));}
function controlledSortie(){return WRS.find(w=>w.key===st.manual&&!w.gone&&!w.evac&&w.hp>0&&!w.drop)||null;}
function r4Select(w){if(!w||w.evac||w.drop||w.hp<=0)return false;stopHold();st.manual=w.key;st.showUpgrades=false;st.joy=null;st.fireId=null;st.drag=null;st.combo=0;return true;}
function r4ClearControl(w){if(st.manual===w.key){st.manual=null;st.joy=null;st.fireId=null;st.showUpgrades=false;st.keys?.clear();}}
function r4Evacuate(w){if(w.evac||w.gone)return;st.evacs??=[];let f=st.evacs.find(f=>f.t<.65);if(!f){f={id:++st.evacSeq,t:0,x:Math.max(140,Math.min(W-65,w.x)),y:170,targets:[]};st.evacs.push(f);}f.targets.push(w.key);w.evac=f.id;w.walk=false;w.sw=0;w.life=0;r4ClearControl(w);}
function r4KillSortie(w){if(w.gone)return;r4ClearControl(w);w.gone=true;if(PK('martyr'))explode(w.x,LANE0+w.ly-8,25,wDmg()*2,false);else burst(w.x,LANE0+w.ly-8,['#c2303c','#727b90'],9,55,15);}
function r4Sorties(dt){
 st.evacs??=[];for(const f of st.evacs)f.t+=dt;st.evacs=st.evacs.filter(f=>f.t<5.3);
 for(const w of WRS){
  if(w.hp<=0){r4KillSortie(w);continue;}
  if(w.evac){const f=st.evacs.find(f=>f.id===w.evac);if(!f||f.t>=3.4)w.gone=true;continue;}
  if(w.drop>0){w.drop=Math.max(0,w.drop-dt);if(!w.drop){w.impact=.65;st.shake=Math.max(st.shake,.35);for(const e of E)if(r4Hittable(e)&&!ET[e.type].air&&!e.under&&Math.hypot(e.x-w.x,e.cy-(LANE0+w.ly-10))<45)damage(e,wDmg()*2);burst(w.x,LANE0+w.ly,['#ffd9a0','#ff8844','#70778b'],20,100,20);}continue;}
  if(st.ws==='spawn'||st.ws==='clear')w.life=Math.max(0,w.life-dt);if(w.life<=0){r4Evacuate(w);continue;}
  w.impact=Math.max(0,(w.impact||0)-dt);w.fl=Math.max(0,(w.fl||0)-dt);w.atk-=dt;const manual=w.key===st.manual&&!st.showUpgrades,wy=LANE0+w.ly;
  let tg=null,dist=Infinity;for(const e of E){if(!r4Hittable(e)||ET[e.type].air||e.under||!['walk','wait'].includes(e.st)||e.x>SORTIE_FRONT+25)continue;const d=Math.abs(e.x-w.x)+Math.abs(e.sy-wy)*2+WRS.filter(o=>o!==w&&o.tg===e).length*34;if(d<dist){tg=e;dist=d;}}
  w.tg=tg;w.walk=false;
  if(w.sw>0){const before=w.sw;w.sw=Math.max(0,w.sw-dt);if(before>.32&&w.sw<=.32){let hits=0;for(const e of E){if(!r4Hittable(e)||ET[e.type].air||e.under||Math.abs(e.x-w.x)>35||Math.abs(e.sy-wy)>23)continue;if((e.x-w.x)*(w.facing||1)<-7)continue;damage(e,wDmg()*(manual?1.5:1)*(hits?.65:1));e.eng=Math.max(e.eng,.25);hits++;if(hits>=(manual?3:2))break;}if(hits){st.shake=Math.max(st.shake,.18);burst(w.hitX,w.hitY,['#fff3d2','#ffbf58'],12,100,20);if(manual){st.combo=Math.min(10,st.combo+1);st.comboT=4;}}sfx('clash');}}
  else if((manual?st.fireId!=null:tg&&Math.abs(tg.x-w.x)<24&&Math.abs(tg.sy-wy)<23)&&w.atk<=0){w.atk=manual?.76:.92;w.sw=.58;w.facing=manual?(w.facing||1):Math.sign(tg.x-w.x)||1;w.hitX=w.x+w.facing*26;w.hitY=wy-17;}
  else if(manual){const j=st.joy;let dx=j?.active?j.dx||0:0,dy=j?.active?j.dy||0:0;if(st.keys){dx+=(st.keys.has('d')||st.keys.has('ArrowRight')?30:0)-(st.keys.has('a')||st.keys.has('ArrowLeft')?30:0);dy+=(st.keys.has('s')||st.keys.has('ArrowDown')?30:0)-(st.keys.has('w')||st.keys.has('ArrowUp')?30:0);}const l=Math.max(30,Math.hypot(dx,dy));if(Math.abs(dx)+Math.abs(dy)>4){w.x+=dx/l*65*dt;w.ly+=dy/l*38*dt;w.walk=true;if(Math.abs(dx)>4)w.facing=Math.sign(dx);}}
  else{const dest=tg?Math.min(SORTIE_FRONT,tg.x-15):st.ws==='pause'?FLAME_LIMIT+(Math.floor(w.lane/17)%3-1)*17:SORTIE_FRONT-(Math.floor(w.lane/17)%2)*18,ly=tg?Math.max(w.lane-6,Math.min(w.lane+6,tg.ly)):w.lane;const dx=dest-w.x,dy=ly-w.ly;w.walk=Math.abs(dx)>1||Math.abs(dy)>1;w.x+=Math.sign(dx)*Math.min(Math.abs(dx),48*dt);w.ly+=Math.sign(dy)*Math.min(Math.abs(dy),30*dt);if(tg)w.facing=Math.sign(tg.x-w.x)||1;}
  w.x=Math.max(WALLX+30,Math.min(SORTIE_FRONT,w.x));w.ly=Math.max(4,Math.min(LANEH-4,w.ly));
 }
 for(let i=0;i<WRS.length;i++)for(let j=i+1;j<WRS.length;j++){const a=WRS[i],b=WRS[j];if(a.evac||b.evac||a.drop||b.drop||a.gone||b.gone)continue;const dx=b.x-a.x,dy=b.ly-a.ly;if(Math.abs(dx)<21&&Math.abs(dy)<14){const push=(14-Math.abs(dy))*.5,sgn=dy?Math.sign(dy):(i%2?1:-1);a.ly=Math.max(4,Math.min(LANEH-4,a.ly-sgn*push));b.ly=Math.max(4,Math.min(LANEH-4,b.ly+sgn*push));}}
 WRS=WRS.filter(w=>!w.gone);
}
function r4DrawEvacWarrior(w){const f=st.evacs?.find(f=>f.id===w.evac);if(!f)return;const u=smooth((f.t-1.4)/1.7),y=mix(LANE0+w.ly,f.y+20,u),a=1-u*u;ctx.save();ctx.globalAlpha=a;ctx.translate(w.x,y);ctx.scale(1-u*.55,1-u*.35);imgB('w'+(w.loc%4)+'i',0,0,SORTIE_SCALE,1);ctx.restore();}
function r4MakeShip(){const c=cvs(96,36),x=c.getContext('2d');const r=(a,b,w,h,color)=>{x.fillStyle=color;x.fillRect(a,b,w,h);};const poly=(pts,col)=>{x.fillStyle=col;x.beginPath();pts.forEach(([a,b],i)=>i?x.lineTo(a,b):x.moveTo(a,b));x.closePath();x.fill();};
 poly([[0,22],[11,14],[27,14],[34,7],[39,3],[57,3],[63,9],[70,14],[85,14],[96,22],[91,27],[69,27],[64,32],[31,32],[26,27],[5,27]],'#101321');
 poly([[4,21],[14,16],[27,17],[35,10],[63,10],[70,17],[83,16],[91,21],[86,24],[69,23],[62,28],[33,28],[26,23],[9,24]],'#263f79');
 poly([[29,18],[37,8],[59,8],[67,18],[62,24],[34,24]],'#3d61a0');r(39,5,18,4,'#729ac7');r(37,11,23,8,'#101321');r(40,11,16,5,'#729ac7');r(41,11,14,3,'#a3deef');r(48,11,2,6,'#263f79');
 r(11,16,12,3,'#729ac7');r(73,16,12,3,'#729ac7');r(6,23,18,2,'#687284');r(72,23,18,2,'#687284');r(30,24,36,3,'#b88739');r(32,24,12,1,'#edc369');r(52,24,12,1,'#edc369');
 r(18,12,8,14,'#101321');r(20,13,4,11,'#687284');r(70,12,8,14,'#101321');r(72,13,4,11,'#687284');r(17,26,10,5,'#17264c');r(69,26,10,5,'#17264c');r(19,27,6,3,'#a3deef');r(71,27,6,3,'#a3deef');r(20,27,4,1,'#e5f9ff');r(72,27,4,1,'#e5f9ff');r(39,29,18,4,'#101321');r(42,31,12,2,'#a3deef');r(33,19,3,3,'#b88739');r(60,19,3,3,'#b88739');return c;}
let r4Ship=null;
function r4DrawEvacuations(){if(!st.evacs?.length)return;if(!r4Ship)r4Ship=r4MakeShip();for(const f of st.evacs){const arrive=smooth(f.t/1.2),leave=smooth((f.t-3.65)/1.5),x=mix(W+65,f.x,arrive)-leave*(f.x+85),y=f.y-26*(1-arrive)-leave*35,opacity=arrive*(1-leave),beam=smooth((f.t-1.05)/.45)*(1-smooth((f.t-3.15)/.55));
 ctx.save();ctx.globalAlpha=opacity;
 if(beam>0){for(const id of f.targets){const w=WRS.find(w=>w.key===id);if(!w)continue;const foot=LANE0+w.ly;const g=ctx.createLinearGradient(x,y+20,w.x,foot);g.addColorStop(0,'rgba(170,235,255,'+(beam*.32)+')');g.addColorStop(1,'rgba(138,211,235,'+(beam*.10)+')');ctx.fillStyle=g;ctx.beginPath();ctx.moveTo(x-4,y+18);ctx.lineTo(w.x-18,foot);ctx.lineTo(w.x+18,foot);ctx.lineTo(x+4,y+18);ctx.fill();ctx.strokeStyle='rgba(174,235,255,'+(beam*.5)+')';ctx.lineWidth=1;ctx.beginPath();ctx.ellipse(w.x,foot,19,5,0,0,Math.PI*2);ctx.stroke();}}
 const jitter=Math.sin(st.t*8)*1.5;ctx.fillStyle='#a3deef';ctx.fillRect(x-34,y+12,8,6+jitter);ctx.fillRect(x+26,y+12,8,6+jitter);ctx.drawImage(r4Ship,x-48,y-18);ctx.restore();}}
function r4Draft(){if(save.side||meta.expedition||idxNow()<80)return false;
 if(!meta.rebirthDraft||meta.rebirthDraft.cycle!==meta.cycles){meta.rebirthDraft={ids:shuffle(R4_CONTRACTS.map(c=>c.id)).slice(0,3),cycle:meta.cycles};metaPersist();}metaPage='legacy';openCommand('meta');return true;}
function r4CompleteRebirth(id){const draft=meta.rebirthDraft;if(!draft||draft.cycle!==meta.cycles||!draft.ids.includes(id)||save.side||meta.expedition||idxNow()<80)return false;
 const old=copyState(save),next=DEF(),earned=rebirthReward(idxNow(),save.cycleCard?'contract':'none');meta.seals+=earned;meta.cycles++;recordLocal('cycle',idxNow(),'campaign');if(save.cycleCard)meta.challengeWins[save.cycleCard]=(meta.challengeWins[save.cycleCard]||0)+1;
 Object.assign(next,{difficulty:'campaign',schemaVersion:4,lang:old.lang,mute:old.mute,auto:old.auto,career:old.career,cycleCard:id,worldSeed:'cycle-'+meta.cycles,coins:100+50*Math.min(4,meta.legacy.march||0)});next.lv.wall=next.lv.rifle=1+Math.min(4,meta.legacy.march||0);meta.rebirthDraft=null;
 save=next;try{if(!simulating)localStorage.setItem('ab4_rebirth_txn',JSON.stringify({save,meta}));}catch(e){}persist();metaPersist();try{if(!simulating)localStorage.removeItem('ab4_rebirth_txn');}catch(e){}reset(false);showReward(local(['Rebirth complete','Перерождение завершено']),local(r4Contract().name),[rewardAmount('seals',earned)]);return true;
}
function r4ShowPage(body){
 if(metaPage==='sortie'){entry(body,{name:local(['Sortie control','Управление десантом']),note:local(['Tap a landed warrior, move with the joystick and use Slash. WASD / arrows and Space also work on desktop. The ship extracts them when time runs out.','Тапни высадившегося бойца, двигайся джойстиком и нажимай «Удар». На компьютере: WASD / стрелки и пробел. По окончании времени прилетит корабль.'])});for(const [i,w] of WRS.entries())entry(body,{name:local(['Warrior ','Десантник '])+(i+1),note:w.evac?local(['Extraction','Эвакуация']):Math.ceil(w.life)+' s · HP '+fmt(w.hp)+' / '+fmt(w.max),action:[local(['Control','Управлять']),()=>{if(r4Select(w))closeCommand();}],disabled:!!w.evac||w.drop>0||w.hp<=0});if(!WRS.length)body.append(node('p','intro',local(['Use the Sortie skill to deploy your squad.','Используй навык «Вылазка», чтобы высадить отряд.'])));return true;}
 if(metaPage==='legacy'){const c=r4Contract();entry(body,{name:local(['Ashen Legacy','Пепельное наследие']),note:local(['After 80 cleared waves, choose one of three contracts for the next run. Every card has a benefit and a separate drawback.','После 80 пройденных волн выбери одну из трёх карт следующего цикла. На каждой — преимущество и отдельная цена.'])});if(c.id)entry(body,{name:local(c.name),note:'+ '+local(c.good)+' · − '+local(c.bad),selected:true});
 if(meta.rebirthDraft){body.append(node('p','intro',local(['One contract per run. Cards replace the previous contract. Your collection stays.','Одна карта на цикл. Она заменит прошлую; коллекция сохранится.'])));for(const id of meta.rebirthDraft.ids){const c=R4_CONTRACTS.find(c=>c.id===id);if(!c)continue;const b=button('',()=>{if(confirm(local(['Start a new run with this contract? Gold and combat levels reset; collection remains.','Начать новый цикл с этой картой? Золото и боевые уровни сбросятся; коллекция останется.'])))actionRefresh(()=>r4CompleteRebirth(id));},'r4-contract',idxNow()<80||!!save.side||!!meta.expedition);b.append(commandIcon(c.icon),node('strong','',local(c.name)),node('span','r4-benefit','+ '+local(c.good)),node('span','r4-cost','− '+local(c.bad)));body.append(b);}}
 else body.append(button(idxNow()<80?local(['Unlocks after wave 80','Откроется после 80-й волны']):local(['Choose a contract','Выбрать карту цикла']),r4Draft,'ui-primary',idxNow()<80||!!save.side||!!meta.expedition));
 body.append(node('p','intro',local(['Preserved: cards, heroes, relics, research and achievements. Reset: gold, army levels, talents and current wave.','Сохраняются: карточки, герои, реликвии, исследования и достижения. Сбрасываются: золото, уровни армии, таланты и волна.'])),button(local(['Spend seals','Потратить печати']),()=>openMeta('legacyShop'),'ui-primary'));return true;}
 if(metaPage==='adapt'){entry(body,{name:local(['Battle director','Режиссёр боя']),note:local(['One campaign. The director gently adjusts reinforcements and elite frequency using visible combat time and Bastion pressure.','Одна кампания. Режиссёр плавно меняет натиск и частоту элиты по времени видимого боя и давлению на бастион.'])});entry(body,{name:Math.round((save.adapt||0)*100)+'%',note:local(['Current pressure','Текущий натиск'])+' · '+(st.adaptMode||'')});entry(body,{name:local(['Visible enemy lifetime','Жизнь врага на экране']),note:st.lifeSamples?(st.lifeAvg||0).toFixed(1)+' s':local(['Collecting samples','Собираются замеры'])});return true;}return false;
}
function r4Migrate(){
 try{const txn=JSON.parse(localStorage.getItem('ab4_rebirth_txn')||'null');if(txn?.save&&txn?.meta){save=txn.save;meta=txn.meta;persist();metaPersist();localStorage.removeItem('ab4_rebirth_txn');}}catch(e){}
 if(save.schemaVersion===4){save.difficulty='campaign';return;}
 try{if(!localStorage.getItem('ab4_backup_save'))localStorage.setItem('ab4_backup_save',JSON.stringify(save));if(!localStorage.getItem('ab4_backup_meta'))localStorage.setItem('ab4_backup_meta',JSON.stringify(meta));}catch(e){}
 if(save.side?.original){save=save.side.original;save.side=null;}
 const ratios=UPG.filter(u=>save.lv[u.id]>0).map(u=>{const l=Math.max(0,save.lv[u.id]),old=u.base*Math.pow(u.mul,Math.min(12,l))*Math.pow(1.075,Math.min(700,Math.max(0,l-12)));return r4UpgradePrice(u.id,l)/Math.max(1,old);}).sort((a,b)=>a-b);const ratio=ratios[Math.floor(ratios.length/2)]||1;
 const coins=save.coins;save.coins=Math.floor(r4Safe(coins*ratio));save.cps=r4Safe((save.cps||0)*ratio);save.adapt=0;save.schemaVersion=4;save.difficulty='campaign';save.failures=0;save.migration={version:4,oldCoins:coins,ratio};persist();metaPersist();
}
function r4Keys(e,down){if(commandPage||rewardState)return;const key=e.key.length===1?e.key.toLowerCase():e.key;if(!controlledSortie())return;st.keys??=new Set();if(['w','a','s','d','ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(key)){e.preventDefault();down?st.keys.add(key):st.keys.delete(key);}if(key===' '){e.preventDefault();st.fireId=down?'keyboard':null;}}
document.addEventListener('keydown',e=>r4Keys(e,true));document.addEventListener('keyup',e=>r4Keys(e,false));
window.addEventListener('blur',()=>{if(st){st.keys?.clear();st.fireId=null;st.joy=null;}});
UI_PAGES.sortie=['Управление десантом','army'];
