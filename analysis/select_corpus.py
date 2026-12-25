import json,collections as C,re,hashlib,urllib.parse,pathlib
from analyze import cyr,tokens
basefiles=['eltec-input.json','additional-eltec-input.json']
extrafiles=['matavulj-input.json','wiki-input.json','wiki-extra-input.json']
rows=[];excluded=[]
for fname in basefiles+extrafiles:
 if pathlib.Path(fname).exists():
  for r in json.load(open(fname)):r['_batch']=fname;rows.append(r)
alias={'Лаза К. Лазаревић':'Лаза Лазаревић','Радоје М. Домановић':'Радоје Домановић','Јанко М. Веселиновић':'Јанко Веселиновић','Милан Ђ. Милићевић':'Милан Ђ. Милићевић'}
def letters(s):return ''.join(ch for ch in cyr(str(s).casefold()) if ch.isalnum())
def author_key(s):return ''.join(sorted(letters(v) for v in re.split(r'\s+',cyr(s)) if len(letters(v))>1))
def title_key(s):
 s=re.split(r'\s*:\s*',s)[0].strip()
 s=re.sub(r'\s*[.!?]?\s*\d+$','',s).strip()
 return letters(s)
# explicitly reject incomplete volume-only entries, rather than counting a partial chapter.
skip_ids={'SRP18891','SRP18923','SRP19025'} # Sw.1 and uncertain first part: excluded pending complete-source verification.
# alias alternate editions/titles by author, based upon source metadata.
t_alias={('Лаза Лазаревић','школскаиконаунашемселу'):'школскаикона'}
other=[]
for fname in ['theoria-catalogue.json','theoria-external.json']:
 other+=json.load(open(fname))
otherkeys={(author_key(r.get('author_sr','')),title_key(r.get('title_sr',''))) for r in other}
otherurls={urllib.parse.unquote(r.get('source_url','')).split('?')[0].split('#')[0].rstrip('/') for r in other if 'wikisource' in r.get('source_url','')}
def reason(r):
 if r['id'] in skip_ids:return 'part/volume only, full work not confirmed'
 if r.get('author_death',9999)>=1956:return 'rights cutoff not met'
 if r.get('words',0)<1000:return 'below threshold'
 if r.get('year') and r['year']>1930:return 'publication date after conservative rights cutoff'
 a=author_key(r['author']);t=title_key(r['title'])
 if (a,t) in otherkeys:return 'exact author+title overlap with Theoria'
 u=urllib.parse.unquote(r.get('source_page_url',r.get('source_url',''))).split('?')[0].split('#')[0].rstrip('/')
 if u in otherurls:return 'same Wikisource source as Theoria'
 return None
seenid=set();seenwork=set();seenhash=set();pool=[]
for r in rows:
 r=dict(r);r['author']=alias.get(r['author'],r['author'])
 if r.get('source_repo')=='ijek':
  file_id=r['source_filename'].split('_')[0]
  if file_id!=r['id']:r['source_catalogue_id']=r['id'];r['id']=file_id;r['id_note']='Repeated TEI xml:id disambiguated by unique repository filename.'
  r['title']=re.sub(r'\s*:\s*ELTeC-plus издање\s*$','',r['title'],flags=re.I)
 if (why:=reason(r)):
  excluded.append({'id':r['id'],'title':r['title'],'reason':why});continue
 ident=r['id'];auth=r['author'];a=author_key(auth);t=title_key(r['title']);t=t_alias.get((auth,t),t)
 # Remove only exact same title / source, never title-only collisions across different authors.
 normtext=' '.join(tokens(cyr(r['text'])))
 h=hashlib.sha256(normtext.encode()).hexdigest()
 if ident in seenid or (a,t) in seenwork or h in seenhash:
  excluded.append({'id':ident,'title':r['title'],'reason':'duplicate canonical authored work or exact normalized text'});continue
 seenid.add(ident);seenwork.add((a,t));seenhash.add(h);pool.append(r)
# All eligible source-grounded ELTeC texts; for stories choose balanced across authors with length/metadata preferred.
core=[r for r in pool if r['_batch'] in basefiles]
rem=[r for r in pool if r['_batch'] in extrafiles]
groups=C.defaultdict(list)
for r in rem:groups[r['author']].append(r)
for author,items in groups.items():items.sort(key=lambda r:(not bool(r.get('year')),-r['words'],r['title']))
chosen=list(core);counts=C.Counter(r['author'] for r in chosen)
while len(chosen)<200 and groups:
 author=min(groups,key=lambda a:(counts[a],-groups[a][0]['words'],a))
 chosen.append(groups[author].pop(0));counts[author]+=1
 if not groups[author]:del groups[author]
if len(chosen)<200:raise RuntimeError('Only '+str(len(chosen))+' distinct eligible complete texts')
for r in chosen:r.pop('_batch',None)
json.dump(chosen,open('input-works.json','w'),ensure_ascii=False)
json.dump(excluded,open('corpus-excluded.json','w'),ensure_ascii=False,indent=2)
print('pool',len(pool),'chosen',len(chosen),'authors',len(counts),'core',len(core),'words',sum(r['words'] for r in chosen));print('author concentrations',counts.most_common(12));print('excluded',excluded)
