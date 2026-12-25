#!/usr/bin/env python3
"""Stilus v1 pilot: deterministic, source-grounded offline stylometry.
Usage: python analyze.py input-works.json --out output --bootstrap 24
Input records contain complete cleaned narrative prose, with source metadata.
No machine-produced literary text, no invented POS or reviews.
"""
import argparse, collections as C, csv, hashlib, json, math, os, re, sys, unicodedata as U
from pathlib import Path
import numpy as np
from scipy.spatial.distance import pdist,squareform
from sklearn.cluster import AgglomerativeClustering

version='stilus-pilot-1.0'
wordre=re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*",re.UNICODE)
LAT={'a':'а','b':'б','c':'ц','č':'ч','ć':'ћ','d':'д','đ':'ђ','e':'е','f':'ф','g':'г','h':'х','i':'и','j':'ј','k':'к','l':'л','m':'м','n':'н','o':'о','p':'п','r':'р','s':'с','š':'ш','t':'т','u':'у','v':'в','z':'з','ž':'ж','dž':'џ','lj':'љ','nj':'њ'}
latre=re.compile(r'dž|lj|nj|[abcčćdđe fghijklmnoprsštuvzž]'.replace(' ',''),re.I)
def cyr(s):
 def replace(m):
  a=m.group();b=LAT.get(a.lower(),a)
  return b.upper() if a[0].isupper() else b
 return latre.sub(replace,U.normalize('NFC',s))
def tokens(s):return [m.group().casefold() for m in wordre.finditer(s)]
def clean_text(r):
 s=r.get('text')
 if not s and r.get('text_path'):s=Path(r['text_path']).read_text(encoding='utf-8')
 if not isinstance(s,str) or not s.strip():raise ValueError('empty text '+str(r.get('id')))
 s=U.normalize('NFC',s.replace('\r\n','\n').replace('\r','\n')).strip()
 # Original script is preserved in source text; convert Serbian Latin only for analytical comparison.
 if str(r.get('script','')).lower() in ('latin','latn','latinica','latin script','латиница','sr-latn','sr-lat') or 'latn' in str(r.get('script','')).lower() or (not re.search('[А-Яа-яЋћЂђЉљЊњЈјЏџ]',s) and re.search('[A-Za-z]',s)):
  return s,cyr(s)
 return s,s
def ngrams(w,n):
 return zip(*(w[i:] for i in range(n)))
BINS=np.array([0,5,10,15,20,30,40,60,100,np.inf])
LABELS=['1–4','5–9','10–14','15–19','20–29','30–39','40–59','60–99','100+']
# sentence endings approximate; historical editor segmentation not a ground truth.
ABBR=re.compile(r'\b(?:др|г|гђа|гдин|госп|проф|стр|бр|нпр|тј|итд|сл|Mr|Dr)\.(?=\s|$)',re.I)
def sentence_lengths(s):
 s=ABBR.sub(lambda m:m.group()[:-1]+'∯',s)
 s=re.sub(r'(?<=\d)\.(?=\d)','∯',s)
 return [n for x in re.split(r'[.!?…]+(?:[»«„“”\'’"]*)',s) if (n:=len(tokens(x)))>0]
PKEY=['comma','period','question','exclamation','semicolon','colon','dash','ellipsis']
def punc(s):
 ell=len(re.findall(r'…|\.{3,}',s)); q=re.sub(r'…|\.{3,}','',s)
 return np.array([s.count(','),q.count('.'),s.count('?'),s.count('!'),s.count(';'),s.count(':'),len(re.findall('[—–]',s)),ell],dtype=float)
# direct speech estimate using paired quotation marks and leading dialogue dashes;
# avoids double-counting a quoted segment in a dialogue paragraph.
Q=re.compile(r'„[^“”\n]*[“”]|»[^«\n]*«|«[^»\n]*»|"[^"\n]*"',re.S)
def dialogue_words(s):
 n=0
 for p in s.splitlines():
  if re.match(r'^\s*[—–-]\s+',p):n+=len(tokens(p))
  else:n+=sum(len(tokens(m.group())) for m in Q.finditer(p))
 return n
def doc_stats(s,ws):
 sl=sentence_lengths(s)
 hist=np.histogram(sl,bins=BINS)[0]
 chars=len(s)
 return dict(sentences=len(sl),mean_sentence=float(np.mean(sl)) if sl else None,median_sentence=float(np.median(sl)) if sl else None,sd_sentence=float(np.std(sl)) if sl else None,sentence_hist={'labels':LABELS,'counts':hist.tolist()},dialogue_ratio=min(1.0,dialogue_words(s)/max(1,len(ws))),punctuation=dict(zip(PKEY,(punc(s)*1000/max(1,chars)).round(4).tolist())),characters=chars,
    vocabulary_per_1000=round(float(np.mean([len(set(ws[i:i+1000])) for i in range(0,len(ws)-999,1000)])),3) if len(ws)>=1000 else None,
    rare_words=sum(v==1 for v in C.Counter(ws).values()))
def norm_vectors(X):
 return X/np.maximum(np.linalg.norm(X,axis=1,keepdims=True),1e-12)
def cos01(X):
 Z=norm_vectors(X)
 return np.clip((Z@Z.T+1)/2,0,1)
def plaincos(X):
 Z=norm_vectors(X)
 return np.clip(Z@Z.T,0,1)
def standard(X,center,scale):
 return (X-center)/np.maximum(scale,1e-9)
def pos_lex(path,vocabulary):
 if not path:return {}
 import gzip
 # dictionary source srLex CC BY-SA 4.0; ambiguous surface forms stay unknown.
 # No context-sensitive POS interpretation or guessing.
 known={};amb=set();vocab=set(vocabulary)
 with gzip.open(path,'rt',encoding='utf-8') as f:
  for line in f:
   a=line.rstrip('\n').split('\t')
   if len(a)!=8:continue
   k=cyr(a[0].casefold())
   if k not in vocab or k in amb:continue
   v=(a[4],cyr(a[1].casefold()))
   if k in known and known[k]!=v:amb.add(k);known.pop(k,None)
   else:known[k]=v
 return known
def count_vec(counter,features):
 return np.array([counter.get(x,0) for x in features],dtype=np.float32)
def rate(vec):
 return vec/np.maximum(vec.sum(axis=1,keepdims=True),1e-12)
def normrows(X):
 return np.sqrt(rate(X))
def upper(M,dec=5,mask=None):
 N=len(M);out=[]
 for i in range(N):
  row=[]
  for j in range(i+1,N):
   v=M[i,j]
   row.append(round(float(v),dec) if np.isfinite(v) and (mask is None or mask[i,j]) else None)
  out.append(row)
 return out
def writejson(path,obj):
 path.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False),encoding='utf-8')
def make_window_features(s,match,features):
 # Non-overlapping ~1000-word blocks; last block retained if >=500, else joined.
 n=len(match); starts=list(range(0,n,1000))
 if len(starts)>1 and n-starts[-1]<500:starts.pop()
 rows=[]
 for i,start in enumerate(starts):
  end=starts[i+1] if i+1<len(starts) else n
  segment=s[match[start].start():(match[end].start() if end<n else len(s))]
  ws=[m.group().casefold() for m in match[start:end]]
  word=C.Counter(ws); phrase=C.Counter('|'.join(g) for k in (2,3,4) for g in ngrams(ws,k))
  chars=' '.join(ws); gram=C.Counter(chars[i:i+3] for i in range(max(0,len(chars)-2)))
  hist=np.histogram(sentence_lengths(segment),bins=BINS)[0]
  row=np.concatenate([count_vec(word,features['vocab']),count_vec(phrase,features['phrase']),hist.astype(np.float32),[dialogue_words(segment),len(ws)],punc(segment),[len(segment)],count_vec(gram,features['char'])])
  rows.append(row)
 return np.array(rows,dtype=np.float32)
def main():
 a=argparse.ArgumentParser();a.add_argument('input');a.add_argument('--out',default='output');a.add_argument('--bootstrap',type=int,default=24);a.add_argument('--lexicon',default=None);a.add_argument('--annotations',default=None);a.add_argument('--min-words',type=int,default=1000);a.add_argument('--limit',type=int,default=200);args=a.parse_args()
 src=json.loads(Path(args.input).read_text());src=src.get('works',[]) if isinstance(src,dict) else src
 out=Path(args.out);out.mkdir(parents=True,exist_ok=True);(out/'texts').mkdir(exist_ok=True)
 accepted=[];rejected=[];seen=set();seen_title=set();all_counts=C.Counter();phrase_candidates=C.Counter();char_candidates=C.Counter()
 for r in src:
  try:
   id=r['id'];title=r['title'];author=r['author']
   death=r.get('author_death')
   if death is None or not isinstance(death,(int,float)) or death>=1956:raise ValueError('author death date not cleared as of 2026-12-25')
   if not r.get('source_url') or not r.get('license'):raise ValueError('source/license absent')
   original,s=clean_text(r);ws=tokens(s);n=len(ws)
   if n<args.min_words:raise ValueError('fewer than minimum words')
   digest=hashlib.sha256(' '.join(ws).encode()).hexdigest()
   key=(cyr(author).casefold().strip(),cyr(title).casefold().strip())
   if id in seen or digest in seen or key in seen_title:raise ValueError('duplicate work or text')
   seen.update((id,digest));seen_title.add(key)
   wc=C.Counter(ws);all_counts.update(wc)
   # Global phrase shortlist from frequent phrases per work. No corpus-sized unique ngram dictionary.
   ph=C.Counter(' '.join(g) for k in (2,3,4) for g in ngrams(ws,k))
   for k,v in ph.most_common(4000):
    if v>=2:phrase_candidates[k.replace(' ','|')]+=v
   c=' '.join(ws);cc=C.Counter(c[i:i+3] for i in range(max(0,len(c)-2)))
   char_candidates.update(dict(cc.most_common(2000)))
   accepted.append((r,original,s,ws,wc,C.Counter(dict(ph.most_common(100))),digest))
   if len(accepted)>=args.limit:break
  except Exception as e:rejected.append({'id':r.get('id'),'title':r.get('title'),'reason':str(e)})
 print('Accepted',len(accepted),'rejected',len(rejected),'tokens',sum(len(x[3]) for x in accepted),flush=True)
 if len(accepted)<2:raise RuntimeError('not enough eligible actual works')
 N=len(accepted)
 fs={'vocab':[x for x,n in all_counts.most_common(200)],'phrase':[x for x,n in phrase_candidates.most_common(1000)],'char':[x for x,n in char_candidates.most_common(400)]}
 lex=pos_lex(args.lexicon,all_counts) if args.lexicon else {}
 v,p,h,d,pu,ch=len(fs['vocab']),len(fs['phrase']),len(LABELS),2,len(PKEY)+1,len(fs['char'])
 widths=[v,p,h,d,pu,ch];slices=np.cumsum([0]+widths);windows=[];works=[];medieval=[]
 for idx,(r,orig,s,ws,wc,ph,sha) in enumerate(accepted):
  stats=doc_stats(s,ws)
  w=make_window_features(s,list(wordre.finditer(s)),fs)
  windows.append(w)
  # source text downloadable in original script; normalized analysis stored internally for reproducibility.
  (out/'texts'/f'{r["id"]}.txt').write_text(orig+'\n',encoding='utf-8')
  exactpos=r.get('pos_tokens');pos_source='none';mp={};pc=C.Counter();pos_ph=C.Counter();groups={};source_annotation=None
  if args.annotations and (Path(args.annotations)/(r['id']+'.json')).exists():source_annotation=json.loads((Path(args.annotations)/(r['id']+'.json')).read_text())
  if source_annotation:
   pc=C.Counter({(t,p):n for t,p,n in source_annotation['word_pos_counts']});pos_ph=C.Counter(dict(source_annotation['pos_phrase_counts']));groups=source_annotation['words_by_pos'];pos_source='source-eltec-level2';coverage=min(1,source_annotation['total_annotated']/len(ws));
   for (term,tag),n in pc.most_common():
    if term not in mp:mp[term]=tag
  elif isinstance(exactpos,list) and exactpos:
   # Real published TEI annotation from source, not a claim of independent manual annotation.
   seq=[]
   for z in exactpos:
    if not isinstance(z,(list,tuple)) or len(z)<2:continue
    term=cyr(str(z[0]).casefold());tag=str(z[1]);lemma=cyr(str(z[2]).casefold()) if len(z)>2 else term
    if term and tag not in ['PUNCT','SYM','X','_']:
     pc[(term,tag)]+=1;seq.append(tag)
   for (term,tag),n in pc.most_common():
    if term not in mp:mp[term]=tag
   for k in (2,3,4):pos_ph.update(' '.join(g) for g in ngrams(seq,k))
   pos_source='source-eltec-level2';coverage=min(1,sum(pc.values())/len(ws))
  elif lex:
   seq=[]
   for w0 in ws:
    z=lex.get(w0)
    seq.append(z[0] if z else '?')
    if z:pc[(w0,z[0])]+=1
   for (term,tag),n in pc.most_common():
    if term not in mp:mp[term]=tag
   for k in (2,3,4):pos_ph.update(' '.join(g) for g in ngrams(seq,k) if '?' not in g)
   pos_source='srLex-unambiguous-only';coverage=sum(pc.values())/len(ws)
  else:coverage=0.0
  if not groups and pc:
   for (term,tag),n in pc.most_common():
    group=groups.setdefault(tag,[])
    if len(group)<100:group.append([term,n])
  # preserve original source metadata (not raw text/long annotation arrays)
  z={k:q for k,q in r.items() if k not in ('text','pos_tokens','raw_text','text_path','analysis_text')}
  z.update(id=r['id'],title=r['title'],author=r['author'],words=len(ws),word_count=len(ws),metrics=stats,top_words=[[t,c,mp.get(t)] for t,c in wc.most_common(100)],top_phrases=[[t,c] for t,c in ph.most_common(45) if c>=2],top_pos_phrases=[[t,c] for t,c in pos_ph.most_common(30)],pos_coverage=round(coverage,4),pos_source=pos_source,words_by_pos=groups,annotation_source_url=(source_annotation or {}).get('source_url'),excerpt=orig[:1000].rsplit(' ',1)[0],text_path=f'texts/{r["id"]}.txt',source_sha256=hashlib.sha256(orig.encode()).hexdigest(),analysis_sha256=hashlib.sha256(s.encode()).hexdigest(),low_confidence=len(ws)<5000)
  ismed=(r.get('year') is not None and isinstance(r.get('year'),(int,float)) and r['year']<1700) or 'medieval' in str(r.get('period','')).casefold() or 'средњовек' in str(r.get('period','')).casefold()
  z['medieval']=ismed;medieval.append(ismed)
  works.append(z)
  if (idx+1)%20==0:print('Windows processed',idx+1,'of',N,flush=True)
 del accepted
 D=np.stack([x.sum(axis=0) for x in windows])
 def parts(A):
  return [A[:,slices[i]:slices[i+1]].astype(float) for i in range(6)]
 vv,pp,hh,dd,qq,cc=parts(D)
 vf=vv/np.maximum(dd[:,1:2],1);vc=vf.mean(axis=0);vs=vf.std(axis=0)
 pf=pp/np.maximum(dd[:,1:2],1);idf=np.log((1+N)/(1+(pp>0).sum(axis=0)))+1
 qf=qq[:,:-1]*1000/np.maximum(qq[:,-1:],1);qc=qf.mean(axis=0);qs=qf.std(axis=0)
 weights={'vocabulary':.35,'phrases':.25,'sentences':.15,'dialogue':.10,'punctuation':.15}
 med=np.array(medieval,dtype=bool);medpairs=med[:,None]|med[None,:]
 def similarities(A):
  w,p,h,d,q,c=parts(A)
  w=w/np.maximum(d[:,1:2],1);p=p/np.maximum(d[:,1:2],1);q=q[:,:-1]*1000/np.maximum(q[:,-1:],1)
  sent=normrows(h);dialog=np.clip(d[:,0]/np.maximum(d[:,1],1),0,1)
  sims={'vocabulary':cos01(standard(w,vc,vs)),'phrases':plaincos(p*idf),'sentences':np.clip(sent@sent.T,0,1),'dialogue':1-np.abs(dialog[:,None]-dialog[None,:]),'punctuation':cos01(standard(q,qc,qs)),'characters':plaincos(rate(c))}
  num=np.zeros((N,N));den=np.zeros((N,N))
  for k,wgt in weights.items():
   mask=~medpairs if k in ('sentences','punctuation') else np.ones((N,N),dtype=bool)
   num+=sims[k]*wgt*mask;den+=wgt*mask
  sims['combined']=num/np.maximum(den,1e-9)
  for m in sims.values():np.fill_diagonal(m,1)
  return sims
 sims=similarities(D)
 rng=np.random.default_rng(20261225);counts={k:np.zeros((N,N),dtype=np.int32) for k in sims};K=min(8,N-1)
 for iteration in range(args.bootstrap):
  A=np.stack([w[rng.integers(0,len(w),len(w))].sum(axis=0) for w in windows])
  draw=similarities(A)
  for k,m in draw.items():
   x=m.copy();np.fill_diagonal(x,-1)
   neighbors=np.argpartition(x,-K,axis=1)[:,-K:]
   hit=np.zeros((N,N),dtype=bool);hit[np.arange(N)[:,None],neighbors]=True
   counts[k]+=hit|hit.T
  if (iteration+1)%8==0:print('Bootstrap',iteration+1,flush=True)
 stability={k:counts[k]/max(1,args.bootstrap) for k in sims}
 # fixed exploratory cluster cut, not claimed validated taxonomy.
 distance=np.clip(1-sims['combined'],0,1);np.fill_diagonal(distance,0)
 nclusters=max(2,min(12,round(math.sqrt(N/2))))
 if N>2:clusters=AgglomerativeClustering(n_clusters=nclusters,metric='precomputed',linkage='average').fit_predict(distance)
 else:clusters=np.arange(N)
 for i,w in enumerate(works):w['cluster']=int(clusters[i])
 authors=[w['author'] for w in works];counts_a=C.Counter(authors)
 multi=[i for i,a in enumerate(authors) if counts_a[a]>1]
 def author_check(M):
  x=M.copy();np.fill_diagonal(x,-1);nearest=x.argmax(axis=1)
  return {'eligible_works':len(multi),'same_author_nearest':sum(authors[i]==authors[nearest[i]] for i in multi),'rate':round(sum(authors[i]==authors[nearest[i]] for i in multi)/len(multi),4) if multi else None,'chance_mean':round(float(np.mean([(counts_a[authors[i]]-1)/(N-1) for i in multi])),4) if multi else None}
 views={k:{'similarity':upper(m),'stability':upper(stability[k]) if args.bootstrap else None} for k,m in sims.items()}
 meta={'version':version,'language':'sr','date':'2026-12-25','methodology':{'sr':'Računarska pilot-analiza; rezultati nisu dokazi autorstva. Tekstovi su u izvornom pravopisu, srpska latinica preslovljena u ćirilicu samo za računanje.','en':'Computational pilot, not proof of authorship. Serbian Latin transliterated to Cyrillic for analysis; original spelling retained.'},'weights':weights,'vocabulary_mfw':fs['vocab'],'vocabulary_method':'Cosine Burrows Delta: document frequencies per token, z-scores over works, similarity (cos+1)/2. 200 most frequent observed surface forms; not lemmatised for main score.','phrase_method':'TF-IDF cosine on shortlist of most frequent 2–4 word sequences observed in per-work top 4000 repeated phrases.','sentence_method':'Approximate punctuation-based sentence segmentation, common abbreviations excluded; histogram Bhattacharyya coefficient.','dialogue_method':'Quotation or paragraph-leading dash words / all letter tokens; approximation. Pair score 1−absolute difference.','punctuation_method':'Rates per 1000 chars; z-standardised cosine. Ellipses counted separately; dashes exclude hyphen.','character_method':'Cosine on 400 most frequent character trigrams as alternative test; not in combined.','pos_method':'ELTeC level2 tags where supplied; otherwise srLex unambiguous token-only lookup when available, unknown left unknown. No contextual tagging or hand-corrected error rate claimed.','bootstrap_method':f'{args.bootstrap} deterministic block-bootstrap iterations; 1000-token nonoverlapping blocks, short last block joined. Stability = fraction of draws in which either work is among the other’s {K} nearest neighbors. Default consensus recommendation >=0.5; <5000 words low confidence.','medieval_caveat':'Sentence and punctuation figures are editorially sensitive; excluded from combined pair score whenever a medieval text is involved.','sentence_hist_labels':LABELS,'min_words':args.min_words,'recommended_stability':0.5,'recommended_top_k':K,'limitations':'No same-author causal inference; topic, genre, chronology, source edition and spelling may dominate. No human accuracy audit performed. POS results are mixed methods and noncomparably annotated. Source-based text selections not exhaustive. Thresholds exploratory.'}
 validation={k:author_check(m) for k,m in sims.items()}
 # Compare ranking agreement of vocab and chargrams (Spearman over upper-triangle via scipy).
 from scipy.stats import spearmanr
 idx=np.triu_indices(N,1)
 validation['vocab_char_spearman']=round(float(spearmanr(sims['vocabulary'][idx],sims['characters'][idx]).statistic),4)
 summary={'works':N,'authors':len(counts_a),'words':sum(w['word_count'] for w in works),'low_confidence':sum(w['low_confidence'] for w in works),'medieval':sum(w['medieval'] for w in works),'pos_source_counts':dict(C.Counter(w['pos_source'] for w in works)),'excluded':len(rejected),'bootstrap':args.bootstrap}
 writejson(out/'works.json',works);writejson(out/'similarity.json',{'ids':[w['id'] for w in works],'views':views,'method':meta,'validation':validation,'corpus_summary':summary});writejson(out/'rejected.json',rejected)
 with (out/'metrics.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['id','author','title','year','period','genre','variety','words','mean_sentence','median_sentence','sd_sentence','dialogue_ratio','vocabulary_per_1000','rare_words',*PKEY,'pos_coverage','pos_source','source_url','edition','license','low_confidence','cluster'])
  for x in works:
   m=x['metrics'];w.writerow([x['id'],x['author'],x['title'],x.get('year'),x.get('period'),x.get('genre'),x.get('variety'),x['words'],m['mean_sentence'],m['median_sentence'],m['sd_sentence'],m['dialogue_ratio'],m['vocabulary_per_1000'],m['rare_words'],*(m['punctuation'][k] for k in PKEY),x['pos_coverage'],x['pos_source'],x.get('source_url'),x.get('edition'),x.get('license'),x['low_confidence'],x['cluster']])
 print(json.dumps(summary,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
