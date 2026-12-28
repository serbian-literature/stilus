#!/usr/bin/env python3
"""Derive exact render-focused web assets; source corpus files are preserved."""
import json,pathlib,hashlib,collections
d=pathlib.Path('data')
def load(path):return json.load(open(path))
def write(path,value):pathlib.Path(path).write_text(json.dumps(value,ensure_ascii=False,separators=(',',':'))+'\n')
i=load('data/index.json');meta=load(i['similarity_meta']);prox=load('data/proximity/manifest.json');des=load('data/descriptive/manifest.json');agg=load('data/descriptive/aggregate.json');cross=load('data/cross-corpus/manifest.json')
works=[x for f in i['works'] for x in load(f)]
assert [w['id'] for w in works]==meta['ids']==prox['ids']==des['work_ids']
assert i['source_input_sha256']==prox['source_input_sha256']==meta['source_input_sha256']
write('data/works-bootstrap.json',{'source_input_sha256':i['source_input_sha256'],'ids':meta['ids'],'works':works})
v=load('data/proximity/validation.json');summary={k:{f:r.get(f) for f in ['eligible','strict_hits','rate','chance_mean']} for k,r in v['all_filtered'].items()}
write('data/proximity/validation-preview.json',{'all_filtered':summary,'source_sha256':hashlib.sha256(open('data/proximity/validation.json','rb').read()).hexdigest(),'source':'validation.json'})
cl=load('data/proximity/clusters.json');lite={k:x for k,x in cl.items() if k!='co_cluster_stability'}
write('data/proximity/clusters-preview.json',lite)
# The table shows at most 30 entries for each minimum length. Keep every tie at
# the 30th count, preserving client collation, not a guessed truncated ranking.
raw=load('data/descriptive/lexicon/global.json');rows=raw['rows'];chosen={}
for minimum in range(1,max(r[1] for r in rows)+1):
 eligible=[r for r in rows if r[1]>=minimum]
 threshold=sorted((r[2] for r in eligible),reverse=True)[min(29,len(eligible)-1)] if eligible else 0
 for r in eligible:
  if r[2]>=threshold:chosen[r[0]]=r
preview={k:v for k,v in raw.items() if k!='rows'}
preview['rows']=list(chosen.values());preview['preview_method']='Exact union of every top-30 count cut including all cutoff ties for every minimum letter length; full lexicon remains available.'
write('data/descriptive/lexicon/global-preview.json',preview)
home={'source_input_sha256':i['source_input_sha256'],'release_version':i['release_version'],'advanced_works':len(prox['ids']),'advanced_authors':len(prox['author_ids']),'source_words':agg['all_words'],'aggregate':agg,'descriptive':{k:des[k] for k in ['conjunction_registry','construction_registry']},'lex_preview':preview,'cross_groups':cross['unique_linked_work_groups'],'cross_witnesses':sum(cross['counts'].values())}
write('data/landing-bootstrap.json',home)
print('work rows',len(works),'global table preview',len(preview['rows']),'from',len(rows))
for p in ['data/works-bootstrap.json','data/proximity/validation-preview.json','data/proximity/clusters-preview.json','data/descriptive/lexicon/global-preview.json','data/landing-bootstrap.json']:print(p,pathlib.Path(p).stat().st_size)
# Exact list previews: include all ties at cutoff and all variants of the
# selected canonical groups. Full data are still read from section packs when
# filters, sorting, more, or export are requested.
cc=pathlib.Path('data/cross-corpus')
prov={k:v for p in cross['provenance_parts'] for k,v in load(cc/p).items()}
pref=['theoria','poesia','epistulae','fabula','vita','drama','gens','acta']
packed={};all_rows=[]
for sec,files in cross['parts'].items():
 entries=[]
 for f in files:
  for r in load(cc/f):
   p=prov[sec+':'+r[0]]
   entry=[sec,r,p]
   entries.append(entry);all_rows.append(entry)
 pack=f'web-{sec}.json'
 write(cc/pack,entries);packed[sec]=pack
def cpriority(e):
 sec,r,p=e
 return (0 if p['role']=='source' else 40)+(10 if p.get('variant') else 0)+pref.index(sec)
best={}
for e in all_rows:
 k=e[2]['canonical']
 if k not in best or cpriority(e)<cpriority(best[k]):best[k]=e
threshold=sorted((e[1][7] for e in best.values()),reverse=True)[74]
previewgroups={k for k,e in best.items() if e[1][7]>=threshold}
preview=[e for e in all_rows if e[2]['canonical'] in previewgroups]
write(cc/'web-index.json',{'version':cross['version'],'counts':cross['counts'],'coverage':cross['coverage'],'groups':len(best),'witnesses':len(all_rows),'languages':sorted({r[3] for _,r,_ in all_rows}),'packs':packed,'preview':preview})
l=pathlib.Path('data/lexical-origin');lm=load(l/'manifest.json')
orig=[e for p in l.glob('rank-*.json') for e in load(p)]
def opriority(e):return (e[9]!='source',e[10]=='analysis-source',e[11],pref.index(e[0]))
best={}
for e in orig:
 if e[3] not in best or opriority(e)<opriority(best[e[3]]):best[e[3]]=e
vlist=[e for e in best.values() if e[8] and e[8][0]]
threshold=sorted((e[8][1]/e[8][0]*100 for e in vlist),reverse=True)[74]
preview=[e for e in vlist if e[8][1]/e[8][0]*100>=threshold]
write(l/'web-index.json',{'manifest':lm,'total':len(best),'eligible':len(vlist),'preview':preview})
print('cross preview groups',len(previewgroups),'all',len(all_rows),'origin preview',len(preview),'eligible',len(vlist))
