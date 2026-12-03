"""Write a refresh into index.html and config.json.

usage: splice.py YYYY-MM-DD hits.json leads.json [contacts.tsv]

contacts.tsv (optional): company<TAB>name<TAB>title, one per line, for lead
companies that have no contacts yet. Names/titles only (ZoomInfo free search).
Existing contacts are never deleted; contacts for companies no longer on the
leads list are kept at the bottom.
"""
import json, os, re, sys, datetime
from collections import OrderedDict
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if len(sys.argv) not in (4, 5): sys.exit(__doc__)
day = sys.argv[1]; d = datetime.date.fromisoformat(day)
disp = d.strftime('%b %-d, %Y')
hits = json.load(open(sys.argv[2])); leads = json.load(open(sys.argv[3]))
P = os.path.join(REPO, 'index.html'); src = open(P).read(); dec = json.JSONDecoder()

def blk(name):
    i = src.index('const %s = ' % name) + len('const %s = ' % name)
    o, e = dec.raw_decode(src[i:]); return i, i + e, o

def put(name, obj):
    global src
    i, j, _ = blk(name); src = src[:i] + json.dumps(obj, ensure_ascii=False, indent=2) + src[j:]

_, _, D = blk('DATA'); _, _, L0 = blk('STAFFING_LEADS'); _, _, C = blk('STAFFING_CONTACTS'); _, _, CFG = blk('CONFIG')
prev_hits, prev_leads, prev_day = len(D['hits']), len(L0), D.get('end_date')
D.update(scanned_at=day + 'T12:00:00-05:00', scanned_at_display=disp + ', 12:00 PM ET', end_date=day, end_date_display=disp,
         hits=hits, scan_files=['scans/linkedin-%s.txt' % day, 'scans/staffing-ziprecruiter-%s.txt' % day],
         window=dict(start=(d - datetime.timedelta(days=30)).isoformat(), end=day, days=30, timezone='America/New_York'),
         staffing_end_date=day, staffing_end_date_display=disp,
         refresh_delta=dict(vs=prev_day, unique_hits=len(hits), prior_unique_hits=prev_hits, delta=len(hits) - prev_hits,
                            staffing_count=len(leads), staffing_prior=prev_leads))
D['careers_scan_notes'] = re.sub(r'\d{4}-\d{2}-\d{2} refresh', day + ' refresh', D.get('careers_scan_notes', ''))

if len(sys.argv) == 5:
    loc = {l['company']: l['location'] for l in leads}
    def dept(t):
        t = t.lower()
        if re.search(r'salesforce|\bcrm\b', t): return 'Salesforce / CRM'
        if re.search(r'revenue|sales operations|\bgtm\b|commercial|revops', t): return 'Revenue / Sales Operations'
        if re.search(r'business systems?|enterprise systems', t): return 'Business Systems'
        if re.search(r'information|technology|\bit\b|\bcio\b|\bcto\b|digital|\bdata\b|engineering', t): return 'Information Technology'
        return 'Operations / Leadership'
    have = {(c['company'], c['name']) for c in C}
    for line in open(sys.argv[4]):
        if not line.strip(): continue
        co, name, title = line.rstrip('\n').split('\t')
        if co not in loc or (co, name) in have: continue
        C.append(OrderedDict(company=co, domain='', name=name, title=title, department=dept(title), phone_direct='', phone_mobile='',
            phone_hq='', email='', city_state=loc[co], zoominfo_url='', pulled_from='ZoomInfo (free search)',
            notes='Pulled %s from ZoomInfo company contact search: IT, Salesforce/CRM or revenue-operations leader likely to own a Salesforce admin hire. Names and titles only; phones and emails cost ZoomInfo credits and were not pulled.' % day))
    D['contacts_end_date'] = day; D['contacts_end_date_display'] = disp

order = []
for l in leads:
    if l['company'] not in order: order.append(l['company'])
cur = OrderedDict((co, [c for c in C if c['company'] == co]) for co in order)
rest = [c for c in C if c['company'] not in cur]
C = [c for co in cur for c in cur[co]] + rest
covered = sum(1 for co in cur if cur[co])

CFG['end_date'] = day
put('DATA', D); put('STAFFING_LEADS', leads); put('STAFFING_CONTACTS', C); put('CONFIG', CFG)
open(P, 'w').write(src)
cp = os.path.join(REPO, 'config.json'); cfg = json.load(open(cp)); cfg['end_date'] = day; cfg['synced_at'] = day + 'T12:00:00-05:00'
open(cp, 'w').write(json.dumps(cfg, ensure_ascii=False, indent=2))
print('hits %d -> %d | leads %d -> %d | lead companies with contacts %d/%d | companies needing contacts: %s'
      % (prev_hits, len(hits), prev_leads, len(leads), covered, len(order), [co for co in cur if not cur[co]]))
