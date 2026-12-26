/* Stilus Canvas graph. Layout affects presentation only, never similarity values. */
(function(root){
'use strict';
const C=root.StilusCore;
const COLORS=['#3c657e','#b27c44','#597a6b','#9a6574','#736990','#56818b','#a68a56','#795d54','#456b9e','#8b7953','#73835a','#a06b62'];
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
const edgeDistance=(p,a,b)=>{const dx=b.x-a.x,dy=b.y-a.y,l=dx*dx+dy*dy;if(!l)return dist(p,a);const t=clamp(((p.x-a.x)*dx+(p.y-a.y)*dy)/l,0,1);return Math.hypot(p.x-(a.x+t*dx),p.y-(a.y+t*dy));};
function group(n,view){return String(view==='combined'&&n.cluster!==null?n.cluster:n.period||'unknown');}
function groupsFor(nodes,view){return [...new Set(nodes.map(n=>group(n,view)))].sort((a,b)=>a.localeCompare(b,'sr',{numeric:true}));}
function layout(g,W=1100,H=720){
 const ns=g.nodes,groups=groupsFor(ns,g.view),cmap=new Map(groups.map((v,i)=>[v,i])),count=new Map(),centres=new Map();
 for(const n of ns){let k=group(n,g.view);count.set(k,(count.get(k)||0)+1);}
 for(let i=0;i<groups.length;i++){const theta=2*Math.PI*i/Math.max(1,groups.length)-Math.PI/2,r=groups.length===1?0:Math.min(W,H)*.22;centres.set(groups[i],{x:W/2+r*Math.cos(theta),y:H/2+r*Math.sin(theta)});}
 const counters=new Map(),nodes=ns.map(n=>{let key=group(n,g.view),center=centres.get(key),i=counters.get(key)||0;counters.set(key,i+1);let k=count.get(key),phi=i*2.399963229728653+(C.hash(n.id)%360)*Math.PI/180,r=Math.min(W,H)*.15*Math.sqrt((i+.7)/Math.max(1,k))*(groups.length===1?2:1);return {...n,x:center.x+Math.cos(phi)*r,y:center.y+Math.sin(phi)*r,radius:clamp(3.8+Math.log10(Math.max(1,n.words))/1.5+(n.works.length>1?Math.sqrt(n.works.length)*.3:0),4.5,11),colour:COLORS[cmap.get(key)%COLORS.length],gx:center.x,gy:center.y,dx:0,dy:0};});
 const map=new Map(nodes.map(n=>[n.id,n])),edges=g.edges.map(e=>({...e,a:map.get(e.source),b:map.get(e.target)})).filter(e=>e.a&&e.b);
 if(nodes.length>1){
  const k=Math.sqrt(W*H/nodes.length)*.72,iterations=nodes.length>500?28:nodes.length>250?42:72;
  for(let t=0;t<iterations;t++){
   for(const n of nodes){n.dx=(n.gx-n.x)*.055+(W/2-n.x)*.022;n.dy=(n.gy-n.y)*.055+(H/2-n.y)*.022;}
   for(let i=0;i<nodes.length;i++)for(let j=i+1;j<nodes.length;j++){let a=nodes[i],b=nodes[j],dx=a.x-b.x,dy=a.y-b.y,d=Math.max(2,Math.hypot(dx,dy));if(d>k*4.3)continue;if(d<=2){dx=(C.hash(a.id+b.id)%7)-3;dy=2;}let f=k*k/d*.30;a.dx+=dx/d*f;a.dy+=dy/d*f;b.dx-=dx/d*f;b.dy-=dy/d*f;}
   for(const e of edges){let dx=e.a.x-e.b.x,dy=e.a.y-e.b.y,d=Math.max(2,Math.hypot(dx,dy)),desired=k*(1.05-.42*e.score),f=(d-desired)*(.10+.20*e.score);e.a.dx-=dx/d*f;e.a.dy-=dy/d*f;e.b.dx+=dx/d*f;e.b.dy+=dy/d*f;}
   let maxMove=Math.max(1.1,15*(1-t/iterations));for(const n of nodes){let d=Math.hypot(n.dx,n.dy)||1,f=Math.min(1,maxMove/d);n.x=clamp(n.x+n.dx*f,30,W-30);n.y=clamp(n.y+n.dy*f,30,H-30);}
  }
 }
 return {nodes,edges,map,groups,W,H};
}
// Focused layout: one selected author/work at centre, direct neighbours in inner
// rings, other nodes outside. Rings express adjacency, not numerical distance.
function centeredLayout(home,id){
 if(!home?.map.has(id))return home;
 const {W,H,groups}=home,ns=home.nodes.map(n=>({...n})),map=new Map(ns.map(n=>[n.id,n])),focus=map.get(id),near=new Set();
 for(const e of home.edges){if(e.source===id)near.add(e.target);else if(e.target===id)near.add(e.source)}
 focus.x=W/2;focus.y=H/2;
 const linked=ns.filter(n=>near.has(n.id)).sort((a,b)=>String(a.label).localeCompare(String(b.label),'sr')),other=ns.filter(n=>n.id!==id&&!near.has(n.id)).sort((a,b)=>String(group(a,'combined')).localeCompare(String(group(b,'combined')),'sr',{numeric:true})||String(a.label).localeCompare(String(b.label),'sr'));
 function ring(nodes,inner,outer,maxPerRing){const count=Math.max(1,Math.ceil(nodes.length/maxPerRing));for(let r=0;r<count;r++){const slice=nodes.slice(r*maxPerRing,(r+1)*maxPerRing),radius=count===1?(inner+outer)/2:inner+(outer-inner)*r/(count-1);slice.forEach((n,i)=>{const a=2*Math.PI*i/slice.length-Math.PI/2+r*.27;n.x=W/2+radius*Math.cos(a)*(W/H*.86);n.y=H/2+radius*Math.sin(a)})}}
 const z=Math.min(W,H);ring(linked,z*.13,z*.29,Math.max(14,Math.floor(linked.length/3)));ring(other,z*.34,z*.45,Math.max(28,Math.ceil(other.length/3)));
 const edges=home.edges.map(e=>({...e,a:map.get(e.source),b:map.get(e.target)}));return {nodes:ns,edges,map,groups,W,H,focusId:id}
}
class CanvasGraph{
 constructor(canvas,{onNode=()=>{},onEdge=()=>{},onClear=()=>{},label=n=>n.label,edgeText=e=>String(e.score)}={}){
  this.canvas=canvas;this.ctx=canvas.getContext('2d');this.onNode=onNode;this.onEdge=onEdge;this.onClear=onClear;this.label=label;this.edgeText=edgeText;this.zoom=1;this.panX=0;this.panY=0;this.hover=null;this.selectedNode=null;this.selectedEdge=null;this.points=new Map();this.drag=null;this.hit=[];this.bound=[];
  this.container=canvas.closest('.graph-stage')||canvas.parentElement;this.tip=this.container.querySelector('.graph-tip');
  this.resize=()=>{let r=canvas.getBoundingClientRect();this.width=Math.max(1,r.width);this.height=Math.max(1,r.height);let dpr=Math.min(2,root.devicePixelRatio||1);canvas.width=Math.round(this.width*dpr);canvas.height=Math.round(this.height*dpr);this.ctx.setTransform(dpr,0,0,dpr,0,0);this.dpr=dpr;this.draw();};
  if(typeof ResizeObserver==='function'){this.observer=new ResizeObserver(this.resize);this.observer.observe(canvas);}else root.addEventListener('resize',this.resize);
  this.listen('pointerdown',e=>this.down(e));this.listen('pointermove',e=>this.move(e));this.listen('pointerup',e=>this.up(e));this.listen('pointercancel',e=>this.cancel(e));this.listen('pointerleave',()=>{if(!this.drag){this.hover=null;this.hideTip();this.draw();}});this.listen('wheel',e=>{e.preventDefault();const p=this.point(e);this.zoomAt(e.deltaY<0?1.13:1/1.13,p);},{passive:false});
  this.listen('keydown',e=>{if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','+','-','=','Escape','0'].includes(e.key)){e.preventDefault();if(e.key==='+'||e.key==='=')this.zoomAt(1.2);else if(e.key==='-')this.zoomAt(1/1.2);else if(e.key==='0')this.reset();else if(e.key==='Escape')this.clear();else{this.panX+=e.key==='ArrowLeft'?35:e.key==='ArrowRight'?-35:0;this.panY+=e.key==='ArrowUp'?35:e.key==='ArrowDown'?-35:0;this.draw();}}});
  this.resize();
 }
 listen(type,fn,opt){this.canvas.addEventListener(type,fn,opt);this.bound.push([type,fn,opt]);}
 destroy(){this.observer?.disconnect();if(!this.observer)root.removeEventListener('resize',this.resize);for(const [type,fn,opt]of this.bound)this.canvas.removeEventListener(type,fn,opt);}
 setGraph(g){this.graph=g;this.layout=layout(g);this.homeLayout=this.layout;this.selectedNode=null;this.selectedEdge=null;this.hover=null;this.reset();return this.layout.groups.map((name,i)=>({name,colour:COLORS[i%COLORS.length]}));}
 setSelection(nodeId=null,edgeId=null){this.selectedNode=nodeId;this.selectedEdge=edgeId;this.draw();}
 centerOn(id){if(!this.homeLayout?.map.has(id))return;this.layout=centeredLayout(this.homeLayout,id);this.zoom=1;this.panX=0;this.panY=0;this.setSelection(id,null)}
 reset(){if(this.homeLayout)this.layout=this.homeLayout;this.zoom=1;this.panX=0;this.panY=0;this.draw();}
 fitScale(){return this.layout?Math.max(.01,Math.min(this.width/this.layout.W,this.height/this.layout.H)*.94):1;}
 transform(n){const z=this.fitScale()*this.zoom;return {x:this.width/2+(n.x-this.layout.W/2)*z+this.panX,y:this.height/2+(n.y-this.layout.H/2)*z+this.panY};}
 zoomAt(f,p={x:this.width/2,y:this.height/2}){const old=this.zoom;this.zoom=clamp(old*f,.55,8);let r=this.zoom/old;this.panX=(this.panX-(p.x-this.width/2))*r+(p.x-this.width/2);this.panY=(this.panY-(p.y-this.height/2))*r+(p.y-this.height/2);this.draw();}
 point(e){const r=this.canvas.getBoundingClientRect();return {x:e.clientX-r.left,y:e.clientY-r.top};}
 hideTip(){if(this.tip)this.tip.hidden=true;}
 showTip(hit,p){if(!this.tip||!hit)return;this.tip.textContent=hit.type==='node'?this.label(hit.value):this.edgeText(hit.value);this.tip.hidden=false;this.tip.style.left=clamp(p.x+10,4,Math.max(4,this.width-170))+'px';this.tip.style.top=clamp(p.y+10,4,this.height-55)+'px';}
 hitTest(p){if(!this.layout)return null;let best=null;for(const n of this.layout.nodes){const x=this.transform(n),d=dist(x,p);if(d<=Math.max(9,n.radius*(.8+Math.min(this.zoom,2)*.15)+4)&&(!best||d<best.d))best={type:'node',value:n,d};}if(best)return best;
  for(const e of this.layout.edges){const d=edgeDistance(p,this.transform(e.a),this.transform(e.b));if(d<=5&&(!best||d<best.d))best={type:'edge',value:e,d};}return best;
 }
 down(e){if(e.button!==0&&e.pointerType!=='touch')return;this.canvas.setPointerCapture?.(e.pointerId);let p=this.point(e);this.points.set(e.pointerId,p);if(this.points.size===2){const [a,b]=[...this.points.values()];this.drag={pinch:true,d:Math.max(1,dist(a,b))};this.hideTip();return;}this.drag={id:e.pointerId,start:p,panX:this.panX,panY:this.panY,moved:false};this.hideTip();}
 move(e){let p=this.point(e);if(this.points.has(e.pointerId))this.points.set(e.pointerId,p);if(this.points.size===2){const [a,b]=[...this.points.values()],d=Math.max(1,dist(a,b));if(this.drag?.pinch){this.zoomAt(d/this.drag.d,{x:(a.x+b.x)/2,y:(a.y+b.y)/2});this.drag.d=d;}return;}
  if(this.drag&&this.drag.id===e.pointerId){let dx=p.x-this.drag.start.x,dy=p.y-this.drag.start.y;if(Math.abs(dx)+Math.abs(dy)>4)this.drag.moved=true;if(this.drag.moved){this.panX=this.drag.panX+dx;this.panY=this.drag.panY+dy;this.draw();}return;}
  let hit=this.hitTest(p);if(hit?.value?.id!==this.hover?.value?.id||hit?.type!==this.hover?.type){this.hover=hit;this.draw();}if(hit){this.canvas.style.cursor='pointer';this.showTip(hit,p);}else{this.canvas.style.cursor='grab';this.hideTip();}
 }
 up(e){let p=this.point(e),old=this.drag;this.points.delete(e.pointerId);this.canvas.releasePointerCapture?.(e.pointerId);this.drag=null;if(!old||old.pinch||old.moved)return;const hit=this.hitTest(p);if(hit?.type==='node'){this.setSelection(hit.value.id,null);this.onNode(hit.value.id);}else if(hit?.type==='edge'){this.setSelection(null,hit.value.id);this.onEdge(hit.value.id);}else this.clear();}
 cancel(e){this.points.delete(e.pointerId);this.drag=null;}
 clear(){this.hover=null;this.setSelection(null,null);this.hideTip();this.onClear();}
 draw(){const ctx=this.ctx;if(!ctx||!this.width||!this.height)return;ctx.clearRect(0,0,this.width,this.height);if(!this.layout)return;const view=this.layout,hoverNode=this.hover?.type==='node'?this.hover.value.id:null,hoverEdge=this.hover?.type==='edge'?this.hover.value.id:null,focus=this.selectedNode||hoverNode,edgeFocus=this.selectedEdge||hoverEdge,active=Boolean(focus||edgeFocus),neighbors=new Set(focus?[focus]:[]);
  if(focus)for(const e of view.edges){if(e.source===focus)neighbors.add(e.target);if(e.target===focus)neighbors.add(e.source);}
  if(edgeFocus){let e=view.edges.find(e=>e.id===edgeFocus);if(e){neighbors.add(e.source);neighbors.add(e.target);}}
  for(const e of view.edges){let p=this.transform(e.a),q=this.transform(e.b),on=e.id===edgeFocus||focus&&(e.source===focus||e.target===focus);ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(q.x,q.y);ctx.lineWidth=on?2.2:clamp(.45+e.score*1.0,.5,1.5);ctx.strokeStyle=on?'#8a6527':active?'rgba(105,90,55,.075)':e.low?'rgba(125,110,96,.18)':'rgba(112,90,45,.28)';if(e.low||e.stability===null||e.stability<.5)ctx.setLineDash([3,3]);else ctx.setLineDash([]);ctx.stroke();}
  ctx.setLineDash([]);for(const n of view.nodes){let p=this.transform(n),selected=n.id===this.selectedNode||neighbors.has(n.id)&&Boolean(edgeFocus),r=clamp(n.radius*(.87+Math.min(this.zoom,2)*.15),4,13);ctx.beginPath();ctx.arc(p.x,p.y,r,0,2*Math.PI);ctx.fillStyle=n.colour;ctx.globalAlpha=active&&!neighbors.has(n.id)?0.25:1;ctx.fill();ctx.lineWidth=selected?2.8:1.1;ctx.strokeStyle=selected?'#4b371c':'#fffdf8';ctx.stroke();if(n.low){ctx.beginPath();ctx.arc(p.x,p.y,r+2.2,0,2*Math.PI);ctx.lineWidth=.8;ctx.strokeStyle='#886e4c';ctx.setLineDash([2,2]);ctx.stroke();ctx.setLineDash([]);}ctx.globalAlpha=1;}
  for(const n of view.nodes){let on=neighbors.has(n.id)||n.id===hoverNode,show=on||view.nodes.length<=15||this.zoom>=3;if(!show||active&&!on)continue;let p=this.transform(n);if(p.x<-40||p.x>this.width||p.y<-15||p.y>this.height+15)continue;const label=this.label(n),txt=label.length>34?label.slice(0,32)+'…':label;ctx.font=(on?'600 ':'400 ')+'12px system-ui,sans-serif';ctx.textAlign='left';ctx.textBaseline='middle';ctx.lineWidth=3;ctx.strokeStyle='rgba(252,250,244,.96)';ctx.strokeText(txt,p.x+10,p.y);ctx.fillStyle='#413b2a';ctx.fillText(txt,p.x+10,p.y);}
 }
}
root.StilusCanvas={CanvasGraph,layout,centeredLayout,COLORS,group,groupsFor};
})(typeof globalThis==='object'?globalThis:this);

