import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath,pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';
const runtimeRequire=createRequire('C:/Users/Matthew/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/codex-loader.cjs');
const {Workbook,SpreadsheetFile}=await import(pathToFileURL(runtimeRequire.resolve('@oai/artifact-tool')).href);
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const v02=process.argv.includes('--v02');
const payload=JSON.parse(await fs.readFile(path.join(root,v02?'02_资料索引/REV01_20261125/分类材料内容_v02.json':'02_资料索引/R05A_20261125/分类材料内容.json'),'utf8'));
const out=path.join(root,v02?'03_数据/R05A_人工分类包_20261125_v02':'03_数据/R05A_人工分类包_20261125');
const evidence=path.join(root,v02?'02_资料索引/REV01_20261125':'02_资料索引/R05A_20261125');
if(v02){await buildV02();process.exit(0);}
const wb=Workbook.create();
const main=wb.worksheets.add('词对分类');
const contexts=wb.worksheets.add('上下文');
const guide=wb.worksheets.add('填写说明');
const codes=wb.worksheets.add('类别字典');
const status=['按上下文拆分','疑似非作答','待议'];
function literal(v){return typeof v==='string'&&v.startsWith('=')?"'"+v:v;}
function fillTable(sheet,headers,rows,name,widths){
  const matrix=[headers,...rows].map(r=>r.map(literal));
  sheet.getRangeByIndexes(0,0,matrix.length,headers.length).values=matrix;
  const used=sheet.getRangeByIndexes(0,0,matrix.length,headers.length);
  used.format.font={name:'Arial',size:11,color:'#17212B'};
  used.format.rowHeight=32;used.format.verticalAlignment='center';used.format.wrapText=true;
  sheet.showGridLines=false;
  sheet.getRangeByIndexes(0,0,1,headers.length).format={fill:'#243B53',font:{name:'Arial',size:11,bold:true,color:'#FFFFFF'},rowHeight:32,horizontalAlignment:'center',verticalAlignment:'center',wrapText:true};
  widths.forEach((w,i)=>{sheet.getRangeByIndexes(0,i,matrix.length,1).format.columnWidth=w;});
  sheet.freezePanes.freezeRows(1);
  sheet.tables.add(sheet.getRangeByIndexes(0,0,matrix.length,headers.length),true,name);
  return matrix;
}
console.log('write units');
fillTable(main,payload.unit_headers,payload.unit_rows,'RatingUnits',[23,8,16,15,42,15,22,40]);
main.getRange(`F2:H${payload.unit_rows.length+1}`).format.fill='#FFF8DD';
main.getRange(`F2:F${payload.unit_rows.length+1}`).dataValidation={rule:{type:'list',values:payload.code_values}};
main.getRange(`G2:G${payload.unit_rows.length+1}`).dataValidation={rule:{type:'list',values:status}};
main.freezePanes.freezeColumns(3);
for(let i=0;i<payload.unit_rows.length;i++)if(String(payload.unit_rows[i][4]).length>55)main.getRange(`A${i+2}:H${i+2}`).format.rowHeight=78;
console.log('write contexts');
fillTable(contexts,payload.context_headers,payload.context_rows,'RatingContexts',[23,23,12,36,36,36,20,24,35]);
contexts.getRange(`G2:I${payload.context_rows.length+1}`).format.fill='#FFFBEA';
contexts.getRange(`G2:G${payload.context_rows.length+1}`).dataValidation={rule:{type:'list',values:payload.code_values}};
contexts.getRange(`H2:H${payload.context_rows.length+1}`).dataValidation={rule:{type:'list',values:['疑似非作答','待议']}};
contexts.freezePanes.freezeColumns(2);
for(let i=0;i<payload.context_rows.length;i++)if(payload.context_rows[i].slice(3,6).some(s=>String(s).length>50))contexts.getRange(`A${i+2}:I${i+2}`).format.rowHeight=78;
fillTable(guide,['事项','填写要求'],payload.instructions,'RatingInstructions',[22,112]);
guide.getRange(`A2:B${payload.instructions.length+1}`).format.rowHeight=62;
const codeRows=payload.code_rows.map(r=>[r[0],r[1],r[2],r[3]==='不适用'?'无第二层分支':r[3],r[4],r[5]==='eligible'?'可用':'本研究汉语不适用']);
fillTable(codes,payload.code_headers,codeRows,'MMAFCodes',[12,18,12,20,78,28]);
codes.getRange(`A2:F${codeRows.length+1}`).format.rowHeight=54;
console.log('recalculate');wb.recalculate();
await fs.writeFile(path.join(evidence,'工作簿检查.ndjson'),(await wb.inspect({kind:'table',range:'词对分类!A1:H8',include:'values,formulas',tableMaxRows:8,tableMaxCols:8})).ndjson);
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20},summary:'formula error scan'});
await fs.writeFile(path.join(evidence,'工作簿公式错误检查.ndjson'),errors.ndjson);
console.log('export');
await fs.mkdir(out,{recursive:true});
const xlsx=await SpreadsheetFile.exportXlsx(wb);
const fileA=path.join(out,'MMAF独立分类_A_20261125.xlsx');
await xlsx.save(fileA);await fs.copyFile(fileA,path.join(out,'MMAF独立分类_B_20261125.xlsx'));
for(const [sheetName,range] of [['词对分类','A1:H12'],['上下文','A1:I10'],['填写说明','A1:B8'],['类别字典','A1:F9']]){
 console.log('render '+sheetName);
 const preview=await wb.render({sheetName,range,scale:1,format:'png'});
 await fs.writeFile(path.join(evidence,`${sheetName}_预览.png`),new Uint8Array(await preview.arrayBuffer()));
}
console.log(JSON.stringify({files:2,units:payload.unit_rows.length,contexts:payload.context_rows.length,rating_cells_filled:0}));

async function buildV02(){
 const widths=[23,8,15,14,32,44,14,20,36];
 function vw(s){return String(s).length+(String(s).match(/[\u2e80-\u9fff\uff00-\uffef]/g)||[]).length;}
 function table(wb,sh,hs,rs,n,ws,baseHeight=32){
  sh.getRangeByIndexes(0,0,rs.length+1,hs.length).values=[hs,...rs].map(r=>r.map(x=>typeof x==='string'&&x.startsWith('=')?"'"+x:x));
  const all=sh.getRangeByIndexes(0,0,rs.length+1,hs.length);all.format.font={name:'Arial',size:11,color:'#17212B'};
  all.format.rowHeight=baseHeight;all.format.verticalAlignment='center';all.format.wrapText=true;sh.showGridLines=false;
  ws.forEach((w,j)=>sh.getRangeByIndexes(0,j,rs.length+1,1).format.columnWidth=w);
  sh.getRangeByIndexes(0,0,1,hs.length).format={fill:'#243B53',font:{name:'Arial',size:11,bold:true,color:'#FFFFFF'},rowHeight:34,horizontalAlignment:'center',verticalAlignment:'center',wrapText:true};
  sh.tables.add(sh.getRangeByIndexes(0,0,rs.length+1,hs.length),true,n);sh.freezePanes.freezeRows(1);
 }
 for(const role of ['A','B']){
  console.log('build v02 '+role);
  const b=Workbook.create();const m=b.worksheets.add('词对分类');const r=b.worksheets.add('MMAF规则与示例');const g=b.worksheets.add('填写与抽样说明');
  const data=payload[role+'_rows'];
  table(b,m,payload.headers,data,'Types_'+role,widths);
  m.getRange(`G2:I${data.length+1}`).format.fill='#FFF8DD';
  m.getRange(`G2:G${data.length+1}`).dataValidation={rule:{type:'list',values:payload.codes}};
  m.getRange(`H2:H${data.length+1}`).dataValidation={rule:{type:'list',values:['需拆分','疑似非作答','待议']}};
  m.freezePanes.freezeColumns(3);
  for(let i=0;i<data.length;i++){const lines=Math.ceil(vw(data[i][5])/42);if(lines>2)m.getRange(`A${i+2}:I${i+2}`).format.rowHeight=lines*17+8;}
  table(b,r,payload.rules_headers,payload.rules,'Rules_'+role,[10,17,12,19,65,40,38,39],72);
  r.getRange('A6:H6').format.rowHeight=88;r.getRange('A10:H10').format.rowHeight=88;
  const guide=payload.instructions.map(x=>[...x]);guide.unshift(['本文件范围',role==='A'?`A编码全部${data.length}个cue–response type。`:`B仅独立编码随机抽取的${data.length}个cue–response type，约占全体20%，不需编码未列出的类型。`]);
  table(b,g,['事项','说明'],guide,'Guide_'+role,[23,112],66);
  b.recalculate();
  await fs.writeFile(path.join(evidence,`${role}_内容检查.ndjson`),(await b.inspect({kind:'table',range:'词对分类!A1:I8',include:'values,formulas',tableMaxRows:8,tableMaxCols:9})).ndjson);
  const errors=await b.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:10}});
  await fs.writeFile(path.join(evidence,`${role}_公式错误检查.ndjson`),errors.ndjson);
  console.log('export v02 '+role);
  const file=path.join(out,`MMAF_${role==='A'?'A全量type':'B随机20%'}_20261125_v02.xlsx`);
  const blob=await SpreadsheetFile.exportXlsx(b);await blob.save(file);await fs.rm(file+'.inspect.ndjson',{force:true});
  for(const [name,range] of [['词对分类','A1:I10'],['MMAF规则与示例','A1:H9'],['填写与抽样说明','A1:B8']]){
   const preview=await b.render({sheetName:name,range,scale:1,format:'png'});
   await fs.writeFile(path.join(evidence,`${role}_${name}_预览.png`),new Uint8Array(await preview.arrayBuffer()));
  }
  console.log('finished v02 '+role+' '+data.length);
 }
}
