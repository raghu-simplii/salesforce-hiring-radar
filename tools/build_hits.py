"""Turn a raw LinkedIn scan (tag|jobId|title|company|location|age) into DATA.hits. See RUNBOOK.md."""
import json, re, sys, datetime
from collections import Counter, OrderedDict
import os
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if len(sys.argv)!=4: sys.exit('usage: build_hits.py YYYY-MM-DD scans/linkedin-YYYY-MM-DD.txt out_hits.json')
SCAN=datetime.date.fromisoformat(sys.argv[1]); SCAN_S=sys.argv[1]
cfg=json.load(open(REPO+'/config.json'))
CO={ 'jadeglobal':('jade-global','Jade Global','Jade Global'),'yash':('yash-technologies','YASH Technologies','YASH'),
 'persistent':('persistent-systems','Persistent Systems','Persistent'),
 'birlasoft':('birlasoft','Birlasoft','Birlasoft'), 'acuity':('acuity-analytics','Acuity Analytics','Acuity'),
 'carrier':('carrier','Carrier','Carrier'), 'tachyon':('tachyon-technologies','Tachyon Technologies','Tachyon'),
 'infovision':('infovision','InfoVision','InfoVision'), 'copeland':('copeland','Copeland','Copeland'),
 'marlabs':('marlabs','Marlabs','Marlabs'), 'orsnasco':('ors-nasco','ORS Nasco','ORS Nasco'),
 'ciklum':('ciklum','Ciklum','Ciklum'), 'zinnia':('zinnia','Zinnia','Zinnia'),
 'liberty':('liberty-personnel-services','Liberty Personnel Services','Liberty'),
 'randstad':('randstad','Randstad','Randstad'),'merkle':('merkle','Merkle','Merkle'),
 'lloyds':('lloyds-list-intelligence',"Lloyd's List Intelligence","Lloyd's List")}
badge={c['key']:c.get('short',c['name']) for c in cfg['companies']}
GEO={'IN':'India','US':'United States','UK':'United Kingdom'}
SF=re.compile(r'salesforce|sfdc|\bcpq\b|marketing cloud|data 360|agentforce|copado|crma\b|revenue cloud|health cloud|service cloud|sales cloud|experience cloud|\bfsl\b|servicemax|vlocity|mulesoft',re.I)
# business / non-IT roles to drop everywhere
EXC=re.compile(r'diversity opportunities|account director|security master|accounts? (receivable|payable)|\bsales\b(?! cloud)|inside sales|account (manager|executive)|business development|recruit|talent|\bhr\b|human resources|learning partner|training (specialist)|academy|material planner|customer support executive|marketing(?! cloud)|finance|financial (systems )?analyst|legal|compliance|credit|lending|treasury|warehouse|territory|category manager|people operations|sourcing specialist|payroll|procurement|buyer|controller|accountant|audit|tax\b|facilit|administrative assistant|executive assistant|intern\b|investment|equity|research analyst|fund |loan|kyc|aml\b|valuation|strategic account|client (partner|success)|customer success|presales|pre-sales|content writer|copywriter|graphic|commercial enablement|revenue operations|islamic banking|regulatory capital|payments business analyst|cad design|latex',re.I)
# for non-IT-services companies, require an IT signal in the title
INC=re.compile(r'software|developer|\bdev\b|devops|\bsre\b|engineer(?!ing technician)|architect|data|cloud|\bit\b|\bqa\b|sdet|test|full ?stack|\.net|java|python|react|salesforce|sfdc|crm|sap\b|oracle|servicenow|security|cyber|network|database|dba|\bai\b|ml\b|analytics|\bbi\b|power ?bi|snowflake|etl|integration|platform|systems? (analyst|admin|engineer)|scrum|product (owner|manager)|program manager|project manager|technical|mdm|erp|automation|firmware|embedded|ecommerce|digital',re.I)
HARD_NONIT=re.compile(r'\bfea\b|pcb|motor control|engineer i process|product design|^system engineer|system engineering|quality assurance|engineer l1|^(senior |sr\.? )?(product|project|program) manager$|research project|mechanical|electrical|manufactur|quality engineer|process engineer|design engineer|test engineer|lab |hvac|controls engineer|application engineer|field service|service technician|production|industrial|supply chain|logistics|materials|welding|tool|machin|assembly|maintenance|refriger|compressor|power electronics|hardware|validation engineer|reliability|plant|sales engineer|project engineer|npd|product engineer|thermal|acoustic|firmware|embedded|plm|engineering manager',re.I)
SELECTIVE={'acuity','copeland','orsnasco','zinnia','lloyds','carrier','liberty'}
def age_to_date(a):
    a=a.strip()
    m=re.match(r'(\d+) (minute|hour|day|week|month)s?',a)
    if not m: return None,'unknown'
    n,u=int(m.group(1)),m.group(2)
    d={'minute':0,'hour':0,'day':n,'week':7*n,'month':30*n}[u]
    conf='exact' if u in('minute','hour','day') else ('high' if u=='week' else 'medium')
    return (SCAN-datetime.timedelta(days=d)).isoformat(),conf
KNOWN={v[1] for v in CO.values()}|{'InfoVision Inc.','Liberty Personnel Services, Inc.'}
def norm(p):
    if len(p)==6: return p
    for k in range(3,len(p)-2):
        if p[k].strip() in KNOWN: return [p[0],p[1],' | '.join(p[2:k]),p[k],' | '.join(p[k+1:-1]),p[-1]]
    return [p[0],p[1],p[2],' | '.join(p[3:-2]),p[-2],p[-1]]
rows=[norm(l.rstrip('\n').split('|')) for l in open(os.path.join(REPO,sys.argv[2])) if l.strip()]
sfkw=set(); byid=OrderedDict(); dropped=Counter(); kept_examples=[]
for tag,jid,title,company,loc,age in rows:
    if tag.startswith('SL-'): continue
    wide=tag.startswith('ALL-'); parts=tag.replace('ALL-','').split('-'); ck=parts[0]; geo=parts[1][:2]
    key,name,_=CO[ck]
    title=title.strip()
    if company.strip()==title or company.strip() not in {v[1] for v in CO.values()}|{'InfoVision Inc.','Liberty Personnel Services, Inc.','Liberty Personnel Services'}:
        # shifted row: title duplicated, location missing
        loc=''
    if not wide: sfkw.add(jid)
    r=byid.get(jid)
    if r is None:
        byid[jid]=dict(jid=jid,ck=ck,key=key,name=name,title=title,loc=loc.strip(),age=age.strip(),geo=geo)
    else:
        if not r['age'] and age.strip(): r['age']=age.strip()
        if not r['loc'] and loc.strip(): r['loc']=loc.strip()
hits=[]; nodate=0; DT=[]
for r in byid.values():
    t=r['title']; is_sf=bool(SF.search(t)) or r['jid'] in sfkw
    if re.search(r'diversity opportunities',t,re.I): dropped['placeholder']+=1; continue
    OV=re.search(r'developer|architect|\bsap\b|s/4hana|\berp\b|\bit risk|vciso|d365|financial systems|test engineer',t,re.I) and not re.search(r'latex|cad design|sales (manager|leader|director)|avp sales|vice president',t,re.I)
    if EXC.search(t) and not SF.search(t) and not OV: dropped['business role']+=1; DT.append(r['name']+': '+t); continue
    if r['ck'] in SELECTIVE:
        if not SF.search(t) and (not INC.search(t) or HARD_NONIT.search(t)): dropped['non-IT at '+r['name']]+=1; continue
    # keyword hit on description only, at a selective company, with a non-IT title -> not reliable
    d,conf=age_to_date(r['age'])
    if d is None:
        nodate+=1
        known=[(abs(int(k)-int(r['jid'])),v['age']) for k,v in byid.items() if v['age'] and not v['age'].startswith('(')]
        d,_=age_to_date(min(known)[1]); conf='medium'; r['age']='(not shown; dated from the nearest listing ID)'
    loc=r['loc'] or GEO[r['geo']]
    if GEO[r['geo']] not in loc and r['geo']=='IN': loc=loc+', India'
    url='https://www.linkedin.com/jobs/view/'+r['jid']
    why=("Title names a Salesforce skill." if SF.search(t) else "Matched LinkedIn's Salesforce keyword search for this company (term is in the posting, not the title).") if is_sf else "IT role from the company's LinkedIn listings."
    hits.append(OrderedDict(author_name=r['name'],author_title='Official listing',author_company=r['name'],
      post_date=d,post_url=url,
      post_text_excerpt=f"Official {r['name']} LinkedIn listing. {t}. {loc}. LinkedIn posting age on the {SCAN_S} scan: {r['age']}. {why} Read from the signed-in LinkedIn jobs search; the job page itself was not opened.",
      roles=[t],location=loc,experience='',apply_info=url,source_type='job_listing',date_confidence=conf,
      company_key=r['key'],company_badge=badge.get(r['key'],r['name']),is_salesforce=is_sf,still_open=True))
hits.sort(key=lambda h:(h['post_date'],h['is_salesforce']),reverse=True)
json.dump(hits,open(sys.argv[3],'w'),ensure_ascii=False,indent=1)
print('raw rows',len(rows),'unique ids',len(byid),'kept',len(hits),'no-date',nodate)
print('dropped',dict(dropped))
print('by company',Counter(h['author_company'] for h in hits).most_common())
print('salesforce',sum(h['is_salesforce'] for h in hits))
print('sf by company',Counter(h['author_company'] for h in hits if h['is_salesforce']).most_common())

