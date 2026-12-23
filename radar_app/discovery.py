"""Read-only, bounded historical candidate retrieval. No inference."""
from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
import hashlib, sqlite3, time
from experiments import cr02a as cr

POLICY='radar-lexical-display-v1'
STOP=set('the and for with that this from have will would could should were been what when where which your their about into than then please some there these they just also does done need using use can our you not but all how are has had more its'.split())

def informative(text): return {w for w in cr.words(text) if len(w)>=3 and w not in STOP and not w.isdigit()}

def revalidate(path, finding):
    """Re-resolve the exact selected archive record before attachment."""
    con=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=2)
    con.row_factory=sqlite3.Row
    try:
        con.execute('PRAGMA query_only=ON')
        r=con.execute(cr.BASE_SQL+' WHERE i.id=? AND '+cr.ROLE_SQL,(finding['source']['archive_row'],)).fetchone()
        if not r or cr.reason(r):return False
        rec=cr.record(r);s=finding['source'];p=finding['passage']
        return (rec.locator['raw_sha256_recomputed']==s['revision'] and rec.locator['text_sha256']==s['text_sha256'] and rec.locator['thread_external_id']==s['thread_id'] and rec.locator['external_id']==s['item_id'] and rec.text[p['start']:p['end']]==p['text'])
    finally:con.close()

def discover(path:Path, query:str, canceled, budget=15, topics=(), limit=5):
    start=time.monotonic(); terms=informative(query)
    if len(terms)<2:return [],{'scope':'insufficient query terms','scanned':0,'seconds':0}
    # Recent matching-message prefilter; rank with the CR-02A lexical Jaccard
    # and near-duplicate threshold rather than pretending exhaustive retrieval.
    needles=sorted(terms,key=lambda t:(-len(t),t))[:8]
    deadline=start+budget
    con=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=2)
    con.row_factory=sqlite3.Row
    try:
        con.execute('PRAGMA query_only=ON')
        con.set_progress_handler(lambda: int(canceled.is_set() or time.monotonic()>deadline),2000)
        con.execute('BEGIN')
        where=' OR '.join('instr(lower(i.text),?)>0' for _ in needles)
        topic_terms=sorted({w for topic in topics for w in informative(topic)})
        topic_clause=' AND ('+' OR '.join('instr(lower(i.text),?)>0' for _ in topic_terms)+')' if topic_terms else ''
        # Pre-filter cheap columns first, then resolve only eligible bounded rows.
        ids=con.execute(f'''SELECT i.id FROM items i WHERE {cr.ROLE_SQL} AND i.redaction_count=0
          AND i.content_hash IS NOT NULL AND i.created_at_ms>0 AND length(i.text) BETWEEN 1 AND 12000
          AND ({where}){topic_clause} ORDER BY i.id DESC LIMIT 3000''',needles+topic_terms).fetchall()
        scored=[]; qwords=cr.words(query); qnorm=cr.normalized_hash(query)
        for row in ids:
            if canceled.is_set() or time.monotonic()>deadline:raise TimeoutError('discovery interrupted')
            r=con.execute(cr.BASE_SQL+' WHERE i.id=? AND '+cr.ROLE_SQL,(row[0],)).fetchone()
            if not r or cr.reason(r):continue
            rec=cr.record(r); shared=terms & informative(rec.text); score=cr.jaccard(qwords,rec.words)
            if (topic_terms and not set(topic_terms)&rec.words) or len(shared)<2 or score<.025 or rec.normalized==qnorm or score>=.85:continue
            scored.append((score,rec,sorted(shared)))
        scored.sort(key=lambda t:(-t[0],-t[1].ts,t[1].id)); selected=[]; findings=[]; threads=set()
        for score,rec,shared in scored:
            if rec.thread in threads or any(cr.near(rec,x) for x in selected):continue
            selected.append(rec);threads.add(rec.thread)
            loc=rec.locator; fid=hashlib.sha256(f"history:{loc['provider_id']}:{loc['thread_external_id']}:{loc['external_id']}".encode()).hexdigest()[:24]
            # Exact passage around the first informative overlap, with full normalized source available.
            low=rec.text.lower(); hits=[low.find(w) for w in shared if low.find(w)>=0]; offset=max(0,min(hits or [0])-180); end=min(len(rec.text),offset+1000)
            findings.append({'id':fid,'source_type':'history','title':rec.text.strip().splitlines()[0][:100],
                'source':{'provider':loc['provider_id'],'thread_id':loc['thread_external_id'],'item_id':loc['external_id'],'archive_row':rec.id,'role':rec.role,'event_date':datetime.fromtimestamp(rec.ts/1000,timezone.utc).isoformat(),'ingested_at':loc['ingested_at'],'revision':loc['raw_sha256_recomputed'],'text_sha256':loc['text_sha256']},
                'passage':{'start':offset,'end':end,'text':rec.text[offset:end]},'evidence':rec.text,
                'measurements':{'lexical_jaccard':round(score,6),'shared_terms':shared,'confidence':None,'usefulness':None},
                'relationship':'Candidate lexical relationship; not independently verified.','selection_reason':'Shared terms; duplicates and repeated threads suppressed.',
                'limitations':'Archived event date is not historical availability; lexical overlap does not establish usefulness.'})
            if len(findings)==limit:break
        return findings,{'scope':'up to 3,000 newest matching eligible message rows; not exhaustive','topic_filter':list(topics),'archive':path.name,'scanned':len(ids),'seconds':round(time.monotonic()-start,3)}
    finally:con.close()
