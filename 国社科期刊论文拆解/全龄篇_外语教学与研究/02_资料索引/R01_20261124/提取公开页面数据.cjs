const fs=require('fs');
const path=require('path');
const vm=require('vm');
const dir=path.join(__dirname,'原始网页');
for(const name of fs.readdirSync(dir).filter(x=>x.endsWith('.html'))){
 const html=fs.readFileSync(path.join(dir,name),'utf8');
 const match=html.match(/<script[^>]*>(window\.__NUXT__=[\s\S]*?)<\/script>/);
 if(!match)continue;
 const box=Object.create(null);box.window=Object.create(null);
 vm.runInNewContext(match[1],box,{timeout:2500,contextCodeGeneration:{strings:false,wasm:false}});
 const data=box.window.__NUXT__;
 fs.writeFileSync(path.join(dir,name.replace('.html','_state.json')),JSON.stringify(data,null,2));
 const rows=[];const seen=new WeakSet();
 function visit(obj,where){
  if(!obj||typeof obj!=='object'||seen.has(obj))return;seen.add(obj);
  if(obj.resName||obj.name&&/投稿|稿约|期刊介绍/.test(obj.name)){
   const row={path:where};
   for(const k of ['id','resName','name','authors','publicationName','year','volume','period','firstPageNum','lastPageNum','doi','summary','content','html','text','contentUrl','fileName','pdfUrl','linkType','linkValue','url'])
    if(obj[k]!==undefined)row[k]=obj[k];
   rows.push(row);
  }
  for(const [k,v] of Object.entries(obj))visit(v,where+'/'+k);
 }
 visit(data,'');
 fs.writeFileSync(path.join(dir,name.replace('.html','_records.json')),JSON.stringify(rows,null,2));
 console.log(name,rows.length);
}
