// Wrap the original vector app mark as a Windows icon.
const {chromium}=require('playwright-core');
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage({viewport:{width:256,height:256}});
  await p.goto(pathToFileURL(path.resolve('static/logo.svg')).href);
  const data=await p.screenshot({omitBackground:true});
  const h=Buffer.alloc(22);
  h.writeUInt16LE(1,2);h.writeUInt16LE(1,4);h.writeUInt16LE(1,10);h.writeUInt16LE(32,12);
  h.writeUInt32LE(data.length,14);h.writeUInt32LE(22,18);
  fs.writeFileSync('static/icon.ico',Buffer.concat([h,data]));
 }finally{await browser.close()}
})()
