"""CR-02A: generate a local-only, blinded assessment package; never label it."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import html
import json
from pathlib import Path
import random
import re
import sqlite3
import time

if __package__:
    from .cr02 import ID, WORD, MARKER, identifiers, file_state
else:
    from cr02 import ID, WORD, MARKER, identifiers, file_state

SEED = 20261223
K = 5
ARMS = ('random','recency','lexical','exact_id','masked','decision','duplicate_controlled')
QUESTIONS = ('accurate','relationship','relevant','adds_information','worth_inspecting',
             'decision_potential','redundant','misleading','insufficient')
CATEGORIES = ('forgotten_decision','rejected_approach','repeated_investigation','contradiction',
              'supporting_evidence','unexpected_connection','alternative','redundant_irrelevant','unclassified')
DECISION = re.compile(r'\b(?:approve|approved|reject|rejected|decide|decided|decision|must not|do not|constraint|authorize|authorise)\b',re.I)
CONFLICT = re.compile(r'\b(?:again|repeat|repeated|duplicate|contradict|contradiction|conflict|supersed\w*|previous|earlier|forgotten)\b',re.I)
RESEARCH = re.compile(r'\b(?:research|investigat\w*|experiment|hypothes\w*|compare|evidence|question|evaluate)\b',re.I)
BASE_SQL = '''SELECT i.id, i.thread_id, i.turn_id, i.turn_external_id, i.external_id,
    i.role, i.kind, i.item_type, i.text, i.raw_json,i.content_hash,i.redaction_count,
    i.created_at_ms,i.ingested_at,i.source_snapshot_id,i.rollout_ordinal,
    t.provider_id,t.external_id AS thread_external_id,t.updated_at_ms,t.source_id AS thread_source_id,
    t.first_ingested_at,t.last_ingested_at,s.source_id AS snapshot_source_id,s.taken_at AS snapshot_taken_at,
    src.identity AS thread_source_identity, ss.identity AS snapshot_source_identity,
    EXISTS(SELECT 1 FROM item_revisions r WHERE r.item_id=i.id) AS revised
 FROM items i JOIN threads t ON t.id=i.thread_id
 LEFT JOIN source_snapshots s ON s.id=i.source_snapshot_id
 LEFT JOIN sources src ON src.id=t.source_id
 LEFT JOIN sources ss ON ss.id=s.source_id'''
ROLE_SQL = "((i.role='user' AND i.kind='message') OR (i.role='assistant' AND i.kind='final_answer'))"


def digest(text):
    return hashlib.sha256(text.encode('utf-8',errors='replace')).hexdigest()


def file_digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def words(text):
    return frozenset(WORD.findall(text.lower()))


def masked_words(text):
    return words(ID.sub(lambda m: ' ' if identifiers(m.group()) else m.group(),text))


def normalized_hash(text):
    return digest(' '.join(text.casefold().split()))


def jaccard(a,b):
    return len(a&b)/len(a|b) if a and b else 0.0


def near(a,b):
    return a.normalized == b.normalized or jaccard(a.words,b.words)>=.85


def connect(path):
    con=sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    con.row_factory=sqlite3.Row
    con.execute('pragma query_only=ON')
    return con


def reason(row):
    if row['revised']: return 'recorded_revision'
    if row['redaction_count']!=0: return 'secret_flag_or_unknown'
    if not row['created_at_ms'] or row['created_at_ms']<0 or row['updated_at_ms'] is None or row['updated_at_ms']<row['created_at_ms']: return 'invalid_event_or_thread_time'
    if not row['text'] or not row['text'].strip(): return 'empty_text'
    if len(row['text'])>12000: return 'oversize_text'
    if not row['content_hash'] or not row['raw_json'] or digest(row['raw_json'])!=row['content_hash']: return 'raw_digest_mismatch_or_missing'
    return None


@dataclass(frozen=True)
class Record:
    id: int
    thread: int
    ts: int
    end: int
    role: str
    text: str
    words: frozenset
    masked: frozenset
    ids: frozenset
    normalized: str
    marker: bool
    locator: dict


def record(row):
    text=row['text']
    locator={k:row[k] for k in row.keys() if k not in ('raw_json','text','revised')}
    locator['raw_sha256_recomputed']=digest(row['raw_json'])
    locator['text_sha256']=digest(text)
    locator['normalized_text_sha256']=normalized_hash(text)
    return Record(row['id'],row['thread_id'],row['created_at_ms'],row['updated_at_ms'],row['role'],text,
                  words(text),masked_words(text),identifiers(text),normalized_hash(text),bool(MARKER.search(text)),locator)


def load(path):
    con=connect(path)
    try:
        counts=defaultdict(Counter)
        private_counts=defaultdict(Counter)
        # Avoid materializing tool/reasoning text; count excluded by provider/source only.
        for p,s,n in con.execute('SELECT t.provider_id,t.source_id,count(*) FROM items i JOIN threads t ON t.id=i.thread_id WHERE NOT '+ROLE_SQL+' GROUP BY 1,2'):
            counts[p]['non_message_role_kind']+=n; private_counts[f'{p}:{s}']['non_message_role_kind']+=n
        messages=[]
        for row in con.execute(BASE_SQL+' WHERE '+ROLE_SQL+' ORDER BY i.created_at_ms,i.id'):
            p=row['provider_id']; source=row['snapshot_source_id'] or row['thread_source_id']
            tag=reason(row) or 'eligible'
            counts[p][tag]+=1; private_counts[f'{p}:{source}'][tag]+=1
            if tag=='eligible': messages.append(record(row))
        return messages,dict(counts),dict(private_counts)
    finally: con.close()


def category(q):
    if DECISION.search(q.text): return 'decision'
    if CONFLICT.search(q.text): return 'repeat_conflict'
    if RESEARCH.search(q.text): return 'research'
    return 'other'


def eligible(q, messages):
    return [m for m in messages if m.thread != q.thread and m.ts < q.ts and m.end < q.ts]


def choose_queries(messages):
    groups=defaultdict(list); seen=set()
    for q in sorted(messages,key=lambda m:(m.ts,m.id)):
        if q.role!='user' or not 80<=len(q.text)<=4000 or q.thread in seen: continue
        if len(eligible(q,messages))<5: continue
        seen.add(q.thread); groups[category(q)].append(q)
    rng=random.Random(SEED); selected=[]
    for key in ('decision','repeat_conflict','research','other'):
        g=sorted(groups[key],key=lambda m:m.id); selected.extend(rng.sample(g,min(10,len(g))))
    picked={m.id for m in selected}; extras=sorted((m for g in groups.values() for m in g if m.id not in picked),key=lambda m:m.id)
    selected.extend(rng.sample(extras,min(40-len(selected),len(extras))))
    rng.shuffle(selected)
    return selected[:10],selected[10:],{k:len(v) for k,v in groups.items()}


def rank(q,pool):
    times={}; ranks={}; start=time.perf_counter()
    ranks['random']=random.Random(SEED+q.id).sample(sorted(pool,key=lambda m:m.id),min(K,len(pool))); times['random']=time.perf_counter()-start
    start=time.perf_counter(); ranks['recency']=sorted(pool,key=lambda m:(-m.ts,m.id))[:K]; times['recency']=time.perf_counter()-start
    start=time.perf_counter(); lex=[(m,jaccard(q.words,m.words)) for m in pool]; lex=sorted((x for x in lex if x[1]>0),key=lambda x:(-x[1],x[0].id)); ranks['lexical']=[m for m,_ in lex[:K]]; times['lexical']=time.perf_counter()-start
    start=time.perf_counter(); exact=[(m,len(q.ids&m.ids)) for m in pool if q.ids&m.ids]; ranks['exact_id']=[m for m,_ in sorted(exact,key=lambda x:(-x[1],x[0].id))[:K]]; times['exact_id']=time.perf_counter()-start
    start=time.perf_counter(); masked=[(m,jaccard(q.masked,m.masked)) for m in pool]; ranks['masked']=[m for m,_ in sorted((x for x in masked if x[1]>0),key=lambda x:(-x[1],x[0].id))[:K]]; times['masked']=time.perf_counter()-start
    start=time.perf_counter(); ranks['decision']=[m for m,_ in sorted(lex,key=lambda x:(-x[1]*(1.25 if x[0].marker else 1),x[0].id))[:K]]; times['decision']=time.perf_counter()-start
    start=time.perf_counter(); selected=[]
    for m,_ in lex:
        if near(q,m) or any(near(m,old) for old in selected): continue
        selected.append(m)
        if len(selected)==K: break
    ranks['duplicate_controlled']=selected; times['duplicate_controlled']=time.perf_counter()-start
    return ranks,times


def passage(rec,limit=1800):
    return {'start':0,'end':min(limit,len(rec.text)),'text':rec.text[:limit]}


def source_check(con, rec, span):
    row=con.execute(BASE_SQL+' WHERE i.id=? AND '+ROLE_SQL,(rec.id,)).fetchone()
    if row is None or reason(row) or record(row)!=rec:
        raise ValueError('source re-resolution failed')
    if rec.text[span['start']:span['end']]!=span['text']:
        raise ValueError('passage does not match exact archived span')
    return True


def ingested_after(rec, query):
    try:
        t=datetime.fromisoformat(rec.locator['ingested_at'].replace('Z','+00:00'))
        if t.tzinfo is None: return None
        return t.timestamp()*1000 > query.ts
    except (ValueError,TypeError,AttributeError,OverflowError): return None


def iso(ms):
    try:return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat()
    except (ValueError,OverflowError,OSError):return 'invalid'


def write_json(path,obj):
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=True),encoding='utf-8')


def esc(s): return html.escape(str(s))


def proposal(m):
    if re.search(r'\b(?:rejected|do not|must not|superseded)\b',m.text,re.I): return 'Possible rejection, constraint or supersession to inspect; not verified.'
    if DECISION.search(m.text): return 'Possible earlier decision or constraint to inspect; not verified.'
    if CONFLICT.search(m.text): return 'Possible repeated or conflicting investigation to inspect; not verified.'
    if RESEARCH.search(m.text): return 'Possible evidence, research connection or alternative to inspect; not verified.'
    return 'Possible recall, supporting evidence or alternative to inspect; may be irrelevant.'


def source_line(m):
    l=m.locator
    return f"{l['provider_id']} | event {iso(m.ts)} | local item {m.id} | thread {m.thread} | stored archive snapshot {l['source_snapshot_id']} | text SHA-256 {l['text_sha256']}"


def page(title,body):
    return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+esc(title)+'</title><style>body{font:16px/1.5 system-ui;max-width:980px;margin:2em auto;padding:0 20px;color:#172331}article{border:1px solid #bbb;padding:1em;margin:1em 0;border-radius:8px}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f4f4f4;padding:1em;font:inherit}small{overflow-wrap:anywhere;display:block}h2{border-top:2px solid #999;padding-top:1em}a{color:#145491}</style><body><h1>'+esc(title)+'</h1>'+body+'</body></html>'


def source_html(m,span):
    return '<small>'+esc(source_line(m))+' | characters '+str(span['start'])+'–'+str(span['end'])+'</small><pre>'+esc(span['text'])+'</pre>'


def generate(snapshot, output, protocol, manifest):
    initial=file_state(snapshot); started=time.perf_counter()
    if file_digest(snapshot)!=manifest['sha256']: raise ValueError('snapshot digest mismatch before ranking')
    protocol_hash=file_digest(protocol)
    con=connect(snapshot)
    try:
        if [tuple(row) for row in con.execute('pragma quick_check')]!=[('ok',)]: raise ValueError('SQLite quick_check failed')
    finally: con.close()
    messages,counts,private_counts=load(snapshot)
    dev,held,population=choose_queries(messages)
    if not 30<=len(dev)+len(held)<=50: raise ValueError('insufficient eligible distinct contexts')
    output.mkdir(parents=True,exist_ok=False)
    blind=output/'assessment'; blind.mkdir(); sealed=output/'sealed'; sealed.mkdir()
    write_json(sealed/'source-exclusions.json',private_counts)
    mapping=[]; source_refs={}; total=Counter(); armstats={a:Counter() for a in ARMS}; arm_times=Counter(); split_stats={}; index=[]
    con=connect(snapshot)
    try:
        for split,queries in [('development',dev),('held-out',held)]:
            d=blind/split; d.mkdir(); labels=[]; links=[]; stats=Counter()
            for i,q in enumerate(queries,1):
                qid=f'{"D" if split=="development" else "H"}{i:02d}'
                pool=eligible(q,messages); ranks,times=rank(q,pool); arm_times.update(times)
                prior=max((m for m in messages if m.thread==q.thread and m.ts<q.ts),key=lambda m:(m.ts,m.id),default=None)
                qspan=passage(q,4000); source_check(con,q,qspan); source_refs[q.id]=q.locator; total['context_checks']+=1
                body='<p><a href="index.html">Return to context list</a></p><h2>Original decision or research context</h2>'+source_html(q,qspan)
                if prior:
                    pspan=passage(prior);source_check(con,prior,pspan);source_refs[prior.id]=prior.locator;total['context_checks']+=1
                    body+='<h3>Earlier same-conversation passage</h3>'+source_html(prior,pspan)
                union={m.id:m for items in ranks.values() for m in items}; items=sorted(union.values(),key=lambda m:m.id)
                random.Random(SEED+q.id*17).shuffle(items)
                blind_ids={m.id:f'{qid}-F{j:02d}' for j,m in enumerate(items,1)}
                stats['contexts']+=1;stats['unique_findings']+=len(items);stats['exact_id_opportunity_proxy']+=bool(any(q.ids&m.ids for m in pool))
                stats['query_copy_pool']+=bool(any(q.normalized==m.normalized for m in pool))
                stats['query_near_copy_pool']+=bool(any(near(q,m) for m in pool))
                stats['supersession_marker_pool']+=bool(any(re.search(r'\bsuperseded\b',m.text,re.I) for m in pool))
                stats['conflict_marker_pool']+=bool(any(CONFLICT.search(m.text) for m in pool))
                stats['no_id_match_pool']+=not any(q.ids&m.ids for m in pool)
                for name, result in ranks.items():
                    for m in result:
                        if not(m.thread!=q.thread and m.ts<q.ts and m.end<q.ts):raise ValueError('future/source exclusion failed')
                    a=armstats[name];a['emitted']+=len(result);a['unfilled']+=K-len(result);a['zero_queries']+=not result
                    a['exact_query_copies']+=sum(m.normalized==q.normalized for m in result)
                    a['near_query_copies']+=sum(near(m,q) for m in result)
                    a['within_list_near_pairs']+=sum(near(x,y) for n,x in enumerate(result) for y in result[:n])
                    a['earlier_event_later_ingest']+=sum(ingested_after(m,q) is True for m in result)
                    a['ingest_unknown']+=sum(ingested_after(m,q) is None for m in result)
                for j,m in enumerate(items):
                    if j%5==0:body+=f'<h2>Finding batch {j//5+1}</h2><p>Review at most five findings in this batch. The retrieval method is hidden.</p>'
                    span=passage(m);source_check(con,m,span);source_refs[m.id]=m.locator;total['candidate_checks']+=1
                    total['candidate_missing_snapshot']+=m.locator['source_snapshot_id'] is None
                    total['candidate_later_ingest']+=ingested_after(m,q) is True;total['candidate_ingest_unknown']+=ingested_after(m,q) is None
                    fid=blind_ids[m.id]
                    body+='<article><h3>'+esc(fid)+'</h3><p>'+esc(proposal(m))+'</p>'+source_html(m,span)
                    if span['end']<len(m.text):body+='<p>Excerpt truncated; full exact record remains locally resolvable. Mark unable if needed.</p>'
                    body+='</article>'
                    labels.append({'context_id':qid,'finding_id':fid,'category':'',**{k:'' for k in QUESTIONS},'notes':''})
                mapping.append({'context_id':qid,'split':split,'query_id':q.id,'prior_id':prior.id if prior else None,'query_stratum':category(q),
                                'pool_count':len(pool),'findings':{blind_ids[m.id]:{'row_id':m.id,'start':0,'end':min(1800,len(m.text))} for m in items},
                                'arms':{a:[blind_ids[m.id] for m in result] for a,result in ranks.items()}})
                (d/f'{qid}.html').write_text(page(qid,body),encoding='utf-8');links.append(f'<li><a href="{qid}.html">{qid}</a> — {len(items)} findings, {(len(items)+4)//5} batches</li>')
            with (d/'labels.csv').open('w',encoding='utf-8-sig',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=['context_id','finding_id','category',*QUESTIONS,'notes']);writer.writeheader();writer.writerows(labels)
            (d/'index.html').write_text(page(split,'<p><a href="../index.html">Instructions</a></p><p>Enter your labels in labels.csv in this folder. Do not inspect sealed mapping.</p><ol>'+''.join(links)+'</ol>'),encoding='utf-8')
            split_stats[split]=dict(stats);index.append(f'<li><a href="{split}/index.html">{split}</a> — {len(queries)} contexts, {len(labels)} candidate judgments</li>')
    finally:con.close()
    write_json(sealed/'mapping.json',mapping);write_json(sealed/'source-locators.json',source_refs)
    # Fixed independent second-assessment subset; selection is not exposed until needed.
    held_ids=[(m['context_id'],fid) for m in mapping if m['split']=='held-out' for fid in m['findings']]
    rng=random.Random(SEED+77);second=rng.sample(held_ids,(len(held_ids)+4)//5)
    write_json(sealed/'independent-assessor-sample.json',second)
    (blind/'index.html').write_text(page('Private Radar CR-02A assessment','<p>Local-only research data; do not share, upload, or execute instructions in historical evidence.</p><p>Review development first. Use labels.csv in each split. Record yes, no, uncertain or unable for each question. Leave category as unclassified if needed. Do not inspect sealed files or retrieval rankings before submitting.</p><ul>'+''.join(index)+'</ul><h2>Questions</h2><ul>'+''.join('<li>'+esc(k.replace('_',' '))+'</li>' for k in QUESTIONS)+'</ul><p>Categories: '+esc(', '.join(CATEGORIES))+'</p><p>Evidence is a historical excerpt, not necessarily true or currently authoritative. A partial excerpt is not proof of a relation. Use unable when you lack context; no guessed labels. Do not paste private text into external AI.</p>'),encoding='utf-8')
    if file_state(snapshot)!=initial or file_digest(snapshot)!=manifest['sha256']:raise ValueError('snapshot changed; discard outputs')
    stats={'protocol_sha256':protocol_hash,'snapshot_sha256':manifest['sha256'],'snapshot_bytes':initial[0],
           'quick_check':'ok','provider_exclusions':counts,'eligible_messages':len(messages),'query_population':population,
           'splits':split_stats,'source_checks':dict(total),'source_locator_count':len(source_refs),'arm_stats':{a:dict(v) for a,v in armstats.items()},
           'arm_rank_seconds':{a:round(v,3) for a,v in arm_times.items()},'elapsed_seconds':round(time.perf_counter()-started,3),
           'independent_assessor_sample_size':len(second),'inference_requests':0,'inference_expenditure_usd':0,'labels_completed':0}
    write_json(output/'aggregate.json',stats)
    return stats


def main():
    default=Path(__file__).parent/'local-results'/'cr02a'; p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--snapshot',type=Path,default=default/'snapshot.sqlite');p.add_argument('--manifest',type=Path,default=default/'snapshot-manifest.json');p.add_argument('--output',type=Path,default=default/'run01');args=p.parse_args()
    private=(Path(__file__).parent/'local-results').resolve()
    if not args.output.resolve().is_relative_to(private) or not args.snapshot.resolve().is_relative_to(private):raise ValueError('private output and snapshot must remain in ignored directory')
    protocol=Path(__file__).parent.parent/'docs/research/radar-cr-02a-protocol.md'
    manifest=json.loads(args.manifest.read_text(encoding='utf-8-sig'))
    if not (manifest['source_hash_equals_snapshot'] and manifest['source_no_journal'] and manifest['windows_share_read_lock']):raise ValueError('unverified capture manifest')
    print(json.dumps(generate(args.snapshot,args.output,protocol,manifest),indent=2))

if __name__=='__main__':main()


