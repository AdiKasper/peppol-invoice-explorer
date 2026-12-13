from pathlib import Path
from lxml import etree as E
import json,re,subprocess,collections
repo=Path('../invoice-reference').resolve()
git='https://github.com/OpenPeppol/peppol-bis-invoice-3/blob/'
commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
base='https://docs.peppol.eu/poacc/billing/3.0/'
def source(p):return git+commit+'/'+str(p.relative_to(repo))
def clean(s):return ' '.join((s or '').split())
def term_ids(refs):return list(dict.fromkeys(t for ref in refs for t in re.findall(r'\b(?:BT|BG)-\d+\b',ref)))
def loc(n):return E.QName(n).localname if isinstance(n.tag,str) else ''
def tx(n,key):return next((clean(''.join(e.itertext())) for e in n if loc(e)==key),'')
def children(n,k):return [e for e in n if loc(e)==k]
schemas={}
X='http://www.w3.org/2001/XMLSchema'
for p in Path('/tmp/peppol-ubl').glob('*/*.xsd'):
 root=E.parse(str(p)).getroot()
 schemas[root.get('targetNamespace')]=(root,p)
pre={'ubl-creditnote':'urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2','ubl':'urn:oasis:names:specification:ubl:schema:xsd:Invoice-2','cbc':'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2','cac':'urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2'}
named={}; elems={}
for ns,(root,p) in schemas.items():
 for n in root:
  if n.get('name'):
   if loc(n) in ('simpleType','complexType'):named[ns,n.get('name')]=n
   if loc(n)=='element': elems[ns,n.get('name')]=n
def q(n,s):
 if not s:return None
 k,sep,v=s.partition(':')
 return (n.nsmap.get(k),v) if sep else (n.nsmap.get(None),k)
facets={'length','minLength','maxLength','pattern','fractionDigits','totalDigits','minInclusive','maxInclusive'}
def lineage(key,seen=None):
 if not key:return [],[],[]
 seen=set() if seen is None else seen
 if key in seen:return [],[],[]
 seen.add(key); ns,name=key
 if ns==X:return ['xs:'+name],[],[]
 n=named.get(key); f=[]; a=[]; parent=None
 if n is not None:
  for x in n:
   if loc(x) in ('simpleContent','complexContent'):
    x=next(iter(x),x)
   if loc(x) in ('extension','restriction'):
    parent=q(x,x.get('base'))
    f += [(loc(y),y.get('value')) for y in x if loc(y) in facets]
    a += [y for y in x if loc(y)=='attribute']
   elif loc(x)=='attribute':a.append(x)
 rest,ff,aa=lineage(parent,seen)
 return [name]+rest,f+ff,a+aa
def xtype(term,owner=None):
 if owner:
  chain,_,attrs=xtype(owner)
  attr=next((a for a in attrs if a.get('name')==term),None)
  if attr is None:return [],[],[]
  return lineage(q(attr,attr.get('type')))
 if ':' not in term:return [],[],[]
 pr,key=term.split(':',1); el=elems.get((pre.get('ubl-creditnote' if key=='CreditNote' and pr=='ubl' else pr),key))
 return lineage(q(el,el.get('type'))) if el is not None else ([],[],[])
R={}
for layer,file in [('EN 16931','CEN-EN16931-UBL.sch'),('Peppol','PEPPOL-EN16931-UBL.sch')]:
 p=repo/'rules/sch'/file; root=E.parse(str(p))
 route='ubl-tc434' if layer=='EN 16931' else 'ubl-peppol'
 for n in root.xpath('//*[local-name()="assert" or local-name()="report"]'):
  rid=n.get('id'); context=clean(n.getparent().get('context'))
  if not rid:continue
  test=clean(n.get('test'))
  message=clean(''.join(n.itertext()))
  description=re.sub(r'^\s*\['+re.escape(rid)+r'\]\s*[-–:]?\s*','',message,flags=re.I).strip()
  assert description, f'Missing assertion description: {rid}'
  R.setdefault(rid,[]).append(dict(description=description,layer=layer,sev=n.get('flag') or n.get('role') or 'Not specified',context=context,test=test if len(test)<1700 else '',tokens=sorted(set(re.findall(r'(?:cbc|cac):[\w-]+|@[\w-]+',context+' '+test))),length=bool(re.search('string-length|matches\\(|fractionDigits|decimal',test,re.I)),source=source(p)+'#L'+str(n.sourceline),official=base+'rules/'+route+'/'+rid+'/'))
L={}
for p in sorted((repo/'structure/codelist').glob('*.xml')):
 n=E.parse(str(p)).getroot(); k=tx(n,'Identifier')
 L[k]=dict(title=tx(n,'Title'),version=tx(n,'Version'),codes=[[tx(c,'Id'),tx(c,'Name')] for c in children(n,'Code')],source=source(p),official=base+'codelist/'+p.stem+'/')
F=[]
def rows(n,p,parent='',owner=None,syntax='ubl-invoice'):
 tag=loc(n)
 if tag=='Include':
  sub=(p.parent/tx(n,'Term')).resolve() if tx(n,'Term') else (p.parent/clean(n.text)).resolve()
  rows(E.parse(str(sub)).getroot(),sub,parent,owner,syntax)
  return
 term=tx(n,'Term'); attribute=tag=='Attribute'
 t='@'+term if attribute else term
 path=parent+'/'+t
 card=('0..1' if n.get('usage','').lower()=='optional' else '1..1') if attribute else n.get('cardinality','1..1')
 ref=collections.defaultdict(list)
 for a in children(n,'Reference'):ref[a.get('type')].append(clean(a.text))
 dtype=tx(n,'DataType')
 chain,limits,_=xtype(term,owner if attribute else None)
 values=[[a.get('type'),clean(a.text)] for a in children(n,'Value')]
 oid=path.strip('/').split('/')[1:]
 official=base+'syntax/'+syntax+'/'+('/'.join(v.replace(':','-') if not v.startswith('@') else v[1:] for v in oid)+'/' if oid else '')
 F.append(dict(document='creditnotes' if syntax=='ubl-creditnote' else 'fields',path=path,name=tx(n,'Name') or term,kind='Attribute' if attribute else 'Group' if term.startswith('cac:') or tag=='Document' else 'Element',card=card,terms=term_ids(ref['BUSINESS_TERM']),type=dtype,xml=chain,facets=limits,codes=ref['CODE_LIST'],rules=ref['RULE'],values=values,source=source(p)+'#L'+str(n.sourceline),official=official))
 for e in n:
  if loc(e) in ('Element','Attribute','Include'):rows(e,p,path,term,syntax)
p=repo/'structure/syntax/ubl-invoice.xml'
rows(children(E.parse(str(p)).getroot(),'Document')[0],p)
p=repo/'structure/syntax/ubl-creditnote.xml'
rows(children(E.parse(str(p)).getroot(),'Document')[0],p,syntax='ubl-creditnote')
for f in F:
 f['linked']=[i for i in f['rules'] if i in R]
 # The BT-1 syntax declares its rules. A bare cbc:ID also matches unrelated identifiers.
 if f['path'] in ('/ubl:Invoice/cbc:ID', '/ubl:CreditNote/cbc:ID'):
  f['hint']=[]
  continue
 f['hint']=[i for i,rs in R.items() if i not in f['rules'] and any(f['path'].split('/')[-1] in v['tokens'] and not re.match(r'^/?(?:ubl-creditnote:CreditNote|\(ubl-creditnote:CreditNote\))/[^|]+$',v['context']) for v in rs)] if f['kind']!='Group' else []
fpaths=[f['path'] for f in F]
print('nodes',len(F),'unique paths',len(set(fpaths)),'BT/BG',len({t for f in F for t in f['terms']}),'rules',len(R),'checks',sum(len(v) for v in R.values()),'lists',len(L),'codes',sum(len(l['codes']) for l in L.values()))
print('missing XML',[(f['path'],f['type']) for f in F if not f['xml']]); assert not [f for f in F if not f['xml']]
print('missing lists',set(c for f in F for c in f['codes'])-set(L))
print('unresolved declared rules',sorted({c for f in F for c in f['rules'] if c not in R}))
assert len(F)>170 and len(R)>400 and all(c in L for f in F for c in f['codes'])
known=next(f for f in F if f['terms']==['BT-10'])
assert known['path']=='/ubl:Invoice/cbc:BuyerReference' and known['card']=='0..1' and known['type']=='Text' and 'xs:string' in known['xml']
assert 'DE-R-015' in R and 'PEPPOL-EN16931-R003' in R
invoice=[f for f in F if f['document']=='fields']
credit=[f for f in F if f['document']=='creditnotes']
assert len(invoice)==278 and len(credit)>220
n=next(f for f in credit if f['path'].endswith('/cbc:CreditNoteTypeCode'))
assert n['terms']==['BT-3'] and n['codes']==['UNCL1001-cn'] and n['card']=='1..1'
assert any(f['path'].endswith('/cac:CreditNoteLine/cbc:CreditedQuantity') and 'BT-129' in f['terms'] for f in credit)
print('Invoice',len(invoice),'CreditNote',len(credit))
D=dict(fields=invoice,creditnotes=credit,rules=R,lists=L,release='3.0.22',commit=commit,source=git+commit+'/')
Path('dist/reference.js').write_text('globalThis.REFERENCE='+json.dumps(D,ensure_ascii=False,separators=(',',':'))+';\n')
