from pathlib import Path
import concurrent.futures
import hashlib
import json
import urllib.request
from html.parser import HTMLParser

BASE=Path(__file__).resolve().parent
OUT=BASE/'原始网页';OUT.mkdir(exist_ok=True)
class Text(HTMLParser):
    def __init__(self):super().__init__();self.skip=0;self.parts=[];self.links=[]
    def handle_starttag(self,t,a):
        if t in ('script','style'):self.skip+=1
        if t=='a':
            h=dict(a).get('href')
            if h:self.links.append(h)
        if t in ('p','div','h1','h2','h3','section','li','tr','br'):self.parts.append('\n')
    def handle_endtag(self,t):
        if t in ('script','style'):self.skip=max(0,self.skip-1)
    def handle_data(self,d):
        if not self.skip and d.strip():self.parts.append(d.strip()+' ')

urls={
 'home':'https://www.hssonline.cn/WJYY/zh/home/',
 'issue_2025_4':'https://wjyy.publish.founderss.cn/zh/issue/2025/4/',
 'issue_2026_1':'https://wjyy.publish.founderss.cn/zh/issue/2026/1/',
 'issue_2026_5':'https://wjyy.publish.founderss.cn/zh/issue/2026/5/',
 'notice_2025_6':'https://www.hssonline.cn/zh/article/139399405/',
 'network_2024':'https://wjyy.publish.founderss.cn/zh/article/67477737/?viewType=HTML',
 'cognitive_2025':'https://www.hssonline.cn/zh/article/doi/10.19923/j.cnki.fltr.2025.03.005/',
 'dynamic_2025':'https://wjyy.publish.founderss.cn/zh/article/doi/10.19923/j.cnki.fltr.2025.04.007/',
 'construction_2026':'https://wjyy.publish.founderss.cn/zh/article/doi/10.19923/j.cnki.fltr.2026.05.009/',
}
def fetch(item):
    k,u=item
    try:
        req=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req,timeout=18) as r:
            raw=r.read();final=r.url
        (OUT/(k+'.html')).write_bytes(raw)
        parser=Text();parser.feed(raw.decode('utf-8',errors='replace'))
        lines=[x.strip() for x in ''.join(parser.parts).splitlines() if x.strip()]
        (OUT/(k+'.txt')).write_text('\n'.join(lines),encoding='utf-8')
        (OUT/(k+'_links.json')).write_text(json.dumps(parser.links,ensure_ascii=False,indent=2),encoding='utf-8')
        return {'key':k,'url':u,'final_url':final,'status':'downloaded','bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'text_chars':sum(map(len,lines))}
    except Exception as e:return {'key':k,'url':u,'status':'failed','error':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
    records=list(ex.map(fetch,urls.items()))
(BASE/'获取记录.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(records,ensure_ascii=True,indent=2))
