#!/usr/bin/env python3
import json, pathlib, collections, hashlib, re, urllib.parse, xml.etree.ElementTree as ET, gzip, sys, unicodedata
P=pathlib.Path('repo'); M=pathlib.Path('metadata'); C=pathlib.Path('source-cache')
D=P/'data/cross-corpus'; L=P/'data/lexical-origin'; B='https://serbian-literature.github.io/'
sys.path.insert(0,str(P/'analysis'))
from cross_corpus_v1 import row,metrics,translit
# avoid running build_lex module while using exact normalizer
LAT=dict(zip('абвгдђежзијклљмнњопрстћуфхцчџш','a b v g d đ e ž z i j k l lj m n nj o p r s t ć u f h c č dž š'.split()))
def norm(w):
 w=unicodedata.normalize('NFC',w.casefold())
 w=''.join(c if c in 'čćšžđ' else ''.join(z for z in unicodedata.normalize('NFD',c) if not unicodedata.combining(z)) for c in w)
 w=''.join(LAT.get(c,c) for c in w)
 return w if re.fullmatch('[a-zčćšžđ]+',w) else ''
dic=json.load(open(L/'dictionary.json')); forms=dic['forms'];groups=dic['groups']
def load(p):return json.load(open(p))
def meta(p):return load(M/p)
def dump(p,x):p.parent.mkdir(exist_ok=True,parents=True);p.write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
def sha(t):return hashlib.sha256(t if isinstance(t,bytes) else t.encode()).hexdigest()
def cached(s,p):
 u=p if p.startswith(('http://','https://')) else urllib.parse.urljoin(B+s+'/',p)
 return (C/(sha(u)+'.bin')).read_bytes()
def text(s,p):return cached(s,p).decode('utf-8')
def normalize_author(s):return ' '.join(re.findall('[a-zčćšžđ]+',translit(str(s)).lower()))
def known(a):return a and a.strip() not in ('Непознат аутор','Непознат','Анонимно','Аноним','Anonymous','Unknown') and not a.startswith('Непознат ')
def vector(tokens):
 out=[0]*(len(groups)+1)
 for w,n in tokens.items():
  out[0]+=n
  if (f:=forms.get(norm(w))) is not None:out[f[0]+1]+=n
 return out
def lex(text,lang):
 return vector(collections.Counter(re.findall(r'[^\W\d_]+',text))) if lang in ('sr','sr-Latn','sr-Cyrl','hr','sh','SH') else None
oldm=load(D/'manifest.json'); oldp=load(D/oldm['provenance']);oldov=load(D/oldm['overrides']); oldrows={}
for s,ps in oldm['parts'].items():
 for p in ps:
  for r in load(D/p):
   k=s+':'+r[0]
   if (z:=oldov.get(k,r)) is not None:oldrows[k]=z
rows=collections.defaultdict(list);provenance={};lexrows={}; catalogue={}; coverage=collections.defaultdict(dict); unmeasured=[]; issues=[];work_map={}
def mark(s,i,title,a,why,url=None):
 coverage[s][i]=why
 if why not in ('measured','analysis-only','measured-partial'):
  unmeasured.append([s,i,title,a,why,url or '/'+s+'/'])
def append(s,i,title,a,lang,t,url,canonical=None,role='source',version=None,reader_sha=None,status='measured',workid=None,source_format='text',author_id=None,method='source-descriptive-v1'):
 if not t.strip() or '<!doctype html' in t[:100].lower():raise ValueError('empty or HTML')
 if not a:a='Непознат аутор'
 k=s+':'+i; w=workid or i
 canon=canonical or oldp.get(k,{}).get('canonical') or s+':'+w
 r=row(i,title,a,lang,url,t);r[5]=method
 if not r[7]:raise ValueError('no word tokens')
 pr={'canonical':canon,'role':role,'access':'local-verified' if status=='measured' else 'local-partial','work_id':w,'author_key':normalize_author(a) if known(a) else None,'reader_sha256':reader_sha or sha(t),'reader_source_format':source_format}
 if version:pr.update(version=version,variant=i!=w)
 if author_id:pr['source_author_id']=author_id
 rows[s].append(r);provenance[k]=pr; work_map[k]=r
 coverage[s][w]='measured' if coverage[s].get(w) in ('measured',) or status=='measured' else status
 lv=lex(t,lang);lexrows[k]=lv
 if i==w or s+':'+w not in catalogue:catalogue[s+':'+w]=lv
def old_fallback(s,x):
 i=x['id'];k=s+':'+i
 r=oldrows.get(k)
 if not r:return False
 # explicitly retain the earlier exact analyzed source only. It is not the current reader version.
 pr=dict(oldp.get(k,{}));pr.update(canonical=pr.get('canonical',k),role=pr.get('role','source'),access='analysis-source',work_id=i,author_key=normalize_author(r[2]) if known(r[2]) else None)
 rows[s].append(r);provenance[k]=pr;work_map[k]=r
 lf=P/'data/descriptive/lexicon'/f'{i}.json';lv=None
 if lf.exists():
  ld=load(lf)
  if ld.get('text_sha256')==r[6] and sum(z[2] for z in ld['rows'])==ld['total']:
   lv=vector(collections.Counter({z[0]:z[2] for z in ld['rows']}))
 lexrows[k]=catalogue[k]=lv
 coverage[s][i]='analysis-only'
 return True
def fail(s,i,title,a,e,url=None):
 issues.append([s,i,str(e)]);mark(s,i,title,a,'source-verification-failed',url)
# THEORIA: prefer the actual original rather than translated Serbian witness
for x in meta('theoria/corpus/catalogue.json'):
 i=x['id'];a=x.get('author_sr');title=x['title_sr'];u='/theoria/#delo/'+i
 try:
  lng=x.get('original_language') or 'sr';p=x.get('original_path') or (x.get('en_path') if lng=='en' else x.get('sr_path'))
  if not p:mark('theoria',i,title,a,'bibliographic',u);continue
  t=text('theoria',p);h=sha(t)
  expect=[x.get('original_sha256')] if x.get('original_path') else ([x.get('source_sha256'),x.get('translation_sha256')] if lng=='en' else [x.get('sha256'),x.get('source_sha256')])
  ex=[z for z in expect if z]
  if ex and h not in ex:raise ValueError('hash mismatch: '+h)
  if lng!='sr' and not x.get('original_path') and lng not in ('en',) and h!=x.get('original_sha256'):
   # A German catalog record T348 has historical Serbian translation only. Respect earlier provenance if so.
   if (oldp.get('theoria:'+i,{}).get('role')=='historical-translation') or (i=='T348'):
    lng='sr';role='historical-translation'
   else:role='source'
  else:role='source'
  append('theoria',i,title,a,lng,t,u,role=role,reader_sha=h,source_format=p)
 except Exception as e:fail('theoria',i,title,a,e,u)
# drama, vita, fabula
def xml_text(b):
 if b[:2]==b'\x1f\x8b':b=gzip.decompress(b)
 root=ET.fromstring(b);body=next((z for z in root.iter() if z.tag.split('}')[-1]=='body'),None)
 if body is None:raise ValueError('no TEI body')
 out=[];units={'head','p','l','stage','speaker','ab'}
 def walk(z):
  if z.tag.split('}')[-1] in units:
   t=' '.join(''.join(z.itertext()).split())
   if t:out.append(t)
  else:
   for zz in list(z):walk(zz)
 walk(body)
 return '\n'.join(out)
for s in ('drama','vita','fabula'):
 for x in meta(s+'/catalog.json'):
  i=x['id'];a=x['author'];title=x['title'];u='/'+s+'/#delo/'+i
  if x.get('bibliography_only'):mark(s,i,title,a,'bibliographic',u);continue
  try:
   role='source';lng=x.get('original_language') or 'sr';status='measured';fmt='text'
   if x.get('text_files'):
    t=''.join(text(s,p) for p in x['text_files']);rh=sha(t);fmt='multipart-txt'
   elif x.get('tei'):
    p=x.get('local_tei') or x.get('source_url')
    b=cached(s,p);t=xml_text(b);rh=sha(b);fmt='tei-body'
   elif x.get('text') or x.get('parts'):
    p=x.get('text') or i+'.txt';t=text(s,p);rh=sha(t);fmt=p
   else:
    if old_fallback(s,x):continue
    mark(s,i,title,a,'unhosted-text',u);continue
   if x.get('sha256') and x['sha256']!=rh and not x.get('tei'):raise ValueError('catalogue hash mismatch: '+rh)
   canon=None
   if (m:=re.fullmatch(r'/theoria/corpus/(?:sr|original)/([^/.]+)(?:\.[a-z]+)?\.txt',x.get('text',''))):canon='theoria:'+m.group(1)
   if x.get('canonical_acta_url'):canon='acta:'+x['canonical_acta_url'].split('/')[-1]
   if x.get('source_review','').lower().startswith('само ') or x.get('partial'):role='partial';status='measured-partial'
   append(s,i,title,a,lng,t,u,canonical=canon,role=role,reader_sha=rh,status=status,source_format=fmt)
  except Exception as e:
   if s=='fabula' and not x.get('text') and not x.get('local_tei') and old_fallback(s,x):issues.append([s,i,'retained prior analysis-only source: '+str(e)])
   else:fail(s,i,title,a,e,u)
# Poesia: all source witnesses, exact JSON stanzas reconstruction; verify against TXT hash.
authors={x['id']:x['name'] for x in meta('poesia/data/authors.json')}
poems=[x for p in meta('poesia/data/poems.json')['parts'] for x in meta('poesia/'+p)]
for p in poems:
 i=p['id'];a=authors.get(p['author_id']);title=p['title'];u='/poesia/#pesma/'+i
 candidates=[v for v in p['versions'] if v.get('kind') in ('source','original') and v.get('stanzas')]
 # choose complete before fragment for primary. Alternate versions kept individually.
 candidates.sort(key=lambda v:v.get('status')!='complete')
 if not candidates:mark('poesia',i,title,a,'unhosted-text',u);continue
 for n,v in enumerate(candidates):
  j=i if n==0 else i+'~'+v['id']
  try:
   t='\n\n'.join('\n'.join(l['text'] for l in st['lines']) for st in v['stanzas'])+'\n';h=sha(t)
   expected=v.get('text_sha256') or v.get('card',{}).get('sha256')
   # Legacy indentation and verse-paratext may differ from downloadable TXT.
   # Hash the actual structured reader display and separately retain TXT field.
   role='source' if v.get('status')=='complete' else 'partial'
   append('poesia',j,title,a,'sr',t,u,role=role,version=v['id'],reader_sha=h,source_format='json-stanza-lines',status='measured' if role=='source' else 'measured-partial',workid=i,author_id=p['author_id'])
   provenance['poesia:'+j]['downloadable_txt_sha256']=expected
   provenance['poesia:'+j]['downloadable_txt_equals_reader_lines']=bool(expected and h==expected)
  except Exception as e:fail('poesia',i,title,a,e,u)
# ACTA
for x in meta('acta/data/contributions.json'):
 i=x['id'];a=x.get('author');title=x['title'];u='/acta/#prilog/'+i
 if not x.get('sr_path') or x.get('text_status')!='complete':mark('acta',i,title,a,'bibliographic',u);continue
 try:append('acta',i,title,a,'sr',text('acta',x['sr_path']),u,source_format=x['sr_path'],author_id=x.get('author_id'))
 except Exception as e:fail('acta',i,title,a,e,u)
# EPISTULAE: apply public patches exactly as reader does and expand accessions
m=meta('epistulae/data/letter-batches.json');docs=[]
def load_letter(p):
 b=(M/'epistulae'/p).read_bytes();return json.loads(gzip.decompress(b) if p.endswith('.gz') else b)
for f in m['batches']:docs.extend(load_letter(f['path']))
assert len(docs)==m['count']==len({x['id'] for x in docs})
byid={x['id']:x for x in docs}
for p in m['source_patches']:
 for z in load_letter(p['path']):
  if z['id'] not in byid or byid[z['id']].get('source_sha256')!=z['old_source_sha256']:
   issues.append(['epistulae-patch',z['id'],'same source-patch validation failed as browser']);continue
  byid[z['id']].update(z['changes'])
docs+=meta('epistulae/data/supplement.json')
idx=meta('epistulae/data/accessions.json')
for z in idx['records']:
 i,grp,sender,recipient,date,place,src,title,url,resource,lng,topic,pages,extra=z
 docs.append({'id':i,'title':title,'sender_id':sender,'sender_name_sr':idx['agents'][sender][0],'language':lng,'source_url':url,**extra})
assert len(docs)==len({x['id'] for x in docs})
for x in docs:
 i=x['id'];a=x.get('sender_name_sr');title=x.get('title') or ('Писмо · '+str(x.get('date','')));u='/epistulae/#letter/'+i
 t=x.get('text_original') or x.get('text_sr'); lng=x.get('language') or 'sr'
 if not t:mark('epistulae',i,title,a,'bibliographic',u);continue
 role=oldp.get('epistulae:'+i,{}).get('role','source')
 if not x.get('text_original') and lng!='sr':lng='sr';role='historical-translation'
 if role=='historical-translation' and x.get('text_original'):lng=x.get('language') or 'en'
 try:append('epistulae',i,title,a,lng,t,u,role=role,author_id=x.get('sender_id'),source_format='letter-json-text-original' if x.get('text_original') else 'letter-json-text-sr')
 except Exception as e:fail('epistulae',i,title,a,e,u)
# GENS anonymous texts are measured as texts, never attributed to collectors/singers.
manifest=meta('gens/corpus/manifest.json');linked=set(manifest['linked_originals'])
poem_items={}
for p in meta('gens/corpus/poem-shards.json')+['poems-sima-02.json','poems-vila-links.json','poems-zlatanovic-links.json']:
 for x in json.loads(cached('gens','corpus/'+p)):poem_items[x['id']]=x
gmap={}
try:
 v=meta('gens/corpus/variant-groups.json');v=v['groups'] if isinstance(v,dict) else v;v+=meta('gens/corpus/variant-groups-extension.json')
 for g in v:
  for i in g['variant_ids']:gmap[i]=g['canonical_id']
except Exception as e:issues.append(['gens','variant groups',str(e)])
for cat,docs in [('song',list(poem_items.values())),('tale',meta('gens/corpus/tales.json')),('short',meta('gens/corpus/short-forms.json'))]:
 for x in docs:
  i=x['id'];title=x['title_sr']; route={'song':'delo','tale':'pripovetka','short':'kratka-forma'}[cat];u='/gens/#'+route+'/'+i
  # authorship only explicit exact source identified, or verified prior baseline
  a=x.get('identified_text_author_sr') or (oldrows.get('gens:'+i,[None,None,None])[2])
  if not x.get('text') or i in linked or x.get('source_status')=='linked_original':
   mark('gens',i,title,a,'bibliographic',u);continue
  try:
   c='gens:'+str(gmap.get(i) or x.get('variant_of') or i)
   append('gens',i,title,a,'sr',x['text'],u,canonical=c,role='partial' if x.get('historical_fragment') else 'source',status='measured-partial' if x.get('historical_fragment') else 'measured',source_format='gens-json-text')
  except Exception as e:fail('gens',i,title,a,e,u)
# Canonical merge: exact same text and exact normalized author across sections; preserve known previous identities.
pref=['theoria','poesia','epistulae','fabula','vita','drama','gens','acta']
priority=lambda s:pref.index(s)
same=collections.defaultdict(list)
for s,rr in rows.items():
 for r in rr:
  k=s+':'+r[0];pr=provenance[k]
  if pr['author_key']:same[(r[6],pr['author_key'])].append(k)
for keys in same.values():
 if len({k.split(':')[0] for k in keys})>1:
  keys.sort(key=lambda k:priority(k.split(':')[0]))
  c=provenance[keys[0]]['canonical']
  for k in keys:provenance[k]['canonical']=c
# canonical mapping in lex metrics and aggregation.
def choose(keys):
 return min(keys,key=lambda k:(provenance[k]['role']!='source',provenance[k]['access']=='analysis-source',provenance[k].get('variant',False),priority(k.split(':')[0])))
def aggr(kk):
 total=[0]*(len(groups)+1);n=0
 for k in kk:
  v=lexrows.get(k)
  if v is None:continue
  n+=1;total=[a+b for a,b in zip(total,v)]
 return {'witnesses':n,'counts':total}
canonical=collections.defaultdict(list);bysec=collections.defaultdict(lambda:collections.defaultdict(list));byauthor=collections.defaultdict(lambda:collections.defaultdict(list))
for k,r in work_map.items():
 pr=provenance[k];c=pr['canonical'];s=k.split(':')[0]
 # Origins are only counted from eligible original Serbian works, not translations.
 if pr.get('role')=='historical-translation':lexrows[k]=None;catalogue[s+':'+pr['work_id']]=None
 canonical[c].append(k);bysec[s][c].append(k)
 if pr.get('author_key'):byauthor[pr['author_key']][c].append(k)
auth_rows=[]
for a,cs in byauthor.items():
 ks=[choose(k) for k in cs.values()];eligible=[k for k in ks if lexrows[k] is not None]
 name=work_map[ks[0]][2]
 agg=aggr(eligible);auth_rows.append({'key':a,'author':name,'measured_works':len(cs),'lexical_works':agg['witnesses'],'counts':agg['counts'],'sections':sorted({k.split(':')[0] for keys in cs.values() for k in keys})})
# graph inputs are separately from exact previous V2 lexicon frequency ledgers, not cross corpus mismatch.
graphworks={}; graphauthors=collections.defaultdict(lambda:[0]*(len(groups)+1))
v2des=load(P/'data/descriptive/works.json')
for w in v2des:
 p=P/'data/descriptive/lexicon'/f"{w['id']}.json"
 if not p.exists():continue
 ld=load(p)
 if ld.get('text_sha256')!=w.get('text_sha256') or sum(r[2] for r in ld['rows'])!=ld['total']:continue
 v=vector(collections.Counter({z[0]:z[2] for z in ld['rows']})); graphworks[w['id']]=v
 k=w['author_id'];graphauthors[k]=[a+b for a,b in zip(graphauthors[k],v)]
# publication manifest; all original rows untouched as archive.
parts={};counts={}
for s,rr in rows.items():
 counts[s]=len(rr);parts[s]=[]
 for n in range(0,len(rr),500):
  f=f'{s}-20261228-{n//500:02}.json';parts[s].append(f);dump(D/f,rr[n:n+500])
# chunk provenance by sections to avoid tool payload limits
provparts=[]
for s in rows:
 q={k:v for k,v in provenance.items() if k.startswith(s+':')}
 for n in range(0,len(q),750):
  f=f'provenance-20261228-{s}-{n//750:02}.json';provparts.append(f);dump(D/f,dict(list(q.items())[n:n+750]))
av={s:dict(collections.Counter(cs.values())) for s,cs in coverage.items()}
manifest={'version':'2026-12-28','schema':'cross-corpus descriptive witnesses; exact current reader hashes, canonically grouped; anonymous GENS separate','fields':oldm['fields'],'parts':parts,'counts':counts,'provenance_parts':provparts,'unique_linked_work_groups':len(canonical),'coverage':av,'method_notes':oldm['method_notes'],'source_snapshot':{'poesia':'1,602 exact current catalogue works; all source stanzas reconstructed','theoria':'485 current catalogue entries','epistulae':str(len(docs))+' current catalogue entries, manifest patches applied','data':'Current public reading-source catalogue snapshots as fetched 2026-12-28; nonhosted rows not fabricated.'}}
dump(D/'manifest.json',manifest)
dump(D/'coverage-20261228.json',{'counts':av,'unmeasured':unmeasured,'issues':issues})
agg={'groups':groups,'schema':'count tuple [total tokens, then lexical source family counts in groups order]','global':aggr([choose(k) for k in canonical.values()]),'sections':{s:aggr([choose(k) for k in d.values()]) for s,d in bysec.items()},'authors':len(auth_rows),'coverage':av,'dictionary':'dictionary.json','method':'Conservative exact form matching; immediately-attested donor, not ultimate ancestry or exhaustive etymology.'}
# file size compact: indexed catalogue, per-work witness metrics, author aggregates, V2 graph metrics
dump(L/'manifest.json',agg)
dump(L/'authors.json',sorted(auth_rows,key=lambda x:x['author']))
dump(L/'catalogue.json',catalogue)
dump(L/'graph.json',{'groups':groups,'works':graphworks,'authors':graphauthors})
# full witness index partitioned by section (same canonical priority available from cross data)
for s in rows:dump(L/f'{s}.json',{k.split(':',1)[1]:v for k,v in lexrows.items() if k.startswith(s+':')})
print('COUNTS',counts,'unique',len(canonical),'authors',len(auth_rows),'coverage',av,'issues',len(issues),'graph',len(graphworks),len(graphauthors));print('aggregate',agg['global']);print('issues',issues[:35]);print('lex nulls',collections.Counter(k.split(':')[0] for k,v in lexrows.items() if v is None))
