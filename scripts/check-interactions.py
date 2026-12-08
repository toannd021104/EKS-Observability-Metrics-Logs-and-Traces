#!/usr/bin/env python3
"""Exercise the reused workshop interface rather than inferring behavior from a build."""
import asyncio,json,os
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1]
async def main():
 checks={}
 async with async_playwright() as pw:
  b=await pw.chromium.launch(**({'executable_path':os.environ['CHROME_BIN']}if os.getenv('CHROME_BIN')else{}),headless=True,args=['--no-sandbox']);ctx=await b.new_context(permissions=['clipboard-read','clipboard-write'],viewport={'width':1440,'height':1000});p=await ctx.new_page()
  await p.goto('http://127.0.0.1:1393/3-logging/2-fluent-bit/',wait_until='networkidle')
  code=p.locator('.copy-code').first;await code.click();clip=await p.evaluate('navigator.clipboard.readText()');checks['copy_code']=bool(clip.strip())
  await p.goto('http://127.0.0.1:1393/7-tracing/',wait_until='networkidle');await p.get_by_role('link',name='Enlarge image:',exact=False).first.click();checks['image_viewer_opens']=await p.locator('dialog.image-viewer').is_visible();await p.locator('.image-size').click();checks['original_size_toggle']=await p.locator('.image-size').get_attribute('aria-pressed')=='true';await p.keyboard.press('Escape');checks['escape_closes_image']=not await p.locator('dialog.image-viewer').is_visible()
  await p.locator('.search-toggle').click();await p.locator('#lesson-search').fill('autoscaler');await p.wait_for_timeout(1000);checks['search_results']=await p.locator('#search-results a').count()>0
  await p.set_viewport_size({'width':390,'height':844});await p.goto('http://127.0.0.1:1393/4-metrics/2-prometheus/',wait_until='networkidle');await p.locator('.menu-toggle').click();checks['mobile_menu']=await p.locator('body').evaluate('(e)=>e.classList.contains("menu-open")');await p.keyboard.press('Escape');checks['mobile_escape']=not await p.locator('body').evaluate('(e)=>e.classList.contains("menu-open")')
  links=await p.locator('a').evaluate_all('(xs)=>xs.filter(x=>x.textContent.includes("Next")||x.textContent.includes("Previous")).map(x=>x.getAttribute("href"))');checks['sequential_navigation']=bool(links)
  await b.close()
 (ROOT/'evidence/site-interactions.json').write_text(json.dumps({'checks':checks,'passed':all(checks.values())},indent=2)+'\n');print(checks)
 if not all(checks.values()):raise SystemExit('An interface check failed; inspect the recorded result.')
asyncio.run(main())
