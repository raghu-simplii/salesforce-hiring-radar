"""Turn raw staffing scans into STAFFING_LEADS. Unknown companies are listed for a ZoomInfo size check. See RUNBOOK.md."""
import json, re, datetime, sys, os
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if len(sys.argv)!=5: sys.exit('usage: build_leads.py YYYY-MM-DD linkedin_scan.txt ziprecruiter_scan.txt out_leads.json')
SCAN=datetime.date.fromisoformat(sys.argv[1]); SCAN_S=sys.argv[1]
_S=json.load(open(os.path.join(REPO,'tools','company_sizes.json')))
SIZE=_S['sizes']; FIX=_S['name_fixes']
EXCL={c for v in _S['excluded'].values() for c in v}
T=re.compile(r'salesforce|sfdc|\bcrm\b',re.I)
J=re.compile(r'admin|associate|junior|\bjr\b|support|coordinator|specialist|analyst',re.I)
SR=re.compile(r'administrator 4|senior|\bsr\b|lead|principal|architect|manager|director|developer|engineer|consultant|head|vp\b|\biii\b|staff|philippines',re.I)
def age(a):
    m=re.match(r'(\d+) (minute|hour|day|week|month)s?',a.strip())
    if not m: return ''
    n,u=int(m.group(1)),m.group(2)
    return (SCAN-datetime.timedelta(days={'minute':0,'hour':0,'day':n,'week':7*n,'month':30*n}[u])).isoformat()
leads=[]; seen=set(); UNK=set()
def add(src,jid,title,co,loc,a):
    title=title.replace('   ',' & ').strip()
    if not(T.search(title) and J.search(title)) or SR.search(title): return
    if co in EXCL: return
    if co not in SIZE: UNK.add(co); return
    k=(FIX.get(co,co),title.lower())
    if k in seen: return
    seen.add(k)
    n=SIZE[co]; band='unknown' if n is None else ('lt_2k' if n<2000 else '2k_5k')
    jr=bool(re.search(r'entry|junior|\bjr\b|associate|assistant',title,re.I) or re.search(r'\bI$',title))
    d=age(a) if src=='linkedin' else ''
    if src=='linkedin':
        url='https://www.linkedin.com/jobs/view/'+jid
        snip=f"LinkedIn US search, {SCAN_S} scan (signed-in jobs search, last 30 days). Card showed posting age: {a.strip() or 'not shown'}. Read from the search card; the job page itself was not opened."
    else:
        url='https://www.ziprecruiter.com/jobs-search?search=salesforce+administrator&location=United+States&days=30&lk='+jid
        snip=f"ZipRecruiter US search, {SCAN_S} scan, filtered to the last 30 days. ZipRecruiter cards show no posting date, so this lead only appears in the 30-day view. Read from the search card; the job page itself was not opened."
    leads.append(dict(title=title,company=FIX.get(co,co),location=loc.replace(' · ',' (')+(')' if ' · ' in loc else ''),source=src,url=url,
        posted_date=d,snippet=snip,seniority_guess='junior' if jr else 'admin',
        employee_count_estimate=('~{:,}'.format(n) if n else ''),
        employee_count_source=('ZoomInfo company search' if n else ''),size_band=band,
        why_included=(f"NEW {SCAN_S}. " + ("Junior-titled" if jr else "Admin-level") + " Salesforce role at a direct employer (staffing agencies filtered out by name). " +
          (f"ZoomInfo lists about {n:,} employees ({'under 2,000' if n<2000 else '2,000 to 5,000'})." if n else "Company size not confirmed; keep for Victoria's review if under ~5k."))))
for l in open(os.path.join(REPO,sys.argv[2])):
    p=l.rstrip('\n').split('|')
    if len(p)==6 and p[0].startswith('SL-'): add('linkedin',p[1],p[2],p[3].strip(),p[4],p[5])
ZMAP={'Dynasty Financial Partners, LLC':'Dynasty Financial Partners','Echodyne Corp':'Echodyne'}
for l in open(os.path.join(REPO,sys.argv[3])):
    p=l.rstrip('\n').split('|')
    if len(p)==6: add('ziprecruiter',p[1],p[2],ZMAP.get(p[3].strip(),p[3].strip()),p[4],p[5])
leads.sort(key=lambda x:(x['posted_date'],x['company']),reverse=True)
json.dump(leads,open(sys.argv[4],'w'),ensure_ascii=False,indent=1)
print(len(leads)); print('NEEDS SIZE CHECK (add to tools/company_sizes.json, then re-run):',sorted(UNK))
