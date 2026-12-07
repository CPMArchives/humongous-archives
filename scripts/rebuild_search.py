#!/usr/bin/env python3
"""Rebuild the self-contained global search index from the site's HTML pages."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin,quote
import re,json,collections,hashlib
ROOT=Path(__file__).resolve().parents[1]
class Node:
 def __init__(self,tag='',attrs=(),parent=None):self.tag=tag;self.attrs=dict(attrs);self.parent=parent;self.children=[]
 def text(self):return ''.join(c if isinstance(c,str) else c.text() for c in self.children)
 def find(self,tag):return [n for n in self.walk() if n.tag==tag]
 def walk(self):
  for c in self.children:
   if isinstance(c,Node):yield c;yield from c.walk()
 def has_parent(self,tags):
  p=self.parent
  while p:
   if p.tag in tags:return True
   p=p.parent
  return False
class Parser(HTMLParser):
 def __init__(self,s):super().__init__(convert_charrefs=True);self.root=Node();self.current=self.root;self.feed(s)
 def handle_starttag(self,tag,attrs):
  n=Node(tag,attrs,self.current);self.current.children.append(n)
  if tag not in {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}:self.current=n
 def handle_endtag(self,tag):
  n=self.current
  while n.parent:
   if n.tag==tag:self.current=n.parent;return
   n=n.parent
 def handle_data(self,data):self.current.children.append(data)
def clean(s):return re.sub(r'\s+',' ',s).strip()
def links(n):return [[clean(a.text()),a.attrs['href']] for a in n.find('a') if a.attrs.get('href') and clean(a.text())]
def build():
 search=ROOT/'search.html';old=search.read_text();pattern=r'(<script\b[^>]*id="site-search-data"[^>]*>)(.*?)(</script>)';assert re.search(pattern,old,re.S)
 previous=json.loads(re.search(pattern,old,re.S)[2])
 records=[];seen=set();counts={}
 def add(title,context,desc,page,ll=()):
  r=[clean(title),clean(context),clean(desc),page,list(ll)]
  key=tuple(r[:4])
  if r[0] and key not in seen:records.append(r);seen.add(key)
 for path in sorted(ROOT.glob('*.html')):
  if path.name=='search.html':continue
  before=len(records);s=path.read_text();doc=Parser(s).root;h=doc.find('h1');title=clean(h[0].text()) if h else path.stem
  main=(doc.find('main') or [doc])[0];paras=main.find('p');intro=next((clean(n.text()) for n in paras if 'lede' in n.attrs.get('class','').split() or 'intro' in n.attrs.get('class','').split()),'')
  add(title,title,intro,path.name)
  if path.name=='mit-mc.html':
   tape='';archive='';archive_url='';summary=''
   for n in main.children:
    if not isinstance(n,Node):continue
    if n.tag=='h2' and n.attrs.get('id','').startswith('tape-'):tape=clean(n.text())
    elif n.tag=='h3':
     ll=links(n);archive=ll[0][0];archive_url=ll[0][1];summary=clean(n.text())
    elif n.tag=='p' and 'archive-description' in n.attrs.get('class','').split():
     summary+=' · '+clean(n.text());add(archive,title+' · Tape '+tape,summary,path.name+'#tape-'+tape,[[archive,archive_url]])
    elif n.tag=='pre':
     anchors=n.find('a');lines=n.text().splitlines();assert len(anchors)==len(lines),(tape,archive)
     for a,line in zip(anchors,lines):
      add(a.text(),title+' · Tape '+tape+' · '+archive,line,path.name+'#tape-'+tape,[[clean(a.text()),a.attrs['href']]])
   for n in main.find('section'):
    if 'archive-about' in n.attrs.get('class','').split():
     for p in n.find('p'):add('About the MIT-MC archives',title,p.text(),path.name,links(p))
  else:
   main=doc
   data=next((n for n in doc.find('script') if n.attrs.get('id')=='catalog-data'),None)
   if data:
    payload=json.loads(data.text())
    for directory,info in payload['dirs'].items():
     for entry in info['entries']:
      name,href,desc,size,isdir,target=entry
      loc=path.name+('#'+quote(target,safe='/') if isdir and target else '#'+quote(directory,safe='/') if directory else '')
      dest=path.name+'#'+quote(target,safe='/') if isdir else urljoin(payload['base'],href)
      add(name,title,desc,loc,[[('Files' if isdir else 'Open / download'),dest]])
   fog=next((n for n in doc.find('script') if n.attrs.get('id') in {'fog-volume-data','boskug-volume-data','cpmug-volume-data','ebmmug-volume-data','mbug-volume-data','pascalzug-volume-data','sbkug-volume-data','sigm-volume-data','zsus-volume-data','oak-directory-data'}),None)
   fog_volumes=json.loads(fog.text()) if fog else []
   fog_names={v['name'] for v in fog_volumes}
   if fog:
    for volume in fog_volumes:
     loc=path.name+'#'+quote(volume['id'],safe='-')
     add(volume['name'],title,volume['description'],loc,[["View volume",loc]])
     for entry in volume['files']:
      ll=[["Open / download",entry['href']]] if entry['href'] else [["View archive contents",loc]]
      add(entry['name'],title+' · '+volume['name'],entry['description'],loc,ll)
   magazines=next((n for n in doc.find('script') if n.attrs.get('id')=='magazine-data'),None)
   if magazines:
    for key,series in json.loads(magazines.text()).items():
     for entry in series['entries']:
      label,date,fmt,url,filename,kind=entry
      add(label,series['name'],date+' · '+filename,path.name+'#'+key,[[kind,url]])
   for n in main.find('tr'):
    cells=[c for c in n.children if isinstance(c,Node) and c.tag in ('td','th')]
    if not cells or not any(c.tag=='td' for c in cells):continue
    label=clean(cells[0].text());desc=' · '.join(clean(c.text()) for c in cells[1:]);ll=links(n)
    if label in fog_names:continue
    add(label,title,desc,path.name+('#'+n.attrs['id'] if n.attrs.get('id') else ''),ll)
   for n in main.find('article'):
    hs=n.find('h3') or n.find('h2');label=hs[0].text() if hs else n.text()[:100]
    add(label,title,n.text(),path.name+('#'+n.attrs['id'] if n.attrs.get('id') else ''),links(n))
   for n in main.find('p'):
    if n.has_parent({'article','tr','header','footer','nav'}):continue
    text=clean(n.text())
    if len(text)>35:add(title,title,text,path.name,links(n))
   for pre in main.find('pre'):
    # Preserve direct file links in line-oriented archival catalogues.
    for a in pre.find('a'):add(a.text(),title,'',path.name,[[clean(a.text()),a.attrs['href']]])
    for line in pre.text().splitlines():
     text=clean(line)
     if len(text)>12 and re.search(r'[A-Za-z]',text):add(text[:110],title,text,path.name+('#'+pre.attrs['id'] if pre.attrs.get('id') else ''))
  counts[path.name]=len(records)-before
 # Keep existing non-MIT catalogue records, including nested catalogue context
 # and links that the original hand-built index supplied. Replace all MIT
 # records so obsolete member anchors cannot survive a page replacement.
 from urllib.parse import unquote
 def identity(r):return (r[3].split('#')[0],r[0],tuple(sorted(unquote(u) for _,u in r[4])),r[2] if not r[4] else '')
 # Drop stale records for removed home-page collection cards.
 home_ids=set(re.findall(r'id="([^"]+)"',(ROOT/'index.html').read_text()))
 def removed_home_card(r):
  page,_,anchor=r[3].partition('#')
  return page=='index.html' and anchor.startswith('cpm--collection-') and anchor not in home_ids
 # Pages with embedded volume data supply authoritative records. Drop the
 # legacy records whose Files actions sent readers to the old directory site.
 merged={identity(r):r for r in previous if not removed_home_card(r) and r[3].split('#')[0] not in {'mit-mc.html','fog.html','boskug.html','cpmug.html','ebmmug.html','mbug.html','pascalzug.html','sbkug.html','sigm.html','zsus.html','oak.html'} and (ROOT/r[3].split('#')[0]).is_file()}
 for r in records:
  key=identity(r)
  # Current linked catalogue entries are authoritative, even when a new
  # description is shorter than the previously indexed text.
  if key not in merged or r[4] or len(r[2])>len(merged[key][2]):merged[key]=r
 records=sorted(merged.values(),key=lambda r:(r[3],r[0],r[2],json.dumps(r[4])))
 data=json.dumps(records,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
 m=re.search(pattern,old,re.S);new=old[:m.start(2)]+data+old[m.end(2):]
 # Record the exact source pages used, including edits that do not change
 # searchable text. This also makes freshness verifiable without timestamps.
 fingerprint=hashlib.sha256()
 for source in sorted(ROOT.glob('*.html')):
  if source.name!='search.html':
   fingerprint.update(source.name.encode());fingerprint.update(b'\0');fingerprint.update(source.read_bytes())
 marker='<!-- search-source-sha256: '+fingerprint.hexdigest()+' -->'
 new=re.sub(r'<!-- search-source-sha256: [0-9a-f]+ -->\s*','',new)
 new=new.replace('<script type="application/json" id="site-search-data">',marker+'<script type="application/json" id="site-search-data">',1)
 search.write_text(new)
 print(json.dumps({'pages':len(counts),'records':len(records),'per_page':counts},indent=2))
 return records
if __name__=='__main__':build()
