from pathlib import Path
import concurrent.futures,json,urllib.request,urllib.parse,hashlib
P=Path(__file__).resolve().parent
out=P/'公开PDF';out.mkdir(exist_ok=True)
items=[('notice',139399405,'本刊稿约'),('network',67477737,'中国学习者英语二语心理词汇网络结构研究'),('cognitive',115653030,'认知控制的不同成分对二语写作表现的影响'),('dynamic',120107607,'英语二语口语动态系统的复杂机制研究——基于词汇与句法耦合发展模型'),('construction',173307726,'英语“动–宾–方位”构式加工中的频率和形义或然性效应研究')]
def fetch(it):
 k,i,title=it
 url='https://www.hssonline.cn/rc-pub/front/front-article/download/'+str(i)+'/lowqualitypdf/'+urllib.parse.quote(title+'.pdf')
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=20) as r:b=r.read()
  if not b.startswith(b'%PDF'):return {'key':k,'url':url,'status':'not_public_pdf','bytes':len(b)}
  f=out/(k+'.pdf');f.write_bytes(b)
  return {'key':k,'url':url,'status':'downloaded','bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
 except Exception as e:return {'key':k,'url':url,'status':'failed','error':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:results=list(ex.map(fetch,items))
(P/'公开PDF获取记录.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(results,ensure_ascii=True,indent=2))
