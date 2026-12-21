"""Idempotent UI-only release refinements; no game balance or save changes."""
from pathlib import Path
root = Path(__file__).resolve().parent

def patch(name, old, new):
    p = root / name
    s = p.read_text(encoding='utf-8')
    if old in s:
        assert s.count(old) == 1, (name, old[:70])
        s = s.replace(old, new, 1)
    else:
        assert new in s, ('Unexpected source', name, old[:70])
    p.write_text(s, encoding='utf-8')

patch('runtime.js',
"return [82,Math.min(max,Math.max(140,innerHeight*.30)),Math.min(max,innerHeight*.65)];",
"return [82,Math.min(82+(max-82)*.65,Math.max(140,innerHeight*.30)),Math.min(max,innerHeight*.65)];")
patch('runtime.js',
"function hySizePanel(px){if(!hy.ready||hyIsSide())return;const lim=hyPanelLimits(),h=Math.max(lim[0],Math.min(lim[2],px??lim[hy.snap]));hyEl.upgradePanel.style.height=h+'px';hyEl.grip.setAttribute('aria-valuemin','0');hyEl.grip.setAttribute('aria-valuemax','2');hyEl.grip.setAttribute('aria-valuenow',String(hy.snap));}",
"function hySizePanel(px){if(!hy.ready)return;const side=hyIsSide(),lim=hyPanelLimits(),h=Math.max(lim[0],Math.min(lim[2],px??lim[hy.snap])),collapsed=!side&&h<=lim[0]+1;hyEl.upgradePanel.dataset.collapsed=String(collapsed);hyEl.list.inert=collapsed;if(!side)hyEl.upgradePanel.style.height=h+'px';hyEl.grip.setAttribute('aria-valuemin','0');hyEl.grip.setAttribute('aria-valuemax','2');hyEl.grip.setAttribute('aria-valuenow',String(hy.snap));hyEl.grip.setAttribute('aria-valuetext',local([['Collapsed','Standard','Expanded'][hy.snap],['Collapsed','Standard','Expanded'][hy.snap]]));}")
patch('runtime.js',
"hy.drag={id:e.pointerId,y:e.clientY,height:hyEl.upgradePanel.offsetHeight};",
"hy.drag={id:e.pointerId,y:e.clientY,height:hyEl.upgradePanel.offsetHeight,moved:false};")
patch('runtime.js',
"if(hy.drag?.id===e.pointerId)hySizePanel(hy.drag.height+hy.drag.y-e.clientY);",
"if(hy.drag?.id===e.pointerId){hy.drag.moved=hy.drag.moved||Math.abs(e.clientY-hy.drag.y)>5;hySizePanel(hy.drag.height+hy.drag.y-e.clientY);}")
patch('runtime.js',
"const h=hyEl.upgradePanel.offsetHeight,limits=hyPanelLimits();let closest=0;",
"if(!hy.drag.moved&&e.type==='pointerup'){hy.drag=null;hySetSnap((hy.snap+1)%3);return;}const h=hyEl.upgradePanel.offsetHeight,limits=hyPanelLimits();let closest=0;")
patch('runtime.js',
"function hyUpdateBounds(){if(!hy.ready)return;document.documentElement.style.setProperty('--hy-top',hyEl.hud.getBoundingClientRect().bottom+4+'px');document.documentElement.style.setProperty('--hy-bottom',Math.max(0,innerHeight-hyEl.nav.getBoundingClientRect().top)+'px');}",
"function hyUpdateBounds(){if(!hy.ready)return;const top=hyEl.hud.getBoundingClientRect().bottom+4+'px',bottom=Math.max(0,innerHeight-hyEl.nav.getBoundingClientRect().top)+'px';if(hy.boundTop!==top){document.documentElement.style.setProperty('--hy-top',top);hy.boundTop=top;}if(hy.boundBottom!==bottom){document.documentElement.style.setProperty('--hy-bottom',bottom);hy.boundBottom=bottom;}}")
p=root/'style.css';s=p.read_text(encoding='utf-8')
marker='/* Release QA: collapsed drawer and intermediate viewport guards. */'
if marker not in s:
    s+='''\n/* Release QA: collapsed drawer and intermediate viewport guards. */
#hyUpgradePanel{overflow:hidden}
#hyUpgradePanel[data-collapsed="true"] #hyUpgradeScroll{visibility:hidden;padding-top:0;padding-bottom:0;min-height:0}
#hyUpgradePanel[data-collapsed="true"] #hyScrollTrack{display:none}
.hy-level{white-space:normal;overflow-wrap:anywhere}
#hyHpValue{min-width:0;overflow:hidden;text-overflow:ellipsis}
@media (min-width:960px) and (max-width:1150px){
 #hyHud{grid-template-columns:90px 110px 72px minmax(130px,1fr) 48px 48px 48px;gap:10px}
 .hy-brand{display:none}#hyWave{grid-column:1}#hyGold{grid-column:2}#hyArmy{grid-column:3}#hyHp{grid-column:4}#hyHud #hySpeed{grid-column:5}#hyHud #hyPause{grid-column:6}#hySettings{grid-column:7}
 #hyWorkspace{grid-template-columns:minmax(0,1fr) 340px}
}
@media (orientation:landscape) and (max-height:550px) and (max-width:700px){
 #hyHud{grid-template-columns:62px 70px 60px minmax(80px,1fr) 44px 44px 44px;gap:4px}
 #hyWorkspace{grid-template-columns:minmax(0,1fr) 240px}
 #hyCombatTools .hy-btn{flex-direction:column;gap:0;font-size:9px}
 #hyCombatTools .hy-icon{width:15px;height:15px}
 #hyManual{grid-template-columns:60px 1fr 60px;padding:2px 5px;gap:4px}
 #hyJoystick,#hyFire{width:56px;height:56px}
 #hyManualLabel{font-size:10px}#hyManual #hyExitManual{font-size:9px;padding:2px 3px}
}
'''
p.write_text(s,encoding='utf-8')
print('Hybrid release refinements applied')
