"""Optional real History + Chrome end-to-end smoke. Prints aggregate status only."""
import argparse,tempfile,threading,re
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from .server import RadarServer
from .git_discovery import authorize

def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--git-repo',type=Path);p.add_argument('--chrome',default=r'C:\Program Files\Google\Chrome\Application\chrome.exe');args=p.parse_args()
 with tempfile.TemporaryDirectory() as d,RadarServer(('127.0.0.1',0),args.archive,Path(d)/'feedback.jsonl',[authorize(args.git_repo)] if args.git_repo else []) as server:
  threading.Thread(target=server.serve_forever,daemon=True).start()
  try:
   with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path=args.chrome);page=browser.new_page(viewport={'width':1360,'height':920});errors=[];page.on('pageerror',lambda _:errors.append(1));page.goto(f'http://127.0.0.1:{server.server_port}/');assert not page.locator('#environment').is_visible();page.locator('#text').fill('What were our last commits on Writer?' if args.git_repo else 'Cognitive Radar ZeroModel Workbench Sidecar context incorporation');page.get_by_role('button',name='Record turn').click();expect(page.locator("#miniCount")).to_have_text(re.compile(r"[1-5]"),timeout=35000);page.locator('#toggle').click();page.locator('.finding').first.wait_for(timeout=25000);print('Real candidates:',page.locator('.finding').count(),flush=True)
    if args.git_repo:
     state=page.request.get(f'http://127.0.0.1:{server.server_port}/api/state').json();kinds={f['source_type'] for f in state['snapshot']['findings']};assert kinds=={'history','code'},kinds;print('PASS: both History and Git candidates',flush=True)
    page.locator('.finding').first.click();page.get_by_role('button',name='Add to context').click();page.locator('.attachment').wait_for();page.get_by_role('button',name='Remove attachment').click();page.locator('.attachment').wait_for(state='detached');page.locator('#collapse').click();assert not page.locator('#environment').is_visible();page.locator('#toggle').click();assert page.locator('#environment').is_visible();page.locator('#radar [role=button]').first.press('Enter');page.get_by_role('button',name='Add to context').click();page.locator('.attachment').wait_for();page.locator('#enabled').uncheck();page.locator('#text').fill('Consider the attached source in this follow-up.');page.get_by_role('button',name='Record turn').click();page.locator('.turn details').wait_for();assert not page.locator('.attachment').count();assert not errors;print('PASS: expanded navigation, source inspection, removable attachment, incorporation, disabled discovery; no page errors.',flush=True);browser.close()
  finally:server.shutdown()
if __name__=='__main__':main()
