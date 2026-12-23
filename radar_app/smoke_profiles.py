"""Real local profile UI and bridge smoke; reports counts only, no inference."""
import argparse, tempfile, threading, time, json, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from .server import RadarServer
from .profiles import load_profiles

def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--profiles',type=Path,default=Path('profiles'));p.add_argument('--chrome',default=r'C:\Program Files\Google\Chrome\Application\chrome.exe');args=p.parse_args();profiles=load_profiles(args.profiles);origin='http://127.0.0.1:8899'
 with tempfile.TemporaryDirectory() as d,RadarServer(('127.0.0.1',0),args.archive,Path(d)/'feedback.jsonl',roam_origin=origin,profiles=profiles,default_profile='writer-development') as server:
  threading.Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
  def call(path,**body):
   req=urllib.request.Request(base+'/bridge/'+path,data=json.dumps({'session':'smoke','conversation':'local',**body}).encode(),headers={'Origin':origin,'Authorization':'Bearer '+server.bridge_token,'Content-Type':'application/json'})
   with urllib.request.urlopen(req,timeout=10) as r:return json.load(r)
  try:
   with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path=args.chrome);page=browser.new_page(viewport={'width':1360,'height':920});errors=[];page.on('pageerror',lambda _:errors.append(1));page.goto(base+'/');expect(page.locator('#profileSelect')).to_have_value('writer-development');assert not page.locator('#environment').is_visible();page.locator('#text').fill('What were our last commits on Writer?');page.get_by_role('button',name='Record turn').click();page.locator('#toggle').click();expect(page.locator('.finding').first).to_be_visible(timeout=35000)
    x=page.request.get(base+'/api/state').json();kinds={f['source_type'] for f in x['snapshot']['findings']};assert kinds=={'history','code'},kinds;print('Writer profile: '+str(len(x['snapshot']['findings']))+' candidates, both providers',flush=True)
    page.locator('.finding').first.click();page.get_by_role('button',name='Add to context').click();page.locator('.attachment').wait_for();page.on('dialog',lambda dialog:dialog.accept());page.locator('#profileSelect').select_option('radar-development');page.locator('#sessionTask').fill('Cognitive Radar context integration');page.locator('#applyProfile').click();expect(page.locator('#contextScope')).to_contain_text('radar');expect(page.locator('.attachment')).to_have_count(0);assert not page.locator('#environment').is_visible();page.locator('#toggle').click();expect(page.locator('#status')).not_to_contain_text('Searching',timeout=35000);y=page.request.get(base+'/api/state').json();assert y['snapshot']['context_profile']['id']=='radar-development';assert y['snapshot']['context_revision']==1;assert len(y['turns'])==1 and not y['attachments'];assert all(f['source'].get('repository','').lower()!='writer' for f in y['snapshot']['findings']);assert x['artifact_ref']['artifact_id']!=y['artifact_ref']['artifact_id'];assert not errors;print('PASS: profile change clears evidence, refreshes source scope, retains conversation, changes artifact, no page errors',flush=True);browser.close()
   initial=call('state');x=call('observe',entry_id=1,text='What were the last commits?');deadline=time.monotonic()+35
   while x['snapshot']['status']=='searching' and time.monotonic()<deadline:time.sleep(.2);x=call('state')
   assert any(f['source_type']=='code' for f in x['snapshot']['findings']);assert all(f['source'].get('repository','writer').lower()=='writer' for f in x['snapshot']['findings']);y=call('profile',profile_id='research',task='Cognitive Radar retrieval experiment',context_revision=0);assert y['snapshot']['context_profile']['id']=='research';assert not y['attachments'];assert 'turns' not in y;print('PASS: real authorized Roam bridge scope and context switch (not a live Roam UI)',flush=True)
  finally:server.shutdown()
if __name__=='__main__':main()
