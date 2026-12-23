"""Versioned local profiles. Only explicitly loaded files grant repository scope."""
from dataclasses import dataclass
from pathlib import Path
import hashlib, json, re
from .git_discovery import authorize
from .discovery import informative

@dataclass(frozen=True)
class Profile:
    id:str; name:str; version:int; mode:str; project:str; root:str; objectives:tuple; directories:tuple; documents:tuple; repos:tuple; history:bool; git:bool; topics:tuple; priority:tuple; max_findings:int; history_seconds:int; git_seconds:int; collapsed:bool; digest:str
    def public(self):
        return {'id':self.id,'name':self.name,'version':self.version,'mode':self.mode,'project':self.project,'root':self.root,'objectives':list(self.objectives),'documents':list(self.documents),'directories':list(self.directories),'repositories':[str(p) for p in self.repos],'providers':{'history':self.history,'git':self.git},'topics':list(self.topics),'priority':list(self.priority),'max_findings':self.max_findings,'history_seconds':self.history_seconds,'git_seconds':self.git_seconds,'collapsed_by_default':self.collapsed,'digest':self.digest}


def load_profile(path):
    import yaml
    class UniqueLoader(yaml.SafeLoader):pass
    def mapping(loader,node):
        result={}
        for k,v in node.value:
            key=loader.construct_object(k)
            if not isinstance(key,str) or key in result:raise ValueError('Duplicate or non-string YAML key')
            result[key]=loader.construct_object(v)
        return result
    UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,mapping)
    raw=Path(path).read_bytes()
    if len(raw)>32768:raise ValueError('Profile exceeds 32 KiB')
    if any(isinstance(t,(yaml.tokens.AliasToken,yaml.tokens.AnchorToken)) for t in yaml.scan(raw)):raise ValueError('YAML anchors and aliases are not supported')
    d=yaml.load(raw,Loader=UniqueLoader)
    def obj(v,keys):
        if not isinstance(v,dict) or set(v)!=set(keys.split()):raise ValueError(f'Expected keys: {keys}')
        return v
    def st(v):
        if not isinstance(v,str) or not v.strip() or len(v)>500:raise ValueError('Expected non-empty string (max 500 characters)')
        return v.strip()
    def seq(v,maxlen=12):
        if not isinstance(v,list) or len(v)>maxlen:raise ValueError('Invalid bounded list')
        return tuple(st(x) for x in v)
    def boolean(v):
        if type(v) is not bool:raise ValueError('Expected boolean')
        return v
    def integer(v,lo,hi):
        if type(v) is not int or not lo<=v<=hi:raise ValueError(f'Expected integer {lo}..{hi}')
        return v
    def directory(v):
        p=Path(st(v));
        if not p.is_absolute() or not p.is_dir():raise ValueError(f'Directory unavailable: {p}')
        return p.resolve(strict=True)
    obj(d,'version profile context sources discovery presentation');integer(d['version'],1,1)
    p=obj(d['profile'],'id name mode');c=obj(d['context'],'project root objectives authorized_directories documents');s=obj(d['sources'],'history git');h=obj(s['history'],'enabled topics');g=obj(s['git'],'enabled repositories');q=obj(d['discovery'],'max_findings priority history_seconds git_seconds');ui=obj(d['presentation'],'collapsed_by_default refresh')
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,62}',st(p['id'])):raise ValueError('Invalid profile id')
    if st(p['mode']) not in ('engineering','writing','research','commercial'):raise ValueError('Unknown activity mode')
    root=directory(c['root']);dirs=tuple(directory(x) for x in seq(c['authorized_directories'],8))
    def inside(p):return any(p==r or r in p.parents for r in dirs)
    if not inside(root):raise ValueError('Working directory outside authorized directories')
    repo_dirs=tuple(directory(x) for x in seq(g['repositories'],4))
    def document(x):
        p=Path(x)
        if not p.is_absolute():raise ValueError('Document path must be absolute')
        return p.resolve(strict=True)
    docs=tuple(document(x) for x in seq(c['documents']))
    if any(not inside(x) for x in (*repo_dirs,*docs)):raise ValueError('Repository or document outside authorized directories')
    repos=tuple(authorize(x) for x in repo_dirs)
    if len(set(repos))!=len(repos):raise ValueError('Duplicate repository')
    hist=boolean(h['enabled']);git=boolean(g['enabled']);topics=seq(h['topics']);priority=seq(q['priority'],2)
    topic_words={w for t in topics for w in informative(t)}
    if hist and not topic_words:raise ValueError('Enabled History requires explicit topics')
    if len(topic_words)>24:raise ValueError('At most 24 informative History topic words')
    if git and not repos:raise ValueError('Enabled Git requires repositories')
    if set(priority)!={'history','git'} or len(priority)!=2:raise ValueError('Priority must order history and git')
    if ui['refresh']!='turn_boundary':raise ValueError('Only turn_boundary refresh is supported')
    return Profile(p['id'],st(p['name']),1,p['mode'],st(c['project']),str(root),seq(c['objectives']),tuple(map(str,dirs)),tuple(map(str,docs)),repos,hist,git,topics,priority,integer(q['max_findings'],1,12),integer(q['history_seconds'],1,15),integer(q['git_seconds'],1,8),boolean(ui['collapsed_by_default']),hashlib.sha256(raw).hexdigest())


def load_profiles(directory):
    directory=Path(directory)
    if not directory.is_dir():raise ValueError(f'Profile directory unavailable: {directory}')
    result={}
    paths=sorted(directory.glob('*.yaml'))
    if len(paths)>32:raise ValueError('At most 32 profiles')
    for path in paths:
        try:p=load_profile(path)
        except Exception as e:raise ValueError(f'{path.name}: {e}') from e
        if p.id in result:raise ValueError(f'Duplicate profile id: {p.id}')
        result[p.id]=p
    if not result:raise ValueError('No YAML profiles found')
    return result
