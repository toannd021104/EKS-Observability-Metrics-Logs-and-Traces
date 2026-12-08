#!/usr/bin/env python3
"""Capture actual deployed UIs. Never constructs fake console or metric screenshots."""
import asyncio,json,re,os
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1]
CHROME=os.getenv('CHROME_BIN')
async def redact(page):
 # Redact only account identifiers and remove navigation-tour overlays, not measured data.
 account=json.loads((ROOT/'.local/identity.json').read_text()).get('Account','')
 await page.evaluate('''account => {
 const variants=[account, account.slice(0,4)+'-'+account.slice(4,8)+'-'+account.slice(8)];
 const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;
 while(n=walker.nextNode()) for(const v of variants) if(v&&n.textContent.includes(v)) n.textContent=n.textContent.split(v).join('[account redacted]');
 }''',account)
 await page.keyboard.press('Escape')
async def main():
 async with async_playwright() as pw:
  b=await pw.chromium.launch(**({'executable_path':CHROME} if CHROME else {}),headless=True,args=['--no-sandbox'])
  ctx=await b.new_context(storage_state=str(ROOT/'.local/aws-browser.json'),viewport={'width':1680,'height':1100})
  p=await ctx.new_page()
  await p.goto('https://us-east-1.console.aws.amazon.com/cloudwatch/home?region=us-east-1#logsV2:log-groups',wait_until='domcontentloaded',timeout=90000)
  await p.wait_for_timeout(15000)
  logs=p.frame_locator('iframe[name="microConsole-Logs"]')
  await logs.get_by_placeholder('Filter log groups or try pattern search').fill('/aws/containerinsights/eks-observability-lab',timeout=60000)
  await p.keyboard.press('Enter');await p.wait_for_timeout(4000)
  await redact(p)
  out=ROOT/'workshop/content/3-logging/log-groups-live.png'
  await p.screenshot(path=str(out),clip={'x':270,'y':285,'width':1390,'height':590})
  print('Captured real log groups.')
  await b.close()
asyncio.run(main())
