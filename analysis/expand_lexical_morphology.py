import gzip,json,re,unicodedata,collections,functools,pathlib,hashlib
import argparse
cli=argparse.ArgumentParser(description='Expand an attested origin dictionary with all-analyses srLex morphosyntactic forms.')
cli.add_argument('dictionary',type=pathlib.Path,help='Original Kaikki-based dictionary JSON')
cli.add_argument('srlex',type=pathlib.Path,help='Downloaded srLex_v1.3.gz from https://hdl.handle.net/11356/1233')
cli.add_argument('output',type=pathlib.Path)
args=cli.parse_args();D=json.load(open(args.dictionary));forms=D['forms'];base_count=len(forms);LAT=dict(zip('абвгдђежзијклљмнњопрстћуфхцчџш','a b v g d đ e ž z i j k l lj m n nj o p r s t ć u f h c č dž š'.split()))
@functools.lru_cache(maxsize=200000)
def norm(w):
 w=unicodedata.normalize('NFC',w.casefold())
 if re.fullmatch('[a-zčćšžđ]+',w):return w
 w=''.join(c if c in 'čćšžđ' else ''.join(z for z in unicodedata.normalize('NFD',c) if not unicodedata.combining(z)) for c in w)
 w=''.join(LAT.get(c,c) for c in w)
 return w if re.fullmatch('[a-zčćšžđ]+',w) else ''
heads={}
for key,(g,lemmas) in forms.items():
 for h in lemmas:
  n=norm(h)
  if n==key and n in forms:heads[n]=forms[n]
# historically/dialectally attested independent lexical entries. Both senses
# have Turkish etymons; retain the sense ambiguity, not an invented lemma.
supp={'džemija':{'group':'turkish','lemma':'džemija','sources':[{'title':'Franz Miklosich, Die türkischen Elemente in den südost- und osteuropäischen Sprachen (1884), gemi entry: Serbian djemija/dzemija (ship)','url':'https://books.google.com/books/about/Die_t%C3%BCrkischen_Elemente_in_den_s%C3%BCdost.html?id=IMoGAAAAQAAJ'},{'title':'Adela Jašarević, Fonetsko-fonološke osobine govora Tuzle na kraju devetnaestog stoljeća, Bosanski jezik 14 (2017), p. 33 of PDF: džamija/džemija','url':'https://untz.ba/wp-content/uploads/2021/02/Bosanski_jezik_2017.pdf#page=33'},{'title':'Wiktionary Serbo-Croatian džamija, Ottoman Turkish cami','url':'https://en.wiktionary.org/wiki/d%C5%BEamija#Serbo-Croatian'}]}}
# Only specified historical forms, not a generic suffix stemmer.
for w in ['džemija','džemije','džemiji','džemiju','džemijom','džemijama','džemijo']:
 if w not in forms:forms[w]=[0,['džemija']]
heads['džemija']=forms['džemija']
# Frequency audit identified these previously missing headwords; dictionary
# etymologies independently confirmed, grammatical forms from srLex only.
for lemma,g,sid,donor in [
 ('iguman',6,'fVtjXhc%3D','Byzantine Greek hēgoumenos'),
 ('vezir',0,'f19uXRh%2B','Turkish, via Arabic'),
 ('arhimandrit',6,'elxkUQ%3D%3D','Greek arkhimandrites'),
 ('profesor',7,'dl9iXBg%3D','Latin professor')]:
 if lemma not in forms:
  supp[lemma]={'group':D['groups'][g],'lemma':lemma,'sources':[{'title':'Hrvatski jezični portal, '+lemma+' — etymology: '+donor,'url':'https://hjp.znanje.hr/index.php?id='+sid+'&show=search_by_id'}]}
  forms[lemma]=[g,[lemma]]
  heads[lemma]=forms[lemma]

# srLex groups adjacent sorted wordforms, so streaming retains all competing
# lemmata; unknown/proper-name alternatives prevent new assignments.
new=0;ambig=0;last=None; lemmas=set(); pos=set();count=0
def flush(word,le,po):
 global new,ambig
 if not word or len(word)<2 or word in forms:return
 if 'PROPN' in po:return
 vs=[heads.get(x) for x in le]
 if not vs or any(v is None for v in vs):return
 if len(set(v[0] for v in vs))!=1:ambig+=1;return
 forms[word]=[vs[0][0],sorted({h for v in vs for h in v[1]})];new+=1
# srLex raw words sorted, normalized conversion of script may collide: keep
# disallowed collisions globally with one byte status per normalized word.
seen={}
with gzip.open(args.srlex,'rt',encoding='utf8') as f:
 for l in f:
  z=l.rstrip('\n').split('\t')
  if len(z)<5:continue
  raw=z[0]
  if raw!=last:
   if last is not None:
    w=norm(last);le=tuple(sorted(lemmas));vs=[heads.get(x) for x in le];v=None
    if w and w not in forms and len(w)>1 and 'PROPN' not in pos and vs and all(vs) and len({x[0] for x in vs})==1:v=(vs[0][0],tuple(sorted({h for x in vs for h in x[1]})))
    if w and w not in forms:
     if w not in seen:seen[w]=v
     else:
      prev=seen[w]
      if prev is None or v is None or prev[0]!=v[0]:seen[w]=None
      else:seen[w]=(v[0],tuple(sorted(set(prev[1])|set(v[1]))))
   last=raw;lemmas=set();pos=set()
  lemmas.add(norm(z[1]));pos.add(z[4]);count+=1
if last: # process final row, generally symbol
 flush(norm(last),lemmas,pos)
for w,v in seen.items():
 if v is not None and w not in forms:forms[w]=[v[0],list(v[1])];new+=1
D['version']='2026-12-29-v2';D['morphology']={'title':'Inflectional lexicon srLex 1.3','author':'Nikola Ljubešić','url':'https://hdl.handle.net/11356/1233','license':'CC BY-SA 4.0','data_sha256':hashlib.sha256((args.srlex).read_bytes()).hexdigest(),'rows_examined':count,'added_forms':new,'method':'All srLex analyses for each normalized wordform must lead to a single already attested immediate-donor family. Unknown/proper-name/competing analyses excluded. No suffix truncation.'};D['supplemental_sources']=supp
D['forms']=dict(sorted(forms.items()))
json.dump(D,open(args.output,'w'),ensure_ascii=False,separators=(',',':'));print('base',base_count,'new',new,'total',len(forms),'rows examined',count, 'lemmas', len(heads),'examples',{w:forms.get(w) for w in ['general','generale','generala','generalu','generalima','džemija','džemiji','džemije']})
