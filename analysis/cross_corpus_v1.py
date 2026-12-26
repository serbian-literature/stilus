import re,hashlib
from collections import Counter
LAT=dict(zip('абвгдђежзијклљмнњопрстћуфхцчџш','a b v g d đ e ž z i j k l lj m n nj o p r s t ć u f h c č dž š'.split()))
def translit(s): return ''.join(LAT.get(c,c) for c in s.casefold())
def metrics(text, language):
 words=re.findall(r'[^\W\d_]+',text); n=len(words)
 counts=Counter(translit(x) if language=='sr' else x.casefold() for x in words)
 sent=len(re.findall(r'[.!?…]+(?=\s|$)',text))
 punct=sum(text.count(c) for c in '.,!?;:—–…«»()[]„“”')
 connectors={'i','a','ali','ili','pa','te','ni','niti','nego','no','već','jer','da','ako','kad','kada','dok','pošto','čim','mada','premda','iako'}
 return [n,len(counts),sum(v==1 for v in counts.values()),round(sum(map(len,words))/n,3) if n else None,sent,round(n/sent,3) if sent else None,punct,text.count(','),text.count('.'),text.count('?'),text.count('!'),sum(counts[k] for k in connectors) if language=='sr' else None]
def row(id,title,author,lang,url,text):
 return [id,title,author,lang,url,'source-descriptive-v1',hashlib.sha256(text.encode()).hexdigest(),*metrics(text,lang)]
