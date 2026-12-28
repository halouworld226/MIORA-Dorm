// Exercise the release locally without accounts, microphone, or cloud services.
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const {chromium} = require('playwright')
const web = path.resolve(__dirname, '../../Dorm-v2/MIORA/web')
async function main() {
  const browser = await chromium.launch({args:['--enable-unsafe-swiftshader','--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']})
  try {
    const page = await browser.newPage({viewport:{width:1280,height:800},serviceWorkers:'block'})
    page.setDefaultTimeout(11000)
    const errors = []
    page.on('pageerror',e=>{errors.push(e.message);console.error(e.message)})
    page.on('console',m=>{if(m.type()==='error'||/GL_INVALID/.test(m.text()))console.log(m.text().slice(0,250))})
    await page.route('**/*',r=>{
      const u=new URL(r.request().url())
      if(u.origin!=='http://localhost:5066'){console.log('blocked',u.hostname,u.pathname.slice(0,66));return r.abort()}
      if(u.pathname==='/api/miora/local-settings')return r.fulfill({json:{'onboarding/completed':'true','onboarding/skipped':'true'}})
      if(u.pathname.startsWith('/api/miora/display-models'))return r.fulfill({json:{}})
      if(u.pathname.startsWith('/api/'))return r.fulfill({status:404})
      const file=path.resolve(web,'.'+(u.pathname==='/'?'/index.html':decodeURIComponent(u.pathname)))
      if(file.startsWith(web+path.sep)&&fs.existsSync(file)&&fs.statSync(file).isFile())return r.fulfill({path:file})
      return r.fulfill({status:404})
    })
    await page.addInitScript(()=>localStorage.setItem('onboarding/skipped','true'))
    await page.goto('http://localhost:5066/',{waitUntil:'domcontentloaded'})
    const later=async()=>{
      await page.locator('.startup-screen').waitFor({state:'hidden',timeout:30000})
      await page.getByText(/Set up later|稍后设置/i).first().click({timeout:3000}).catch(()=>{})
    }
    await page.waitForSelector('#dorm-view')
    const frame=page.frames().find(f=>f.url().includes('naiwa.html'))
    assert(frame)
    try{
      await frame.waitForFunction(()=>!document.querySelector('#loading'),null,{timeout:16000})
    }catch(e){console.log(await frame.locator('#loading').textContent());throw e}
    await later()
    await page.waitForTimeout(1600)
    await page.screenshot({path:path.join(web,'../Naiwa-dorm.png')})
    const result=await frame.evaluate(()=>{
      const initial=pose(0).slice()
      const moving=pose(1).some((v,i)=>Math.abs(initial[i]-v)>.001)
      return {moving,meshes:actors.length,error:g.getError(),angle}
    })
    console.log(result)
    assert.equal(result.error,0)
    assert.equal(result.meshes,10)
    assert(result.moving)
    await page.locator('#d-vision').click({timeout:6000})
    await page.locator('#d-camera button').click()
    try{
      await page.waitForSelector('#d-camera video[data-processed]',{timeout:26000})
    }catch(e){console.log(await page.locator('#d-camera').innerText());throw e}
    await page.evaluate(()=>dispatchEvent(new CustomEvent('dorm-emotion',{detail:'happy'})))
    await frame.waitForFunction(()=>emotion==='happy')
    await page.locator('#d-camera input').check()
    await page.evaluate(()=>dispatchEvent(new CustomEvent('dorm-gesture',{detail:{action:'挥手',greet:true}})))
    await page.getByText('你好，我是你的室友奶娃。',{exact:true}).waitFor()
    await frame.waitForFunction(()=>voice>0)
    await page.locator('#d-camera button').click()
    assert(await page.locator('#d-camera video').evaluate(el=>el.srcObject===null))
    await page.locator('#d-vision').click()
    console.log('PASS local camera, face + hand worker, emotion relay and stop')
    await page.evaluate(()=>document.querySelector('#dorm-view').contentWindow.postMessage({level:.6},location.origin))
    await frame.waitForFunction(()=>voice>0)
    await frame.evaluate(()=>{for(let i=0;i<5;i++)preset(i);buttons[5].click();move(.1,0)})
    assert.equal(await frame.evaluate(()=>g.getError()),0)
    await page.getByText('切换到灭霸',{exact:true}).click({timeout:6000})
    await page.waitForSelector('#dorm-view[src*="index.html"]')
    await later()
    await page.getByText('切换到奶娃',{exact:true}).waitFor()
    await page.locator('#d-classic').click()
    await page.waitForURL('**/?classic')
    assert.equal(await page.locator('#dorm-view').count(),0)
    assert.deepEqual(errors,[])
    console.log('PASS')
  }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
