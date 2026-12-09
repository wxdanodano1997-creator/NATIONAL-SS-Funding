const fs=require('fs');
const {Document,Packer,Paragraph,TextRun,Table,TableRow,TableCell,WidthType,BorderStyle,AlignmentType,Footer,PageNumber}=require('docx');
const F={ascii:'Times New Roman',hAnsi:'Times New Roman',eastAsia:'SimSun'};
const H={ascii:'Times New Roman',hAnsi:'Times New Roman',eastAsia:'SimHei'};
function runs(t,opt={}){ // **bold** support
  return t.split(/(\*\*[^*]+\*\*)/).filter(Boolean).map(s=>s.startsWith('**')?new TextRun({text:s.slice(2,-2),bold:true,font:opt.font||F,size:opt.size||21}):new TextRun({text:s,font:opt.font||F,size:opt.size||21}));
}
const P=(t,o={})=>new Paragraph({children:runs(t,o),indent:o.noIndent?undefined:{firstLine:420},spacing:{line:360,after:o.after??0},alignment:o.align});
const T=t=>new Paragraph({children:[new TextRun({text:t,font:H,size:32})],alignment:AlignmentType.CENTER,spacing:{after:240}});
const H1=t=>new Paragraph({children:[new TextRun({text:t,font:H,size:24})],spacing:{before:240,after:120},keepNext:true});
const L=(t)=>new Paragraph({children:runs(t),indent:{left:420,hanging:0},spacing:{line:360}});
const nb={style:BorderStyle.NONE,size:0,color:'FFFFFF'}, bl={style:BorderStyle.SINGLE,size:8,color:'000000'}, th={style:BorderStyle.SINGLE,size:4,color:'000000'};
function table(head,rows,w){
  const tw=w.reduce((a,b)=>a+b,0);
  const cell=(t,i,top,bot)=>new TableCell({width:{size:w[i],type:WidthType.DXA},borders:{top:top,bottom:bot,left:nb,right:nb},margins:{top:40,bottom:40,left:80,right:80},children:[new Paragraph({children:runs(t,{size:18}),spacing:{line:280}})]});
  const trs=[new TableRow({tableHeader:true,children:head.map((h,i)=>cell(h,i,bl,th))})];
  rows.forEach((r,j)=>trs.push(new TableRow({cantSplit:true,children:r.map((c,i)=>cell(c,i,nb,j==rows.length-1?bl:nb))})));
  return new Table({width:{size:tw,type:WidthType.DXA},columnWidths:w,rows:trs});
}
const c=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const ch=[];
ch.push(T(c.title));
for(const b of c.blocks){
  if(b.h) ch.push(H1(b.h));
  if(b.p) ch.push(P(b.p));
  if(b.l) b.l.forEach(x=>ch.push(L(x)));
  if(b.t){ ch.push(table(b.t.head,b.t.rows,b.t.w)); ch.push(new Paragraph({children:[],spacing:{after:60}})); }
}
const doc=new Document({sections:[{properties:{page:{size:{width:11906,height:16838},margin:{top:1440,bottom:1440,left:1440,right:1440}}},
 footers:{default:new Footer({children:[new Paragraph({alignment:AlignmentType.CENTER,children:[new TextRun({children:[PageNumber.CURRENT],font:F,size:18})]})]})},children:ch}]});
Packer.toBuffer(doc).then(b=>fs.writeFileSync(process.argv[3],b));
