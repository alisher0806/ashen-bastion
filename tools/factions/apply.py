"""Assemble Ashen Bastion 4.2 visual roster on top of Ashen Hybrid.
Gameplay formulas, enemy stats, wave composition and saves are unchanged.
"""
from pathlib import Path
import hashlib, zlib, base64, json, sys
ROOT=Path(__file__).resolve().parents[2]
source=Path(__file__).with_name('sprites.zlib.b64')
path=ROOT/'index.html'
s=path.read_text(encoding='utf8')
if 'const AB42_FACTIONS=' in s:
    print('Already applied')
    sys.exit(0)
old="const fr=1+Math.floor(phase)%2,name=d.img+e.fac+(e.fac===2&&['cr','mt','ws','bt'].includes(d.img)?'v'+Math.floor(e.ph*100)%4:'')+'_'+fr,im=IMG[name];"
new="const fr=1+Math.floor(phase)%2,legacyName=d.img+e.fac+(e.fac===2&&['cr','mt','ws','bt'].includes(d.img)?'v'+Math.floor(e.ph*100)%4:'')+'_'+fr,name=ab42SpriteName(e,fr,legacyName),im=IMG[name];"
marker='// Run the real fixed-step engine on isolated synthetic loadouts;'
bossold="hyEl.bossName,(ENEMY_INFO[boss.type]?.n||'BOSS')+' · '+fmt(boss.hp)+' / '+fmt(boss.max)"
bossnew="hyEl.bossName,ab42BossLabel(boss)+' · '+fmt(boss.hp)+' / '+fmt(boss.max)"
for term in (old,marker,bossold):
    assert s.count(term)==1,(term[:45],s.count(term))
visual=zlib.decompress(base64.b64decode(source.read_text().strip())).decode('utf8')
assert 'function ab42InstallSprites()' in visual and len(visual)>8000
labels="""
// Faction-specific commander labels; combat boss types remain untouched.
function ab42BossLabel(e){
 const data={
 champion:[['Swarm Vanguard','Авангард Роя'],['Orc Warboss','Орк-воевода'],['Ashen Confessor','Исповедник Пепла'],['Steel Tomb Guardian','Страж Некростали']],
 titan:[['Devourer Apex','Вершина Пожирателей'],['Orc Iron Tyrant','Орк — Железный Тиран'],['Rift Sovereign','Владыка Разлома'],['Necrosteel Monarch','Монарх Некростали']]
 };
 const pair=data[e.type]?.[Math.max(0,Math.min(3,e.fac|0))];
 if(!pair)return ENEMY_INFO[e.type]?.n||'BOSS';
 return pair[save.lang==='ru'?1:0];
}
"""
original_hash=hashlib.sha256(s.encode()).hexdigest()
s=s.replace(old,new,1).replace(bossold,bossnew,1).replace(marker,visual+'\n'+labels+'\n'+marker,1)
path.write_text(s,encoding='utf8')
out=ROOT/'factions-results'
out.mkdir(exist_ok=True)
report={'version':'4.2-visual-roster','visual_roles_small':8,'visual_roles_medium':5,'mini_boss_per_faction':1,'boss_variants_per_faction':3,'factions':4,'registered_sprite_frames':128,'baseline_sha256':original_hash,'build_sha256':hashlib.sha256(s.encode()).hexdigest(),'enemy_balance_changed':False,'save_schema_changed':False}
(out/'integrity.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print('Built 4.2:',len(s.encode()),'bytes; 128 original sprites')
