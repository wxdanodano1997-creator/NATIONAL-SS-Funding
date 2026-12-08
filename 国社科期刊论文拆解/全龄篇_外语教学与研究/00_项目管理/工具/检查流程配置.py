"""Check local workflow links and task dependencies using the standard library.

The skill header has exactly two plain scalar fields. Its check here is limited
to that format and is not a replacement for a general YAML parser.
"""
from pathlib import Path
import csv
import json
import re
from datetime import datetime

P=Path(__file__).resolve().parents[2]
skill=P/'.agents/skills/lifespan-paper-workflow'
text=(skill/'SKILL.md').read_text(encoding='utf-8')
match=re.match(r'^---\n(.*?)\n---\n',text,re.S)
assert match,'Skill frontmatter missing'
header={}
for line in match[1].splitlines():
    key,sep,value=line.partition(':')
    assert sep and key in {'name','description'} and key not in header
    assert value.strip() and ':' not in value and not value.strip().startswith(('[','{','>','|','&','*'))
    header[key]=value.strip()
assert set(header)=={'name','description'}
assert re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',header['name'])
assert len(header['name'])<=64 and header['name']==skill.name
assert len(header['description'])<=1024
assert not any(c in header['description'] for c in '<>')

bad_links=[];link_count=0
for file in P.rglob('*.md'):
    for target in re.findall(r'\]\(([^)]+)\)',file.read_text(encoding='utf-8')):
        if re.match(r'^[a-zA-Z]+://',target) or target.startswith('#'):continue
        target=target.split('#')[0]
        link_count+=1
        if not (file.parent/target).is_file():bad_links.append({'file':str(file.relative_to(P)),'target':target})

with (P/'00_项目管理/执行队列.csv').open(encoding='utf-8-sig',newline='') as f:
    rows=list(csv.DictReader(f))
tasks={r['run_id']:r for r in rows}
assert len(tasks)==len(rows),'Duplicate run IDs'
deps={k:[x for x in r['prerequisites'].split(';') if x] for k,r in tasks.items()}
assert all(x in tasks for xs in deps.values() for x in xs),'Missing prerequisite'
visiting=set();visited=set()
def visit(k):
    assert k not in visiting,'Dependency cycle'
    if k in visited:return
    visiting.add(k)
    for d in deps[k]:visit(d)
    visiting.remove(k);visited.add(k)
for k in tasks:visit(k)
for r in rows:
    assert all(r[k].strip() for k in ['work','scope','deliverables','acceptance','user_review_focus'])
state=json.loads((P/'00_项目管理/run_state.json').read_text(encoding='utf-8'))
done={k for k,r in tasks.items() if r['status']=='已完成'}
assert set(state['completed_runs'])==done,'State and queue disagree'
assert state['next_run'] in tasks
assert all(x in done for x in deps[state['next_run']]),'Next run prerequisites not complete'
assert not bad_links,bad_links
pending_inputs=[r for r in state.get('required_inputs',[]) if r.get('for_run')==state['next_run'] and r.get('status')=='pending']
report={'checked_at':datetime.now().astimezone().isoformat(),'task_count':len(rows),
        'dependency_graph_acyclic':True,'next_run':state['next_run'],'next_run_ready':not bool(pending_inputs),
        'task_prerequisites_complete':True,'pending_required_inputs':pending_inputs,
        'all_tasks_have_scope_deliverables_acceptance':True,'checked_local_links':link_count,
        'broken_links':bad_links,'skill_header_name_and_plain_fields_passed':True,
        'validation_limit':'Official skill-creator validator requires unavailable PyYAML. Local checks cover this two-field scalar header, resources, queue and state, not general YAML or future behavior.'}
out=P/'00_项目管理/流程检查.json'
out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=True,indent=2))
