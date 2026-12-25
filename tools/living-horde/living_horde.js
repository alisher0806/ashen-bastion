// AB-003 Living Horde: purely visual, derived from the approved Pixel Clarity atlas.
// Each group is one cached transparent canvas; no new enemies, hitboxes or RNG calls.
const LH45_SIZES=[10,15,20], LH45_FRAMES=8;
const LH45_FPS=[12,10,10,8]; // swarm, orcs, cult, necrosteel
const LH45_ATLAS=Object.create(null);
const LH45_TAU=Math.PI*2;
function lh45Hash(n){n=Math.imul(n^n>>>16,0x45d9f3b);n=Math.imul(n^n>>>16,0x45d9f3b);return (n^n>>>16)>>>0;}
function lh45Rand(seed,i){return lh45Hash(seed+Math.imul(i+1,0x9e3779b9))/4294967296;}
function lh45Size(count){return count>=18?20:count>=13?15:10;}
function lh45Key(f,n,v,k){return 'lh45_'+f+'_'+n+'_'+v+'_'+k;}
function lh45CropPair(f,model){
 const frames=[IMG['ab43_'+f+'_'+model+'_1'],IMG['ab43_'+f+'_'+model+'_2']];
 let left=frames[0].width,top=frames[0].height,right=-1,bottom=-1;
 for(const c of frames){const p=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
  for(let y=0;y<c.height;y++)for(let x=0;x<c.width;x++)if(p[(y*c.width+x)*4+3]){left=Math.min(left,x);top=Math.min(top,y);right=Math.max(right,x);bottom=Math.max(bottom,y);}
 }
 if(right<left)throw Error('Empty source sprite');
 return {frames,x:left,y:top,w:right-left+1,h:bottom-top+1};
}
function lh45Layout(f,n,v,w,h){
 const seed=lh45Hash(85003+f*101+n*211+v*997);
 const rows=n===10?[3,3,4]:n===15?[4,5,6]:[5,7,8],units=[];
 let id=0;
 for(let layer=0;layer<3;layer++){
  const count=rows[layer];
  for(let j=0;j<count;j++,id++){
   const r=k=>lh45Rand(seed,id*17+k);
   const u=count===1?0:j/(count-1)*2-1;
   const width=(layer===0?.76:layer===1?.96:.90)*(v===1?.87:1);
   const x=w*.5+u*(w-22)*width*.5+(layer===1?4:layer===0?-5:0)+(r(0)-.5)*9+(v-1)*u*4;
   const depth=(layer===0?.64:layer===1?.79:.94);
   const y=h*depth-Math.abs(u)*(v===2?9:4)+(r(1)-.5)*8+Math.sin(j*2.4+v*1.7+layer)*2;
   const model=(r(2)<.30?3:r(2)<.43?6:0)+Math.floor(r(3)*3);
   units.push({id,layer,x,y,model,phase:Math.floor(r(4)*8),sway:1+Math.floor(r(5)*2),hop:1+Math.floor(r(6)*2),beat:r(7)<.5?1:-1});
  }
 }
 return units;
}
function lh45Pose(f,u,k){
 const a=(k+u.phase)*LH45_TAU/8;
 // Orcs lurch, swarm ripples, cultists surge, skeletons march in offset cadence.
 const sx=f===0?Math.sin(a)*u.sway+Math.sin(2*a+u.id)*1.3:f===1?Math.sin(a)*u.sway+u.beat*Math.sin(2*a)*.6:f===2?Math.sin(a+u.layer)*u.sway:Math.sin(a)*.8;
 const sy=f===0?Math.sin(a+u.id*.37)*u.hop:f===1?-Math.abs(Math.sin(a))*u.hop:f===2?Math.cos(a)*u.hop:Math.sin(a)*.75;
 const step=(k+u.phase+(f===0?u.layer:0))%8<4?0:1;
 return {x:Math.round(u.x+sx),y:Math.round(u.y+sy),step};
}
function lh45Install(){
 if(LH45_ATLAS.ready)return;
 const sources=Array.from({length:4},(_,f)=>Array.from({length:9},(_,i)=>lh45CropPair(f,i)));
 for(let f=0;f<4;f++)for(const n of LH45_SIZES){
  const old=IMG['ab44_horde_'+f+'_'+n+'_1'],w=old.width,h=old.height;
  for(let v=0;v<3;v++){
   const units=lh45Layout(f,n,v,w,h);
   for(let k=0;k<LH45_FRAMES;k++){
    const c=document.createElement('canvas');c.width=w;c.height=h;
    const x=c.getContext('2d',{alpha:true});x.imageSmoothingEnabled=false;
    const poses=units.map(u=>({u,p:lh45Pose(f,u,k)})).sort((a,b)=>a.u.layer-b.u.layer||a.p.y-b.p.y||a.u.id-b.u.id);
    for(const {u,p} of poses){
     const s=sources[f][u.model];
     const target=(u.layer===0?16:u.layer===1?19:22)+(f===0?-2:0);
     const scale=target/s.h,dw=Math.max(1,Math.round(s.w*scale)),dh=target;
     const dx=Math.max(0,Math.min(w-dw,Math.round(p.x-dw/2))),dy=Math.max(0,Math.min(h-dh,p.y-dh));
     x.drawImage(s.frames[p.step],s.x,s.y,s.w,s.h,dx,dy,dw,dh);
    }
    const key=lh45Key(f,n,v,k);IMG[key]=c;LH45_ATLAS[key]=c;
   }
  }
 }
 LH45_ATLAS.ready=true;
}
function lh45SpriteName(e,time){
 const f=Math.max(0,Math.min(3,e.fac|0)),n=lh45Size(e.count||10),seed=lh45Hash(Math.floor(Math.abs(e.ph||0)*1000000)+f*257);
 const v=seed%3,k=((Math.floor(Math.max(0,time)*LH45_FPS[f])+(seed>>>8)%8)%8);
 return lh45Key(f,n,v,k);
}
lh45Install();
