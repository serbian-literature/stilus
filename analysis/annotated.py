import json,re,pathlib,urllib.request,concurrent.futures,collections as C,time
from lxml import etree as E
from analyze import cyr,ngrams
P=pathlib.Path('annotations');P.mkdir(exist_ok=True)
refs={'ELTeC-srp':'355cea8f2e9f47e16b207d8fae1a6a22409231a4','ELTeC-srp-ext':'a05307ddedcf31022e6bcf9cc594562762d4f96b'}
inputs=json.load(open('eltec-input.json'))
known_extra={r['id'] for r in json.load(open('eltec-rejected.json')) if 'license' in r['reason'] and r['id'] not in ['SRP18792']}
jobs=[(r['id'],r['source_filename']) for r in inputs if r['source_repo']=='ELTeC-srp']
for r in json.load(open('eltec-rejected.json')):
 if r['id'] in known_extra and '/ELTeC-srp/' in r['source_url']:jobs.append((r['id'],r['source_url'].split('/')[-1]))
ns={'t':'http://www.tei-c.org/ns/1.0'}
def tag(e):return e.tag.split('}')[-1] if isinstance(e.tag,str) else ''
skip={'note','head','l','lg','figure','figDesc','fw','stage'}
def work(item):
 id,name=item;dest=P/f'{id}.json'
 if dest.exists():return id,'cached'
 u=f'https://raw.githubusercontent.com/COST-ELTeC/ELTeC-srp/{refs["ELTeC-srp"]}/level2/{name[:-4]}-L2.xml'
 try:
  b=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Stilus scholarly corpus'}),timeout=90).read()
  root=E.fromstring(b)
  body=root.find('.//t:text/t:body',ns)
  if body is None:raise ValueError('no body')
  word=C.Counter();phr=C.Counter();total=0
  for para in body.xpath('.//t:p | .//t:ab',namespaces=ns):
   if any(tag(a) in skip for a in para.iterancestors()):continue
   seq=[]
   for w in para.xpath('.//t:w',namespaces=ns):
    if any(tag(a) in skip for a in w.iterancestors()):continue
    term=cyr(''.join(w.itertext()).casefold());pos=w.get('pos','')
    if not term or not pos or pos in ['X','PUNCT','SYM','_']:continue
    word[(term,pos)]+=1;seq.append(pos);total+=1
   for k in (2,3,4):phr.update(' '.join(g) for g in ngrams(seq,k))
  if not total:raise ValueError('no POS tokens')
  groups={}
  for pos in sorted(set(p for t,p in word)):groups[pos]=[[t,c] for (t,q),c in sorted(word.items(),key=lambda x:-x[1]) if q==pos][:100]
  res={'id':id,'source_url':u,'total_annotated':total,'word_pos_counts':[[t,p,n] for (t,p),n in word.most_common(2000)],'words_by_pos':groups,'pos_phrase_counts':[[t,n] for t,n in phr.most_common(100)],'method':'ELTeC Level 2 (Unitex tokenisation; TreeTagger UD POS and lemmatisation, source annotation; not manually revalidated)','license':'CC BY 4.0'}
  dest.write_text(json.dumps(res,ensure_ascii=False),encoding='utf8');return id,total
 except Exception as e:return id,str(e)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
 for j,r in enumerate(ex.map(work,jobs),1):
  print(j,*r,flush=True)
