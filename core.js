/* Stilus precomputed graph and language utilities. No model or corpus is generated in the reader. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.StilusCore=api;})(typeof globalThis==='object'?globalThis:this,function(){
'use strict';
const VIEWS=['combined','vocabulary','phrases','sentences','dialogue','punctuation'];
const MARKS=['comma','period','question','exclamation','semicolon','colon','dash','ellipsis'];
const C='абвгдђежзијклљмнњопрстћуфхцчџш',L=['a','b','v','g','d','đ','e','ž','z','i','j','k','l','lj','m','n','nj','o','p','r','s','t','ć','u','f','h','c','č','dž','š'];
const c2l=Object.fromEntries([...C].map((c,i)=>[c,L[i]])),l2c=Object.fromEntries(L.map((v,i)=>[v,C[i]]));
function toLatin(s){return String(s??'').replace(/[А-Яа-яЂђЉљЊњЋћЏџЈј]/g,c=>{let v=c2l[c.toLowerCase()];if(!v)return c;return c===c.toUpperCase()?v[0].toUpperCase()+v.slice(1):v;});}
function toCyrillic(s){return String(s??'').replace(/dž|lj|nj|[a-zčćšžđ]/gi,c=>{let v=l2c[c.toLowerCase()];if(!v)return c;return c[0]===c[0].toUpperCase()?v.toUpperCase():v;});}
const normalise=s=>toLatin(s).toLocaleLowerCase('sr-Latn').replace(/đ/g,'dj').normalize('NFD').replace(/\p{M}/gu,'').replace(/\s+/g,' ').trim();
const finite=x=>typeof x==='number'&&Number.isFinite(x);
const unit=x=>finite(x)&&x>=0&&x<=1;
const wordCount=w=>finite(w?.word_count)?w.word_count:finite(w?.words)?w.words:finite(w?.metrics?.words)?w.metrics.words:null;
const yearValue=w=>finite(w?.year)?w.year:Number((String(w?.year??'').match(/\b\d{3,4}\b/)||[])[0])||null;
const low=w=>w.low_confidence===true||(wordCount(w)!==null&&wordCount(w)<5000);
const authorOf=w=>String(w.author??w.author_latn??w.author_sr??'');
const titleOf=w=>String(w.title??w.title_sr??w.title_latn??'');
const compare=(a,b)=>a.localeCompare(b,'sr',{sensitivity:'base',numeric:true});
const hash=s=>{let a=2166136261;for(const c of String(s))a=Math.imul(a^c.charCodeAt(0),16777619);return a>>>0;};
const percent=(n,d=1)=>unit(n)?(n*100).toFixed(d):'';
const stableKey=(a,b)=>a<b?a+'\u001f'+b:b+'\u001f'+a;
function checkTriangle(rows,n,name,optional=false){if(rows===undefined||rows===null){if(optional)return null;throw Error('Missing matrix: '+name);}if(!Array.isArray(rows)||(rows.length!==n&&rows.length!==n-1))throw Error('Invalid matrix length: '+name);for(let i=0;i<rows.length;i++){if(!Array.isArray(rows[i])||rows[i].length!==n-i-1||rows[i].some(x=>x!==null&&!unit(x)))throw Error('Invalid matrix row '+name+': '+i);}return rows;}
function load(works,similarity){
 if(!Array.isArray(works)||!works.length||!similarity||!Array.isArray(similarity.ids)||similarity.ids.length!==works.length)throw Error('Invalid corpus documents');
 const map=new Map();for(const w of works){if(!w||typeof w.id!=='string'||!w.id||!authorOf(w)||!titleOf(w)||wordCount(w)===null||wordCount(w)<1||!w.metrics||map.has(w.id))throw Error('Invalid or duplicate work: '+(w&&w.id));map.set(w.id,w);}
 const ids=similarity.ids;if(new Set(ids).size!==ids.length||ids.some(id=>!map.has(id)))throw Error('Matrix IDs do not match corpus');
 const index=new Map(ids.map((id,i)=>[id,i])),views={};for(const v of VIEWS){let raw=similarity.views?.[v];if(!raw)throw Error('Missing view: '+v);views[v]={similarity:checkTriangle(raw.similarity,ids.length,v),stability:checkTriangle(raw.stability,ids.length,v+' stability',true)};}
 return {works:ids.map(id=>map.get(id)),map,ids,index,views,method:similarity.method||{},validation:similarity.validation||{},summary:similarity.corpus_summary||{},raw:similarity};
}
function lookup(data,view,idA,idB,field='similarity'){
 if(idA===idB)return field==='similarity'?1:null;
 const a=data.index.get(idA),b=data.index.get(idB);if(a===undefined||b===undefined)return null;
 const i=Math.min(a,b),j=Math.max(a,b);const x=data.views[view]?.[field]?.[i]?.[j-i-1];return unit(x)?x:null;
}
const values=(works,key)=>[...new Set(works.map(w=>String(w[key]??'')).filter(Boolean))].sort(compare);
const years=works=>{const a=works.map(yearValue).filter(finite);return a.length?[Math.min(...a),Math.max(...a)]:[0,0];};
function filterWorks(data,filters={}){
 const q=normalise(filters.query),activeYear=filters.yearMin!==null&&filters.yearMin!==undefined||filters.yearMax!==null&&filters.yearMax!==undefined;
 return data.works.filter(w=>{
  if(filters.author&&authorOf(w)!==filters.author||filters.period&&String(w.period??'')!==filters.period||filters.variety&&String(w.variety??'')!==filters.variety||filters.genre&&String(w.genre??'')!==filters.genre)return false;
  if(filters.onlyLong&&low(w))return false;
  if(activeYear){const y=yearValue(w);if(!finite(y)||finite(filters.yearMin)&&y<filters.yearMin||finite(filters.yearMax)&&y>filters.yearMax)return false;}
  return !q||normalise([titleOf(w),w.title_sr,w.title_latn,w.title_en,authorOf(w),w.author_sr,w.author_latn,w.period,w.genre,w.variety,w.year].join(' ')).includes(q);
 });
}
function makeNodes(works,collapse=false){
 if(!collapse)return works.map(w=>({id:w.id,label:titleOf(w),author:authorOf(w),works:[w],words:wordCount(w)||0,cluster:w.cluster??null,period:w.period??'',low:low(w)}));
 const groups=new Map();for(const w of works){const a=authorOf(w);if(!groups.has(a))groups.set(a,[]);groups.get(a).push(w);}
 return [...groups].map(([name,ws])=>{
  const freq=new Map();for(const w of ws)if(w.cluster!==undefined&&w.cluster!==null)freq.set(w.cluster,(freq.get(w.cluster)||0)+1);
  const cluster=[...freq].sort((a,b)=>b[1]-a[1]||String(a[0]).localeCompare(String(b[0])))[0]?.[0]??null;
  return {id:'author:'+name,label:name,author:name,works:ws,words:ws.reduce((n,w)=>n+(wordCount(w)||0),0),cluster,period:ws.length&&ws.every(w=>w.period===ws[0].period)?ws[0].period:'mixed',low:ws.every(low)};
 });
}
function pair(data,view,a,b){
 let sum=0,n=0,ss=0,sn=0,weak=0,best=null;
 for(const x of a.works)for(const y of b.works){const score=lookup(data,view,x.id,y.id);if(score===null)continue;const stability=lookup(data,view,x.id,y.id,'stability');sum+=score;n++;if(stability!==null){ss+=stability;sn++;}if(low(x)||low(y))weak++;if(!best||score>best.score)best={source:x.id,target:y.id,score,stability};}
 return n?{id:stableKey(a.id,b.id),source:a.id,target:b.id,score:sum/n,stability:sn?ss/sn:null,stabilityPairs:sn,pairs:n,weakPairs:weak,low:weak>0,best}:null;
}
function percentile(values,p=.7){const x=values.filter(unit).sort((a,b)=>a-b);return x.length?x[Math.min(x.length-1,Math.max(0,Math.floor((x.length-1)*p)))]:0;}
function defaultThreshold(data,view){const explicit=data.method?.default_thresholds?.[view]??data.method?.default_threshold;if(unit(explicit))return explicit;return Math.floor(percentile(data.views[view]?.similarity?.flat()||[],.72)*100)/100;}
function stabilityAvailable(data,view){return Boolean(data.views[view]?.stability?.some(row=>row.some(unit)));}
function graph(data,view,works,opts={}){
 const nodes=makeNodes(works,Boolean(opts.collapse)),threshold=unit(opts.threshold)?opts.threshold:defaultThreshold(data,view),maxNeighbors=Math.max(1,Math.min(20,Math.trunc(opts.neighbors||3))),minStability=unit(opts.minStability)?opts.minStability:0;
 const candidates=[],adj=new Map(nodes.map(n=>[n.id,[]]));let available=0;
 for(let i=0;i<nodes.length;i++)for(let j=i+1;j<nodes.length;j++){
  const e=pair(data,view,nodes[i],nodes[j]);if(!e)continue;available++;
  if(e.score+1e-12<threshold||minStability>0&&(e.stability===null||e.stability+1e-12<minStability)||opts.excludeWeak&&e.low)continue;
  candidates.push(e);adj.get(e.source).push(e);adj.get(e.target).push(e);
 }
 const selected=new Set();for(const list of adj.values()){list.sort((a,b)=>b.score-a.score||(b.stability??-1)-(a.stability??-1)||compare(a.id,b.id));for(const e of list.slice(0,maxNeighbors))selected.add(e.id);}
 const edges=candidates.filter(e=>selected.has(e.id)).sort((a,b)=>b.score-a.score||compare(a.id,b.id));
 return {nodes,edges,available,candidates:candidates.length,threshold,neighbors:maxNeighbors,view,collapsed:Boolean(opts.collapse)};
}
function nearest(data,view,id,works=data.works,limit=10){return works.filter(w=>w.id!==id).map(w=>({id:w.id,score:lookup(data,view,id,w.id),stability:lookup(data,view,id,w.id,'stability')})).filter(x=>x.score!==null).sort((a,b)=>b.score-a.score||compare(a.id,b.id)).slice(0,limit);}
const tuple=x=>Array.isArray(x)?{term:String(x[0]??''),count:finite(x[1])?x[1]:null,pos:x[2]??null}:{term:String(x?.term??x?.word??x?.phrase??''),count:finite(x?.count)?x.count:null,pos:x?.pos??null};
function top(w,kind='top_words',pos=''){return (Array.isArray(w?.[kind])?w[kind]:[]).map(tuple).filter(x=>x.term&&x.count!==null&&(!pos||x.pos===pos)).sort((a,b)=>b.count-a.count||compare(a.term,b.term));}
function shared(a,b,kind='top_words',pos='',limit=20){
 const lhs=new Map(top(a,kind,pos).map(x=>[x.term,x])),rhs=new Map(top(b,kind,pos).map(x=>[x.term,x]));
 return [...lhs].filter(([k])=>rhs.has(k)).map(([term,x])=>({term,a:x.count,b:rhs.get(term).count,pos:x.pos??rhs.get(term).pos,rateA:wordCount(a)?x.count*1000/wordCount(a):null,rateB:wordCount(b)?rhs.get(term).count*1000/wordCount(b):null})).sort((x,y)=>Math.min(y.rateA??0,y.rateB??0)-Math.min(x.rateA??0,x.rateB??0)||compare(x.term,y.term)).slice(0,limit);
}
function hist(w){const h=w?.metrics?.sentence_hist;if(!h||!Array.isArray(h.labels)||!Array.isArray(h.counts)||h.labels.length!==h.counts.length)return null;return {labels:h.labels.map(String),counts:h.counts.map(x=>finite(x)&&x>=0?x:0)};}
function csv(rows){const esc=v=>{let s=String(v??'');if(/^[=+@\-]/.test(s)&&typeof v==='string')s="'"+s;return '"'+s.replace(/"/g,'""')+'"';};return rows.map(r=>r.map(esc).join(',')).join('\r\n')+'\r\n';}
return {VIEWS,MARKS,toLatin,toCyrillic,normalise,finite,unit,wordCount,yearValue,low,authorOf,titleOf,compare,hash,percent,stableKey,load,lookup,values,years,filterWorks,makeNodes,pair,defaultThreshold,stabilityAvailable,graph,nearest,top,shared,hist,csv};
});
