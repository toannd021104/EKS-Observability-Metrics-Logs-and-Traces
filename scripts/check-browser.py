#!/usr/bin/env python3
"""Validate the actual Hugo interface and rendered lesson assets in Chromium."""
import asyncio,json,re,os
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1]
async def main():
 async with async_playwright() as pw:
  b=await pw.chromium.launch(**({'executable_path':os.environ['CHROME_BIN']} if os.getenv('CHROME_BIN') else {}),headless=True,args=['--no-sandbox'])
  p=await b.new_page(viewport={'width':1440,'height':1000});errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  p.on('response',lambda r:errors.append(str(r.status)+' '+r.url) if r.status>=400 and 'localhost:1393'in r.url else None)
  checks=[]
  for f in sorted((ROOT/'workshop/content').rglob('_index.md')):
   route=str(f.parent.relative_to(ROOT/'workshop/content'));route='' if route=='.' else route+'/'
   await p.goto('http://127.0.0.1:1393/'+route,wait_until='networkidle')
   result=await p.evaluate('''() => ({lang:document.documentElement.lang,overflow:document.documentElement.scrollWidth>innerWidth+1,images:[...document.querySelectorAll('article img,main img,#body-inner img')].map(x=>({src:x.getAttribute('src'),loaded:x.complete&&x.naturalWidth>0}))})''')
   checks.append({'route':route,**result})
  await p.goto('http://127.0.0.1:1393/3-logging/2-fluent-bit/',wait_until='networkidle');await p.screenshot(path=str(ROOT/'evidence/site-desktop.png'),full_page=True)
  await p.set_viewport_size({'width':390,'height':844});await p.screenshot(path=str(ROOT/'evidence/site-mobile.png'),full_page=True)
  mobile=await p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  (ROOT/'evidence/site-verification.json').write_text(json.dumps({'pages':checks,'javascript_http_errors':errors,'mobile_no_page_overflow':mobile,'status':'browser-executed'},indent=2))
  print('Pages',len(checks),'errors',len(errors),'mobile fits',mobile,'unloaded images',sum(not x['loaded'] for c in checks for x in c['images']))
  await b.close()
asyncio.run(main())
