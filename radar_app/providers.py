"""Bounded provider composition; context defines the permitted sources."""
from .discovery import discover,revalidate
from .git_discovery import discover_git,revalidate_git
POLICY='radar-context-display-v3'

def search(archive,repos,text,canceled,profile=None,task=''):
    history=[];code=[];coverage={};failures=0
    query=text+'\n'+task if task else text
    max_findings=profile.max_findings if profile else 5
    if not profile or profile.history:
        try:history,coverage['history']=discover(archive,query,canceled,budget=profile.history_seconds if profile else 15,topics=profile.topics if profile else (),limit=min(8,max_findings))
        except Exception:coverage['history']={'status':'error','scope':'Read-only History search failed or timed out.'};failures+=1
    else:coverage['history']={'status':'disabled'}
    if canceled.is_set():return [],coverage,'error'
    if not profile or profile.git:
        try:code,coverage['git']=discover_git(repos,query,canceled,budget=profile.git_seconds if profile else 8,profile_root=profile.root if profile else None,limit=min(6,max_findings) if profile else 3)
        except Exception:coverage['git']={'status':'error'};failures+=1
    else:coverage['git']={'status':'disabled'}
    if coverage.get('git',{}).get('errors'):failures+=1
    ordered=[code,history] if not profile or profile.priority[0]=='git' else [history,code]
    # Preserve a slot for each available provider, then respect priority.
    if all(ordered) and max_findings>1:
        n=min(len(ordered[0]),max_findings-1);results=ordered[0][:n]+ordered[1][:max_findings-n]
    else:results=(ordered[0]+ordered[1])[:max_findings]
    if not profile and code and history:results=code[:3]+history[:5-min(3,len(code))]
    coverage['archive']=archive.name
    coverage['partial']=bool(failures)
    return results,coverage,'ready' if results else 'error' if failures else 'empty'

def validate(archive,repos,f):
    if f.get('source_type')=='code':return revalidate_git(repos,f)
    if f.get('source_type')=='history':return revalidate(archive,f)
    return False
