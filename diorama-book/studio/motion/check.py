from playwright.sync_api import sync_playwright
from pathlib import Path
import sys,json
out=Path('output/playwright');out.mkdir(exist_ok=True,parents=True)
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome',headless=True,args=['--enable-unsafe-swiftshader'])
 page=b.new_page(viewport={'width':1500,'height':1050},reduced_motion='reduce')
 page.on('response',lambda r: print(r.status,r.url) if r.status>=400 else None)
 page.on('pageerror',lambda e: print('ERROR',e,flush=True))
 page.on('console',lambda m:print(m.text[:220],flush=True) if m.type=='error' else None)
 page.set_default_timeout(15000)
 page.goto('http://127.0.0.1:8749/#people')
 def click(s):page.locator(s).first.click()
 def act(s):click('[data-action="'+s+'"]')
 rows=[]
 for i,num in enumerate([4,4,2,1,1,1,4,2]):
  if 'wife' in sys.argv and i not in (0,4):continue
  if 'night' in sys.argv and i!=0:continue
  if 'sample' in sys.argv and i not in [0,1,4,5]:continue
  if i==4:
   page.wait_for_timeout(1300)
   page.locator('[data-action="lib-open:4"] .lib-art').screenshot(path=out/'woman-card.png')
  act('lib-open:'+str(i))
  for v in range(num):
   if 'wife' in sys.argv and v:continue
   if 'night' in sys.argv and v!=3:continue
   if v and 'sample' in sys.argv:break
   if v:act('lib-pose:'+str(v))
   page.wait_for_selector('[data-clip="0"]')
   print(i,v,page.locator('#linked-preview h2').first.inner_text(),flush=True)
   if i==4:
    page.wait_for_timeout(650)
    page.locator('#linked-preview canvas').screenshot(path=out/'wife.png')
    for key in ['face','side','oblique','back']:
     if page.locator('#linked-preview [data-view='+key+']').count():
      click('#linked-preview [data-view='+key+']')
      page.locator('#linked-preview canvas').screenshot(path=out/('wife-'+key+'.png'))
   for a in range(5):
    click('[data-clip="%d"]'%a)
    page.wait_for_selector('.cast-clock:not([hidden])')
    seek=page.locator('.cast-clock input')
    n=int(seek.get_attribute('max'))+1
    assert n==[78,105,117,111,141][a]
    click('[data-move=next]')
    assert seek.input_value()=='1'
    seek.evaluate('(el,v)=>{el.value=v;el.dispatchEvent(new Event("input",{bubbles:true}))}',int(n*[.2,.52,.3,.8,.8][a]))
    rows.append([i,v,a,n])
    if a==0:
     seek.evaluate('(el)=>{el.value=26;el.dispatchEvent(new Event("input",{bubbles:true}))}')
     page.locator('#linked-preview canvas').screenshot(path=out/f'walk-{i}-{v}.png')
     if i==4 and 'silk' in sys.argv:
      from PIL import Image
      import io
      click('#linked-preview [data-view=oblique]')
      images=[]
      for f in range(0,n,2):
       seek.evaluate('(el,v)=>{el.value=v;el.dispatchEvent(new Event("input",{bubbles:true}))}',f)
       img=Image.open(io.BytesIO(page.locator('#linked-preview canvas').screenshot()))
       w,h=img.size
       images.append(img.crop((w//2-258,0,w//2+258,h)).convert("RGB"))
      images[0].save(out/'披帛走路.gif',save_all=True,append_images=images[1:],duration=[70,60,70]*13,loop=0)
     seek.evaluate('(el)=>{el.value=15;el.dispatchEvent(new Event("input",{bubbles:true}))}')
    if a==1:
     seek.evaluate('(el)=>{el.value=101;el.dispatchEvent(new Event("input",{bubbles:true}))}')
     page.locator('#linked-preview canvas').screenshot(path=out/f'bow-{i}-{v}.png')
     seek.evaluate('(el)=>{el.value=54;el.dispatchEvent(new Event("input",{bubbles:true}))}')
    if (i==v==0 or a==(i+v)%5 or 'all' in sys.argv):
     page.locator('#linked-preview canvas').screenshot(path=out/f'{i}-{v}-{a}.png')
    if i==v==a==0:
     page.screenshot(path=out/'first.png')
     click('[data-move=play]');page.wait_for_timeout(450);click('[data-move=play]')
     assert int(seek.input_value())!=int(n*.2)
     if 'quick' in sys.argv:break
   click('[data-clip="-1"]')
   if 'quick' in sys.argv:break
  act('lib-back')
  if 'quick' in sys.argv:break
 if len(rows)==95:(out/'review.json').write_text(json.dumps(rows))
 print(len(rows),'clips checked')
 b.close()
