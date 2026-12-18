from playwright.sync_api import sync_playwright
from pathlib import Path
import sys,json
out=Path('output/playwright')
import tempfile,threading,shutil
sys.path.insert(0,str(Path.cwd()))
import server
tmp=tempfile.TemporaryDirectory()
for path in server.STORIES.glob('*/book.json'):
 d=Path(tmp.name)/path.parent.name;d.mkdir()
 shutil.copyfile(path,d/'book.json')
 (d/'media').symlink_to(path.parent/'media')
server.STORIES=Path(tmp.name)
class Quiet(server.Handler):
 def log_message(self,*args):pass
http=server.ThreadingHTTPServer(('127.0.0.1',0),Quiet)
threading.Thread(target=http.serve_forever,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome',headless=True,args=['--enable-unsafe-swiftshader'])
 page=b.new_page(viewport={'width':1440,'height':970},reduced_motion='reduce')
 page.set_default_timeout(10000)
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('console',lambda m:print(m.text[:200],flush=True) if m.type=='error' else None)
 page.goto(f'http://127.0.0.1:{http.server_port}/#people')
 page.locator('.people .lib-card img[src^="data:"]').nth(7).wait_for(timeout=22000)
 page.locator('.people.lib-grid').screenshot(path=out/'cast-library.png')
 def act(s):page.locator('[data-action="'+s+'"]').first.click()
 act('lib-open:4')
 page.locator('[data-action^="lib-view:"]').first.click()
 bar=page.locator('.scene-cast')
 bar.wait_for()
 print(bar.inner_text(),flush=True)
 page.wait_for_timeout(1300)
 page.locator('[data-view=actor]').click()
 page.locator('#linked-preview canvas').screenshot(path=out/'cast-linked.png')
 page.get_by_label('人物动作',exact=True).select_option('bow')
 bar.get_by_role('button').wait_for()
 page.wait_for_function("!document.querySelector('.scene-cast button').disabled")
 print(bar.inner_text(),flush=True)
 page.locator('.motion-bar input').evaluate('(el)=>{el.value=42.35;el.dispatchEvent(new Event("input",{bubbles:true}))}')
 page.locator('#linked-preview canvas').screenshot(path=out/'cast-linked-bow.png')
 bar.get_by_role('button').click()
 page.get_by_text('已保存到本场景',exact=False).wait_for()
 page.reload()
 act('lib-open:4')
 page.locator('[data-action^="lib-view:"]').first.click()
 bar.wait_for()
 assert page.get_by_label('人物动作',exact=True).input_value()=='bow'
 print("persisted",bar.inner_text(),flush=True)
 if 'all' in sys.argv:
  print(page.evaluate('''async()=>{
    const api=window.Rujuan3D;let n=0
    for(const [id,[,poses,count]] of Object.entries(api.roles))
     for(let member=0;member<(count||poses.length);member++)
      for(const action of Object.keys(api.actions)){
       const rig=await api.createCharacter({id,member,action,settings:{}})
       rig.seek(rig.duration*.55)
       rig.root.traverse(o=>{if(o.isMesh&&!o.geometry.attributes.position.array.every(Number.isFinite))throw Error([id,member,action])})
       rig.dispose();n++
      }
    return n
  }'''),flush=True)
 for viewer in ['four-scenes','night-road']:
  page.goto(f'http://127.0.0.1:{http.server_port}/{viewer}/index.html?t=42')
  page.locator('canvas').first.wait_for()
  page.wait_for_timeout(2700)
  print(viewer,page.locator('body').inner_text()[:110],flush=True)
  page.screenshot(path=out/('cast-'+viewer+'.png'))
 print(errors,flush=True);assert not errors
 b.close()
