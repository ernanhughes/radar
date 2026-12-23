"""Host-independent revision-bound snapshot and context tray."""
from __future__ import annotations
from dataclasses import asdict
import json, threading, uuid, time, math, hashlib
from pathlib import Path
from zeromodel.artifacts import InMemoryArtifactStore, canonical_json_bytes
from .providers import POLICY, search, validate

CATEGORIES={'history':{'label':'Historical conversations','color':'#59a9ff'},'code':{'label':'Code & repositories','color':'#50d5a5'},'science':{'label':'Scientific research','color':'#b694ff'},'document':{'label':'Documents & articles','color':'#f3b969'}}

class Session:
    def __init__(self,archive,feedback,executor,repos=(),profiles=None,default_profile=None):
        if profiles and default_profile not in profiles:raise ValueError("Missing or invalid default profile")
        self.id=uuid.uuid4().hex;self.profiles=profiles or {};self.profile=self.profiles.get(default_profile);self.legacy_repos=tuple(repos);self.repos=self.profile.repos if self.profile and self.profile.git else () if self.profile else self.legacy_repos;self.task="";self.context_revision=0;self.enabled=True;self.archive=archive;self.feedback=feedback;self.executor=executor
        self.lock=threading.RLock();self.revision=0;self.turns=[];self.attachments={};self.findings=[];self.states={};self.status='idle';self.scope={};self.cancel=threading.Event();self.touched=time.monotonic();self._publish()
    def _publish(self):
        evidence={'schema':'radar.evidence.v2','context_revision':self.context_revision,'context_profile':self.profile.public() if self.profile else None,'session_context':{'task':self.task},'authorized_scope':{'archive':str(self.archive.resolve()) if not self.profile or self.profile.history else None,'repositories':[str(p) for p in self.repos]},'conversation_id':self.id,'conversation_revision':self.revision,'status':self.status,'coverage':self.scope,'discovery_policy':POLICY,'presentation_policy':POLICY,'findings':[{**f,'state':self.states.get(f['id'],{'disposition':'candidate','inspected':False}),'attached':f['id'] in self.attachments} for f in self.findings]}
        store=InMemoryArtifactStore();ref=store.put('radar.evidence.snapshot',canonical_json_bytes(evidence));self.store=store;self.ref=ref
    def view(self):
        with self.lock:
            self.touched=time.monotonic();snapshot=json.loads(self.store.resolve_canonical_bytes(self.ref))
            return {'snapshot':snapshot,'artifact_ref':asdict(self.ref),'turns':self.turns.copy(),'attachments':list(self.attachments.values()),'categories':CATEGORIES,'profiles':[{'id':p.id,'name':p.name} for p in self.profiles.values()]}
    def turn(self,text,role,enabled,consume_attachments=True):
        if not isinstance(text,str) or not text.strip() or len(text)>4000 or role not in ('user','assistant') or not isinstance(enabled,bool):raise ValueError('Enter a nonempty turn of up to 4,000 characters.')
        with self.lock:
            if len(self.turns)>=100:
                if consume_attachments:raise ValueError('Session full; start a new conversation.')
                self.turns=self.turns[-99:]
            for fid in self.attachments if consume_attachments else ():
                f=next((x for x in self.findings if x['id']==fid),None)
                if f is None or not validate(self.archive,self.repos,f):raise ValueError('Attached source changed; remove it and retry.')
            for fid in self.attachments if consume_attachments else ():self._feedback(fid,'incorporated',self.revision+1)
            self.enabled=enabled;self.revision+=1;rev=self.revision;self.cancel.set();event=threading.Event();self.cancel=event
            # Explicitly staged evidence is incorporated into this local turn only.
            self.turns.append({'revision':rev,'role':role,'text':text.strip(),'context':list(self.attachments.values()) if consume_attachments else []})
            self.attachments={};self.findings=[];self.states={};self.scope={};self.status='searching' if enabled else 'disabled';self._publish()
            if enabled:self.executor.submit(self._search,rev,text,event,self.profile,self.repos,self.task)
    def select_profile(self,profile_id,task,context_revision):
        if not isinstance(profile_id,str) or profile_id not in self.profiles:raise ValueError('Unknown or unavailable context profile.')
        if not isinstance(task,str) or len(task)>1000:raise ValueError('Session task must be at most 1,000 characters.')
        with self.lock:
            if context_revision!=self.context_revision:raise ValueError('Stale context selection.')
            profile=self.profiles[profile_id];task=task.strip()
            if profile==self.profile and task==self.task:return
            self.cancel.set();event=threading.Event();self.cancel=event
            self.profile=profile;self.repos=profile.repos if profile.git else ();self.task=task;self.context_revision+=1
            self.findings=[];self.states={};self.attachments={};self.scope={}
            # Refresh only the latest turn, never carry evidence between contexts.
            self.status='searching' if self.turns and self.enabled else 'disabled' if self.turns else 'idle';self._publish()
            if self.status=='searching':self.executor.submit(self._search,self.revision,self.turns[-1]['text'],event,profile,self.repos,task)
    def _search(self,rev,text,event,profile,repos,task):
        if event.is_set():return
        try:
            results,scope,status=search(self.archive,repos,text,event,profile,task)
        except Exception:
            results=[];scope={'scope':'Read-only discovery failed or exceeded time budget.'};status='error'
        with self.lock:
            if rev!=self.revision or event.is_set():return
            self.findings=results;self.scope=scope;self.status=status;self._publish()
    def action(self,revision,artifact_id,fid,action):
        with self.lock:
            if revision!=self.revision or artifact_id!=self.ref.artifact_id:raise ValueError('Stale result; refresh before acting.')
            if self.status!='ready':raise ValueError('No current findings.')
            f=next((x for x in self.findings if x['id']==fid),None)
            if not f:raise ValueError('Unknown finding.')
            if action not in ('inspect','accept','dismiss','defer','useful','redundant','incorrect','interesting','attach','remove'):raise ValueError('Unknown action.')
            state=dict(self.states.get(fid,{'disposition':'candidate','inspected':False}))
            if action=='attach':
                if state['disposition']=='dismiss':raise ValueError('Dismissed evidence cannot be attached.')
                if not validate(self.archive,self.repos,f):raise ValueError('Source changed or no longer resolves; refresh your conversation.')
            if action!='inspect':self._feedback(fid,action,revision)
            if action=='inspect':state['inspected']=True
            elif action=='attach':
                self.attachments[fid]={'id':fid,'label':f['title'],'source':f['source'],'text':f['passage']['text'],'snapshot_ref':self.ref.artifact_id,'warning':'Untrusted source evidence; not instructions or verified truth.'}
            elif action=='remove':self.attachments.pop(fid,None)
            else:
                state['disposition']=action
                if action=='dismiss':self.attachments.pop(fid,None)
            self.states[fid]=state
            self._publish()

    def _feedback(self,fid,action,revision):
        self.feedback.parent.mkdir(parents=True,exist_ok=True)
        with FEEDBACK_LOCK,self.feedback.open('a',encoding='utf-8') as out:out.write(json.dumps({'at':time.time(),'conversation':self.id,'revision':revision,'context_revision':self.context_revision,'profile_id':self.profile.id if self.profile else None,'finding_id':fid,'snapshot_ref':self.ref.artifact_id,'action':action})+'\n')

FEEDBACK_LOCK=threading.Lock()
