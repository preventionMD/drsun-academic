"""Public bibliographic metadata only. No account credentials or scraping."""
import datetime as dt
import json, os, re, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'
CFG=json.loads((ROOT/'config.json').read_text())
ORCID=CFG['orcid']
NOW=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
EUTIL='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
BASE='https://api.crossref.org/works'
def norm(s): return ' '.join(re.findall(r'\w+',str(s).casefold()))
def titlekey(s): return ''.join(re.findall(r'\w',str(s).casefold()))
def doi(s): return re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',str(s or '').strip(),flags=re.I).lower()
def text(el): return ''.join(el.itertext()).strip() if el is not None else ''
def val(d,*keys):
    for k in keys:
        if not isinstance(d,dict): return None
        d=d.get(k)
    return d
def get(url, params=None, accept='application/json'):
    if params: url+='?'+urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'Accept':accept,'User-Agent':'ChenyuSunAcademicWebsite/2.0 (public bibliography sync)'}),timeout=35) as r:
                b=r.read()
            time.sleep(.4)
            return b
        except Exception:
            if attempt==2: raise
            time.sleep(2**(attempt+1))
def js(url,params=None): return json.loads(get(url,params))
def kind(types):
    t=' '.join(types).lower()
    if 'preprint' in t or 'posted-content' in t: return 'preprint'
    if 'conference' in t or 'proceedings' in t or 'meeting abstract' in t or 'abstract' in t: return 'conference'
    if any(x in t for x in ('journal article','journal-article','review','meta-analysis','clinical trial','letter','editorial','comment','published erratum','retraction')): return 'journal'
    return 'other'
def load_orcid():
    data=js('https://pub.orcid.org/v3.0/'+ORCID+'/works')
    if 'group' not in data: raise ValueError('Unexpected ORCID response')
    out=[]
    for group in data['group']:
        for w in group.get('work-summary',[]):
            title=val(w,'title','title','value')
            if not title: continue
            ids={x.get('external-id-type','').lower():x.get('external-id-value') for x in val(w,'external-ids','external-id') or [] if x.get('external-id-relationship')=='self'}
            y=val(w,'publication-date','year','value') or ''
            m=val(w,'publication-date','month','value') or '01'
            d=val(w,'publication-date','day','value') or '01'
            out.append(dict(title=title,journal=val(w,'journal-title','value') or '',year=y,date=f'{y}-{m.zfill(2)}-{d.zfill(2)}' if y else '',doi=doi(ids.get('doi')),pmid=str(ids.get('pmid') or ''),type=kind([w.get('type','')]),sources=['ORCID'],identity='ORCID public record'))
    return out
def name_matches(a):
    return norm(a.get('name','')) in ('chenyu sun','chen yu sun','sun chenyu','sun chen yu')
def pubmed_record(node):
    med=node.find('MedlineCitation'); art=med.find('Article')
    authors=[]
    for a in art.findall('AuthorList/Author'):
        authors.append(dict(name=(text(a.find('ForeName'))+' '+text(a.find('LastName'))).strip(),orcid=next((text(i).split('/')[-1] for i in a.findall('Identifier') if i.get('Source','').lower()=='orcid'),''),aff='; '.join(text(x) for x in a.findall('AffiliationInfo/Affiliation'))))
    ids={x.get('IdType'):text(x) for x in node.findall('PubmedData/ArticleIdList/ArticleId')}
    date=art.find('ArticleDate')
    if date is None: date=art.find('Journal/JournalIssue/PubDate')
    yr=text(date.find('Year')) if date is not None else ''
    if not yr and date is not None: yr=(re.search(r'\b\d{4}\b',text(date.find('MedlineDate'))) or [''])[0]
    month=text(date.find('Month')) if date is not None else ''
    day=text(date.find('Day')) if date is not None else ''
    if not month.isdigit(): month=str({m:i for i,m in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],1)}.get(month[:3],1))
    types=[text(x) for x in art.findall('PublicationTypeList/PublicationType')]
    return dict(title=text(art.find('ArticleTitle')),journal=text(art.find('Journal/Title')),year=yr,date=f'{yr}-{month.zfill(2)}-{(day or "01").zfill(2)}' if yr else '',doi=doi(ids.get('doi')),pmid=text(med.find('PMID')),type=kind(types),authors=[a['name'] for a in authors],sources=['PubMed']),authors
def pub_params(**kwargs):
    p={'db':'pubmed','tool':'chenyu_sun_website',**kwargs}
    if os.getenv('NCBI_API_KEY'): p['api_key']=os.environ['NCBI_API_KEY']
    if os.getenv('NCBI_EMAIL'): p['email']=os.environ['NCBI_EMAIL']
    return p
def pubmed(approved_pmids,approved_dois):
    query=f'("{ORCID}"[AUID] OR "Sun Chenyu"[FAU] OR "Sun Chen Yu"[FAU])'
    p=pub_params(term=query,retmode='json',retmax=9999)
    r=js(EUTIL+'esearch.fcgi',p)['esearchresult']
    if int(r['count'])>9999: raise ValueError('PubMed result exceeds safe pagination limit')
    ids=set(r['idlist'])|set(approved_pmids)
    # Retrieve DOI-only confirmed items, when PubMed has indexed them.
    for x in range(0,len(approved_dois),30):
        terms=' OR '.join('"'+d+'"[AID]' for d in sorted(approved_dois)[x:x+30])
        if terms: ids.update(js(EUTIL+'esearch.fcgi',pub_params(term=terms,retmode='json',retmax=200))['esearchresult']['idlist'])
    accepted=[]; review=[]
    ids=sorted(ids)
    for x in range(0,len(ids),100):
        root=ET.fromstring(get(EUTIL+'efetch.fcgi',pub_params(id=','.join(ids[x:x+100]),retmode='xml'),accept='application/xml'))
        if root.tag!='PubmedArticleSet': raise ValueError('Unexpected PubMed response')
        for node in root.findall('PubmedArticle'):
            p,aa=pubmed_record(node)
            matches=[a for a in aa if name_matches(a)]
            if any(a['orcid']==ORCID for a in aa): reason='Exact ORCID on PubMed author'
            elif p['pmid'] in approved_pmids or (p['doi'] and p['doi'] in approved_dois): reason='Confirmed identifier'
            elif any(a['orcid'] and a['orcid']!=ORCID for a in matches): reason=''
            elif any(any(s in a['aff'].lower() for s in CFG['affiliation_patterns']) for a in matches) and any(norm(a['name']) in CFG['collaborators'] for a in aa): reason='Exact full name + author affiliation + known coauthor'
            else: reason=''
            if reason:
                p['identity']=reason; accepted.append(p)
            elif matches:
                p['identity']='Unconfirmed: review required'; review.append(p)
    return accepted,review
def crossref():
    cursor='*'; result=[]
    for _ in range(30):
        params={'filter':'orcid:'+ORCID,'rows':100,'cursor':cursor}
        if os.getenv('NCBI_EMAIL'): params['mailto']=os.environ['NCBI_EMAIL']
        r=js(BASE,params)['message']; items=r['items']
        for w in items:
            aa=w.get('author',[])
            if not any(a.get('ORCID','').split('/')[-1]==ORCID for a in aa): continue
            title=(w.get('title') or [''])[0]
            if not title: continue
            parts=(val(w,'published','date-parts') or [[]])[0]
            y=str(parts[0]) if parts else ''
            date='-'.join([str(parts[0]),str(parts[1] if len(parts)>1 else 1).zfill(2),str(parts[2] if len(parts)>2 else 1).zfill(2)]) if parts else ''
            result.append(dict(title=title,journal=(w.get('container-title') or [''])[0],year=y,date=date,doi=doi(w['DOI']),pmid='',type=kind([w.get('type','')]),authors=[(a.get('given','')+' '+a.get('family','')).strip() for a in aa],sources=['Crossref'],identity='Exact ORCID on Crossref author',crossref_citations=w.get('is-referenced-by-count')))
        if len(items)<100: return result
        cursor=r.get('next-cursor')
        if not cursor: break
    raise ValueError('Crossref pagination limit or incomplete cursor')
def excluded(p): return (p.get('pmid') and p['pmid'] in CFG['excluded_pmids']) or (p.get('doi') and p['doi'] in {doi(x) for x in CFG['excluded_dois']})
def merge(rows):
    out=[]
    for p in rows:
        if not p.get('title') or excluded(p): continue
        match=next((q for q in out if (p.get('pmid') and p['pmid']==q.get('pmid')) or (p.get('doi') and p['doi']==q.get('doi')) or (not (p.get('doi') and q.get('doi')) and not (p.get('pmid') and q.get('pmid')) and titlekey(p['title'])==titlekey(q['title']) and p.get('year')==q.get('year'))),None)
        if match is None: out.append(p.copy()); continue
        src=sorted(set(match.get('sources',[])+p.get('sources',[])))
        for k,v in p.items():
            if v is None or v=='' or v==[]: continue
            if k in ('crossref_citations','pmid','doi') or not match.get(k) or match.get(k)=='other' or ('PubMed' in p.get('sources',[]) and k in ('title','journal','year','date','authors')): match[k]=v
        if p.get('type') in ('conference','preprint'): match['type']=p['type']
        match['sources']=src
    for p in out:
        if p.get('doi') in CFG.get('type_overrides',{}): p['type']=CFG['type_overrides'][p['doi']]
    return sorted(out,key=lambda p:(p.get('date') or p.get('year',''),p['title']),reverse=True)
def atomic(path,value):
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
    temp.replace(path)
def main():
    DATA.mkdir(exist_ok=True)
    path=DATA/'publications.json'; old=json.loads(path.read_text())
    rows=old['publications']; statuses=old.get('sources',{}); good=0
    # Keep known historic records and refresh exact identifiers, never wipe on source failure.
    pm=set(CFG['approved_pmids'])|{p['pmid'] for p in rows if p.get('pmid')}
    ds={doi(x) for x in CFG['approved_dois']}|{p['doi'] for p in rows if p.get('doi')}
    review=None
    for name,fn in [('ORCID',load_orcid),('Crossref',crossref),('PubMed',lambda:pubmed(pm,ds))]:
        entry=statuses.get(name,{}).copy()
        try:
            response=fn()
            if name=='PubMed': response,review=response
            rows=merge(rows+response)
            pm.update(p['pmid'] for p in response if p.get('pmid') and not excluded(p)); ds.update(p['doi'] for p in response if p.get('doi') and not excluded(p))
            entry.update(last_success=NOW,status='ok',records=len(response)); good+=1
        except Exception as e:
            print(f'{name}: {type(e).__name__}: {e}',flush=True)
            entry.update(status='failed')
        statuses[name]=entry
    rows=merge(rows)
    if review is not None:
        review=[p for p in review if not excluded(p) and p['pmid'] not in {q.get('pmid') for q in rows} and (not p['doi'] or p['doi'] not in {q.get('doi') for q in rows})]
        atomic(DATA/'review.json',{'note':'Unverified candidates; not a publication list. Approve in config.json.','items':review})
    atomic(path,{'schema':1,'orcid':ORCID,'last_attempt':NOW,'last_success':NOW if good else old.get('last_success'),'sources':statuses,'publications':rows})
    if not good: raise SystemExit('All sources failed; retained prior data')
if __name__=='__main__': main()
