#!/usr/bin/env python3
"""Extract conservative immediately-attested borrowing families and explicit full-form inflections."""
import json,re,unicodedata,hashlib,collections,pathlib
LAT=dict(zip('абвгдђежзијклљмнњопрстћуфхцчџш','a b v g d đ e ž z i j k l lj m n nj o p r s t ć u f h c č dž š'.split()))
GROUPS=['turkish','german','french','italian','hungarian','russian','greek','latin','english','arabic','persian']
LANG_CODES={
 'turkish':['ota','tr'],'german':['de','de-at','bar','gsw','gmh','goh','yi','nds'],'french':['fr','fro','frm'],'italian':['it','vec','dlm','nap','scn'],'hungarian':['hu'],'russian':['ru'],'greek':['el','grc','gkm','grc-koi'],'latin':['la','la-med','la-lat','la-new','la-vul','la-eccl'],'english':['en','en-us','enm','ang'],'arabic':['ar','arz','apc','acm'],'persian':['fa','fa-cls','pal']}
NAMES={
'turkish':['Ottoman Turkish','Turkish'],'german':['Austrian German','Alemannic German','Middle High German','Old High German','Low German','German','Bavarian','Yiddish'],'french':['Old French','Middle French','French'],'italian':['Italian','Venetian','Dalmatian','Neapolitan','Sicilian'],'hungarian':['Hungarian'],'russian':['Russian'],'greek':['Ancient Greek','Byzantine Greek','Medieval Greek','Koine Greek','Greek'],'latin':['Medieval Latin','Late Latin','New Latin','Vulgar Latin','Ecclesiastical Latin','Latin'],'english':['Middle English','Old English','American English','English'],'arabic':['Arabic'],'persian':['Classical Persian','Middle Persian','Persian']}
codegroup={c:k for k,v in LANG_CODES.items() for c in v}
namegroup={n:k for k,v in NAMES.items() for n in v}
namepat='|'.join(re.escape(n) for n in sorted(namegroup,key=len,reverse=True))
pattern=re.compile(r'^(?:(?:Borrowed|Learned borrowing|Adapted borrowing) from|From) ('+namepat+r')\b',re.I)
namegroup={n.lower():g for n,g in namegroup.items()}
def norm(w):
 w=unicodedata.normalize('NFC',w.casefold())
 w=''.join(c if c in 'čćšžđ' else ''.join(z for z in unicodedata.normalize('NFD',c) if not unicodedata.combining(z)) for c in w)
 w=''.join(LAT.get(c,c) for c in w)
 return w if re.fullmatch('[a-zčćšžđ]+',w) else ''
def explicit(x):
 txt=x.get('etymology_text','') or ''
 # competing explicit first source (e.g. German or French) is retained as ambiguous.
 groups=set(); direct=[]
 for t in x.get('etymology_templates',[]):
  a=t.get('args',{}); name=t.get('name','')
  if a.get('1')!='sh':continue
  if name in ('bor','bor+','borrowed','lbor','lbor+','learned borrowing','abor','abor+','adapted borrowing') and a.get('2') in codegroup:direct.append((codegroup[a['2']],a['2']))
  elif name in ('etymon','ety') and a.get('2') in (':bor',':lbor',':abor'):
   c=(a.get('3') or '').split(':')[0]
   if c in codegroup:direct.append((codegroup[c],c))
 if direct:
  groups.update(k for k,c in direct)
 # Generic "From [language]" only with immediate donor phrasing; longer chains not counted.
 match=pattern.match(txt)
 if match:
  group=namegroup[match.group(1).lower()]
  groups.add(group)
  sentence=txt.split('\n')[0].split(', from ')[0].split('. ')[0]
  for alt in re.finditer(r'\bor ('+namepat+r')\b',sentence,re.I):
   groups.add(namegroup[alt.group(1).lower()])
 if not groups:
  for s in x.get('senses',[]):
   for c in s.get('categories',[]):
    n=c.get('name','') if isinstance(c,dict) else c
    m=re.match(r'Serbo-Croatian (?:adapted borrowings|learned borrowings|terms borrowed) from (.*)',n)
    if m and m[1].lower() in namegroup:groups.add(namegroup[m[1].lower()])
 return groups
def variants(x):
 for f in x.get('forms',[]):
  tags=set(f.get('tags',[]));form=f.get('form','')
  if f.get('source') in ('declension','conjugation') and tags.intersection({'nominative','genitive','dative','accusative','vocative','locative','instrumental','singular','plural','first-person','second-person','third-person','participle','infinitive','imperative','present','past','future','comparative','superlative'}):yield form
  elif tags.intersection({'Cyrillic','canonical','Latin'}):yield form
  elif 'alternative' in tags and not tags.intersection({'demonym','relational'}):yield form
source=pathlib.Path('lex/kaikki.jsonl')
entries=[]
for l in source.open():
 x=json.loads(l); word=x.get('word','');base=norm(word);pos=x.get('pos')
 if not base or len(base)<2 or pos in ('character','punct','symbol','prefix','suffix','infix','interfix','particle') :continue
 tags=[set(z.get('tags') or []) for z in x.get('senses',[])]
 et=explicit(x) if pos!='name' else set()
 refs={norm(v['word']) for z in x.get('senses',[]) for key in ('form_of','alt_of') for v in z.get(key,[]) if isinstance(v,dict) and v.get('word')}
 refs.discard('')
 pure_ref=bool(refs) and all(z.intersection({'form-of','alt-of','alternative'}) for z in tags) and not et
 forms={norm(w) for w in variants(x)} | {base}; forms.discard('')
 forms={f for f in forms if len(f)>=2}
 entries.append((word,base,et,refs,pure_ref,forms,pos))
# Determine head lexical origins, excluding pure inflection references. Any
# competing unknown origin or genuine homograph prevents assigning that spelling.
heads=collections.defaultdict(set)
for word,base,et,refs,pure,forms,pos in entries:
 if not pure:heads[base].update(et or {'?'})
assign=collections.defaultdict(set);sources=collections.defaultdict(set)
for word,base,et,refs,pure,forms,pos in entries:
 if pure:
  et=set().union(*(heads.get(ref,{'?'}) for ref in refs))
 elif not et:et={'?'}
 for f in forms:
  assign[f].update(et)
  if len(et)==1 and '?' not in et:sources[f].add(word)
dictionary={}
for f,h in assign.items():
 if len(h)==1 and '?' not in h:
  key=next(iter(h));dictionary[f]=[GROUPS.index(key),sorted(sources[f])]
print('entries',len(entries),'recognized forms',len(dictionary),'groups',collections.Counter(GROUPS[v[0]] for v in dictionary.values()))
print({k:dictionary.get(k) for k in ['avlija','avliju','šunka','šunkom','čaršija','kafa','prozor','komšija','šraf','banka','račun','špajz']})
result={'version':'2026-12-28-v1','source':{'url':'https://kaikki.org/dictionary/Serbo-Croatian/index.html','data_url':'https://kaikki.org/dictionary/Serbo-Croatian/kaikki.org-dictionary-SerboCroatian.jsonl','dump_date':'2026-10-01','license':'CC BY-SA and GFDL (Wiktionary contributors)','attribution':'English Wiktionary, Serbo-Croatian entries, retrieved via Wiktextract / Kaikki.org. Each form includes originating dictionary headword(s); dictionary links https://en.wiktionary.org/wiki/{headword}#Serbo-Croatian.'},'groups':GROUPS,'forms':dictionary}
pathlib.Path('repo/data/lexical-origin').mkdir(exist_ok=True)
json.dump(result,open('repo/data/lexical-origin/dictionary.json','w'),ensure_ascii=False,separators=(',',':'))
