from pathlib import Path
import hashlib
import importlib.util
import json
import sys
from datetime import datetime

PROJECT=Path(__file__).resolve().parents[2]
materials=PROJECT.parent
manifest=json.loads((PROJECT/'02_资料索引/来源清单.json').read_text(encoding='utf-8'))
changed=[];missing=[]
for s in manifest['sources']:
    p=materials/s['relative_to_materials_root']
    if not p.is_file():missing.append(s['source_id']);continue
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    if h.hexdigest()!=s['sha256']:changed.append(s['source_id'])
config=json.loads((PROJECT/'04_分析/config/analysis_plan.json').read_text(encoding='utf-8'))
n=sum(config['sample_baseline']['groups'].values())
slots=n*len(config['languages'])*config['cues_per_language']*config['responses_per_cue']
arithmetic_ok=(n==config['sample_baseline']['n'] and slots==config['expected_response_slots'])
required=['README.md','AGENTS.md','00_项目管理/研究状态.md','00_项目管理/决策记录.csv',
          '00_项目管理/待办与问题.csv','01_研究设计/当前研究方案.md','03_数据/数据约定.md',
          '04_分析/运行环境.json','06_论文写作/写作提纲.md','07_投稿与排版/要求核对清单.md']
missing_setup=[p for p in required if not (PROJECT/p).is_file()]
deps={p:importlib.util.find_spec(p) is not None for p in ['openpyxl','pandas','numpy','scipy','networkx','statsmodels','matplotlib','docx','pypdfium2']}
ok=not (changed or missing or missing_setup) and arithmetic_ok
report={'checked_at':datetime.now().astimezone().isoformat(),'scope':'setup_and_source_fingerprints_only',
        'setup_integrity_passed':ok,'source_count':len(manifest['sources']),
        'source_ids_missing':missing,'source_ids_changed':changed,'setup_files_missing':missing_setup,
        'baseline_config_arithmetic_ok':arithmetic_ok,'baseline_n':n,'theoretical_response_slots':slots,
        'baseline_values_independently_reaudited':False,'packages':deps,
        'scientific_environment_complete':all(deps[x] for x in ['scipy','networkx','statsmodels','matplotlib']),
        'note':'Integrity checks do not constitute data or method validation. Model implementation remains undecided.'}
out=PROJECT/'04_分析/logs/初始化检查.json'
out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+chr(10),encoding='utf-8')
print(json.dumps(report,ensure_ascii=True,indent=2))
sys.exit(0 if ok else 1)
