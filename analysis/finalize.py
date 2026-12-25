import json,csv,hashlib,pathlib,collections,math
p=pathlib.Path('output')
w=json.loads((p/'works.json').read_text());s=json.loads((p/'similarity.json').read_text())
ids=[r['id'] for r in w]
assert len(w)==len(set(ids))==200 and ids==s['ids']
assert all(r['word_count']>=1000 and r['source_url'] and r.get('license') and r['author_death']<=1955 for r in w)
assert set(s['views'])=={'combined','vocabulary','phrases','sentences','dialogue','punctuation','characters'}
for k,view in s['views'].items():
 for field in ['similarity','stability']:
  a=view[field]
  assert len(a)==200
  assert all(len(x)==199-i for i,x in enumerate(a))
  assert all(v is None or (math.isfinite(v) and 0<=v<=1) for row in a for v in row)
for r in w:
 path=p/r['text_path']; b=path.read_bytes()
 assert hashlib.sha256(b.rstrip(b'\n')).hexdigest()==r['source_sha256'],r['id']
 r['text_content_sha256']=hashlib.sha256(b).hexdigest()
summary=s['corpus_summary'];assert summary['words']==sum(r['word_count'] for r in w)
assert summary['authors']==len(set(r['author'] for r in w))
summary.update(genre_counts=dict(collections.Counter(r['genre'] for r in w)),period_counts=dict(collections.Counter(r.get('period','') for r in w)),unknown_year=sum(r.get('year') is None for r in w),source_counts=dict(collections.Counter(r.get('source_repo','') for r in w)),min_words=min(r['word_count'] for r in w),max_words=max(r['word_count'] for r in w),median_words=sorted(r['word_count'] for r in w)[len(w)//2])
s['method']['sources']=[
 {'name':'SrpELTeC (COST-ELTeC / JeRTeH)', 'url':'https://jerteh.github.io/srpELTeC/','license':'CC BY 4.0','citation':'Trtovac, Milnović & Krstev (2021), The Serbian Part of the ELTeC, Infotheca 21(2), 7–25; DOI 10.18485/infotheca.2021.21.2.1'},
 {'name':'SrpELTeC Level 2','url':'https://github.com/COST-ELTeC/ELTeC-srp/tree/master/level2','license':'CC BY 4.0','citation':'Stanković et al. (2020), Machine Learning and Deep Neural Network-Based Lemmatization and Morphosyntactic Tagging for Serbian, LREC, pp. 3947–3955'},
 {'name':'SrpELTeC Ijekavian','url':'https://github.com/jerteh/srpELTeC-ijk','license':'Historical underlying prose public domain; encoding license not specified'},
 {'name':'srLex 1.3 (Nikola Ljubešić, Jožef Stefan Institute, 2019)','url':'https://www.clarin.si/repository/xmlui/handle/11356/1233','license':'CC BY-SA 4.0; source-derived lexical POS aggregate separately attributed'},
 {'name':'Project Rastko','url':'https://www.rastko.rs/knjizevnost/umetnicka/proza/smatavulj-pripovetke/index_c.html','license':'Historical underlying authored prose; editorial apparatus excluded'},
 {'name':'Serbian Wikisource','url':'https://sr.wikisource.org/','license':'Underlying historical texts PD; transcription CC BY-SA 4.0, individual pinned sources'}]
s['method']['corpus_scope_sr']='Pilot od 200 celovitih proznih dela 59 autora; većinom 19. i početak 20. veka. Srednjovekovni izvornojezički tekstovi nisu uključeni bez pouzdanih celovitih prepisa. Ne podrazumeva reprezentativnost cele srpske književnosti. Poređenje leksičkog pravopisa, teme, žanra i izdanja zahteva dalju proveru.'
s['method']['corpus_scope_en']='Exploratory 200-work, 59-author historical narrative-prose pilot, mainly nineteenth and early twentieth centuries. Medieval original-language texts are not included without reliable complete transcriptions. Not representative of all Serbian literature.'
s['method']['source_hash_note']='source_sha256 hashes the cleaned source text without its final newline; text_content_sha256 hashes the saved UTF-8 file. Analysis hash is the exact script-converted analytical input before tokenisation.'
s['method']['source_annotations_note']='Existing ELTeC Level 2 source tags were extracted from body paragraphs, excluding note/verse/head apparatus; unambiguous srLex fallback for other sources. No claim of contextual annotation or manual error rates for the fallback.'
s['method']['dedup_note']='Selection excluded three potentially incomplete separate volume entries and canonical same-author title/normalized-text duplicates. Exact author/title and shared Wikisource source identity checked against Theoria catalogue. Corpus restricted to original authored narrative prose, not oral poetry or theory.'
combined=s['views']['combined'];edges=sum(v is not None and v>=.5 for row in combined['stability'] for v in row)
summary['stable_combined_pairs']=edges;summary['total_pairs']=19900
(p/'works.json').write_text(json.dumps(w,ensure_ascii=False,separators=(',',':'),allow_nan=False))
(p/'similarity.json').write_text(json.dumps(s,ensure_ascii=False,separators=(',',':'),allow_nan=False))
manifest=[{k:r.get(k) for k in ['id','author','author_death','title','year','period','genre','variety','script','word_count','source_url','source_page_url','edition','license','rights','quality','source_sha256','analysis_sha256','text_content_sha256','pos_source','pos_coverage']} for r in w]
(p/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,separators=(',',':'),allow_nan=False))
print('VALIDATED',json.dumps(summary,ensure_ascii=False));print('validation',json.dumps(s['validation'],ensure_ascii=False))
