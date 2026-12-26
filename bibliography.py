"""Read author-linked DBLP records through the public graph during XML outages."""
from collections import defaultdict
import http.client,json,re,urllib.parse
from xml.etree import ElementTree as ET
import records

LIMIT=12000
def query(body):
    url="https://sparql.dblp.org/sparql?"+urllib.parse.urlencode(
        {"format":"json","query":"PREFIX d: <https://dblp.org/rdf/schema#>\n"+body})
    rows=json.loads(records._read(url,12<<20))["results"]["bindings"]
    return [{k:v["value"] for k,v in row.items()} for row in rows]

def entity_id(pid):
    author='<https://dblp.org/pid/'+records._pid(pid)+'>'
    rows=query('SELECT ?id WHERE { '+author+' <http://www.w3.org/2002/07/owl#sameAs> ?id }')
    qids={m[1] for row in rows if (m:=re.fullmatch(r'https?://www.wikidata.org/entity/(Q[1-9]\d*)',row['id']))}
    return qids.pop() if len(qids)==1 else ''

def from_graph(pid):
    pid=records._pid(pid)
    author='<https://dblp.org/pid/'+pid+'>'
    info=query('SELECT ?name ?alias ?aff WHERE { '+author+' d:primaryCreatorName ?name . '
               'OPTIONAL { '+author+' d:creatorName ?alias } OPTIONAL { '+author+' d:affiliation ?aff } } LIMIT 250')
    names={x['name'] for x in info if x.get('name')}
    if len(names)!=1:raise ValueError('ambiguous identifier')
    rows=query('SELECT ?pub ?title ?year ?venue ?doi ?link ?kind WHERE { ?pub d:authoredBy '+author+
               ' ; d:title ?title . OPTIONAL { ?pub d:yearOfPublication ?year } '
               'OPTIONAL { ?pub d:publishedIn ?venue } OPTIONAL { ?pub d:doi ?doi } '
               'OPTIONAL { ?pub d:documentPage ?link } OPTIONAL { ?pub d:bibtexType ?kind } '
               '} ORDER BY DESC(?year) ?pub LIMIT '+str(LIMIT+1))
    if not rows:raise ValueError('no verified publications')
    root=ET.Element('dblpperson',pid=pid,name=names.pop())
    person=ET.SubElement(root,'person')
    for row in info:
        if row.get('alias'):ET.SubElement(person,'author',pid=pid).text=row['alias']
        if row.get('aff'):ET.SubElement(person,'note',type='affiliation').text=row['aff']
    works=defaultdict(list)
    for row in rows[:LIMIT]:
        if not row['pub'].startswith('https://dblp.org/rec/'):raise ValueError('unexpected record')
        works[row['pub'].removeprefix('https://dblp.org/rec/')].append(row)
    for key,group in works.items():
        first=group[0]
        kind=first.get('kind','').split('#')[-1].lower()
        if kind not in ('article','proceedings','inproceedings','book','incollection','phdthesis'):kind='misc'
        w=ET.SubElement(ET.SubElement(root,'r'),kind,key=key)
        ET.SubElement(w,'author',pid=pid).text=root.get('name')
        for tag in ['title','year','venue']:
            ET.SubElement(w,'booktitle' if tag=='venue' else tag).text=first.get(tag,'')
        for k in ('doi','link'):
            for value in records._unique(r.get(k) for r in group):
                ET.SubElement(w,'ee').text=value
    result=records._parse_profile(ET.tostring(root,encoding='utf-8'),pid)
    result.update(source='DBLP SPARQL',partial=len(rows)>LIMIT)
    return result

def profile(pid):
    try:
        return records.profile(pid)
    except RuntimeError as e:
        if not isinstance(e.__cause__,(OSError,http.client.HTTPException)):raise
    try:
        return from_graph(pid)
    except (KeyError,TypeError,ValueError,OSError,http.client.HTTPException) as e:
        raise RuntimeError('DBLP graph unavailable') from e
