"""Read-only Git provider, scoped to explicitly authorised repository roots."""
from __future__ import annotations
import hashlib, re, subprocess, time
from pathlib import Path
from experiments import cr02a as cr
from .discovery import informative

HASH=re.compile(r'^(?:[0-9a-f]{40}|[0-9a-f]{64})$')
RECENT=re.compile(r'\b(?:last|latest|recent|newest|most recent)\b',re.I)
GIT_INTENT=re.compile(r'\b(?:commits?|changes?|git|history|revisions?)\b',re.I)

def git(repo,*args,timeout=4):
    p=subprocess.run(['git','--no-pager','--no-optional-locks','-C',str(repo),*args],capture_output=True,encoding='utf-8',errors='replace',timeout=timeout,check=True)
    return p.stdout

def authorize(path):
    p=Path(path).resolve(strict=True)
    if Path(git(p,'rev-parse','--show-toplevel').strip()).resolve()!=p:raise ValueError('Git path must be a repository root')
    return p

def record(repo,oid,timeout=4):
    if not HASH.fullmatch(oid):raise ValueError('Invalid commit identity')
    text=git(repo,'show','--no-patch','--format=%H%x00%cI%x00%s',oid,timeout=timeout).rstrip('\n')
    actual,date,subject=text.split('\x00',2)
    if actual!=oid:raise ValueError('Commit resolution mismatch')
    # Commit metadata only: walking trees can stall on large repositories.
    evidence=f'Commit: {oid}\nDate: {date}\nSubject: {subject}'
    return date,subject,evidence,None

def discover_git(repos,query,canceled,budget=8, profile_root=None, limit=3):
    start=time.monotonic(); terms=informative(query); names=cr.words(query); recent=bool(RECENT.search(query) and GIT_INTENT.search(query));findings=[];scanned=0;matched=[];errors=[]
    explicit=[repo for repo in repos if repo.name.casefold() in names]
    scoped=explicit or ([repo for repo in repos if repo==Path(profile_root) or repo in Path(profile_root).parents] if recent and profile_root else list(repos) if profile_root else [])
    def remaining():
        seconds=budget-(time.monotonic()-start)
        if canceled.is_set() or seconds<=0:raise subprocess.TimeoutExpired("git discovery",budget)
        return min(4,seconds)
    for repo in scoped:
        matched.append(repo.name)
        if canceled.is_set() or time.monotonic()-start>budget:break
        try:
            head=git(repo,'rev-parse','HEAD',timeout=remaining()).strip();raw=git(repo,'log','--first-parent','--max-count=80','--format=%H%x00%s',head,timeout=remaining())
            rows=[]
            for i,line in enumerate(raw.splitlines()):
                oid,_,subject=line.partition('\x00')
                if not HASH.fullmatch(oid):continue
                scanned+=1;shared=terms&informative(subject);score=cr.jaccard(cr.words(query),cr.words(subject))
                if recent or (shared and score>=.025):rows.append((i,score,oid,shared))
            rows.sort(key=lambda x:x[0] if recent else (-x[1],x[0]))
            for i,_,oid,_ in rows[:3]:
                if canceled.is_set() or time.monotonic()-start>budget:break
                date,subject,evidence,count=record(repo,oid,timeout=remaining());share=terms&informative(evidence);score=cr.jaccard(cr.words(query),cr.words(subject))
                fid=hashlib.sha256(f'git:{repo.resolve()}:{oid}'.encode()).hexdigest()[:24]
                findings.append({'id':fid,'source_type':'code','title':f'{repo.name} · {oid[:8]} · {subject[:100]}','source':{'provider':'git','repository':repo.name,'repository_root':str(repo),'commit':oid,'revision':oid,'head_at_search':head,'event_date':date,'text_sha256':cr.digest(evidence),'changed_path_count':count},'passage':{'start':0,'end':len(evidence),'text':evidence},'evidence':evidence,'measurements':{'lexical_jaccard':round(score,6),'shared_terms':sorted(share),'confidence':None,'usefulness':None,'recency_rank':i+1},'relationship':'Recent commit in scoped repository.' if recent else 'Candidate lexical relationship to commit subject.','selection_reason':'First-parent HEAD history, most recent first.' if recent else 'Lexical overlap with commit subject.', 'limitations':'Commit identity and subject verified; commit message does not establish implementation correctness. Changed paths, diffs and file contents are not inspected.'})
        except (OSError,ValueError,subprocess.SubprocessError):errors.append(repo.name)
    return findings[:limit],{'scope':'up to 80 first-parent commits per selected repository','matched_repositories':matched,'scanned':scanned,'errors':errors,'seconds':round(time.monotonic()-start,3)}

def revalidate_git(repos,finding):
    s=finding['source'];p=next((x for x in repos if str(x)==s['repository_root']),None)
    if p is None:return False
    try:_,_,evidence,_=record(p,s['commit']);span=finding['passage'];return cr.digest(evidence)==s['text_sha256'] and evidence[span['start']:span['end']]==span['text']
    except (OSError,ValueError,subprocess.SubprocessError):return False
