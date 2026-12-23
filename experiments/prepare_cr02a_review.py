"""Verify blank private assessment package and add exact full-source views offline."""
import csv
import json
from pathlib import Path
from cr02a import (BASE_SQL, ROLE_SQL, connect, record, reason, passage, source_check,
                   page, source_html, file_digest, QUESTIONS, K, ARMS, esc)


def main():
    root=Path(__file__).parent/'local-results'/'cr02a'; run=root/'run01'; ready=run/'READY.json'
    if ready.exists(): raise ValueError('Already prepared; preserve assessment')
    agg=json.loads((run/'aggregate.json').read_text()); mapping=json.loads((run/'sealed/mapping.json').read_text()); loc=json.loads((run/'sealed/source-locators.json').read_text())
    snapshot=root/'snapshot.sqlite'
    if agg['quick_check']!='ok' or file_digest(snapshot)!=agg['snapshot_sha256']:raise ValueError('Run or snapshot not verified')
    if not 30<=len(mapping)<=50 or len({m['query_id'] for m in mapping})!=len(mapping):raise ValueError('invalid context sample')
    if file_digest(Path(__file__).parent.parent/'docs/research/radar-cr-02a-protocol.md')!=agg['protocol_sha256']:raise ValueError('frozen protocol changed')
    count=0;con=connect(snapshot)
    try:
        for split in ('development','held-out'):
            folder=run/'assessment'/split; subset=[m for m in mapping if m['split']==split]
            with (folder/'labels.csv').open(encoding='utf-8-sig',newline='') as f:labels=list(csv.DictReader(f))
            expected={(m['context_id'],fid) for m in subset for fid in m['findings']}
            if len(labels)!=len(expected) or {(r['context_id'],r['finding_id']) for r in labels}!=expected or any(r[k] for r in labels for k in ('category',*QUESTIONS,'notes')):raise ValueError('label mismatch or already annotated')
            full=folder/'full';full.mkdir(exist_ok=True)
            for m in subset:
                if set(m['arms'])!=set(ARMS) or any(len(v)>K or not set(v)<=set(m['findings']) for v in m['arms'].values()):raise ValueError('invalid blinded mapping')
                file=folder/(m['context_id']+'.html'); body=file.read_text(encoding='utf-8')
                for fid,info in m['findings'].items():
                    row=con.execute(BASE_SQL+' WHERE i.id=? AND '+ROLE_SQL,(info['row_id'],)).fetchone()
                    if row is None or reason(row):raise ValueError('unresolved full passage')
                    rec=record(row);span=passage(rec,len(rec.text));source_check(con,rec,span)
                    if rec.locator!=loc[str(rec.id)]:raise ValueError('source metadata mismatch')
                    # No ranking or method info in assessor-visible full text view.
                    (full/(fid+'.html')).write_text(page(fid+' — exact archived record','<p><a href="../'+m['context_id']+'.html">Back to context</a></p>'+source_html(rec,span)),encoding='utf-8')
                    cue='<h3>'+esc(fid)+'</h3>'; replacement=cue+'<p><a href="full/'+fid+'.html">Read full archived passage</a></p>'
                    if replacement not in body:
                        if body.count(cue)!=1:raise ValueError('missing or ambiguous finding heading')
                        body=body.replace(cue,replacement)
                    count+=1
                file.write_text(body,encoding='utf-8')
    finally:con.close()
    if count!=agg['source_checks']['candidate_checks']:raise ValueError('candidate count discrepancy')
    guide=Path(__file__).parent.parent/'docs/research/cr02a-assessment-instructions.md'
    instructions=run/'assessment'/'INSTRUCTIONS.md';instructions.write_text(guide.read_text(encoding='utf-8'),encoding='utf-8')
    index=run/'assessment'/'index.html';body=index.read_text(encoding='utf-8');body=body.replace('<h2>Questions</h2>','<p><a href="INSTRUCTIONS.md">Detailed assessment rubric and instructions</a></p><h2>Questions</h2>');index.write_text(body,encoding='utf-8')
    ready.write_text(json.dumps({'status':'READY FOR HUMAN ASSESSMENT','contexts':len(mapping),'blank_candidate_judgments':count,'snapshot_sha256':agg['snapshot_sha256'],'protocol_sha256':agg['protocol_sha256'],'full_source_views':count,'labels_fabricated':0},indent=2),encoding='utf-8')
    print('READY:',len(mapping),'contexts;',count,'verified blank findings and full-source pages')

if __name__=='__main__':main()
