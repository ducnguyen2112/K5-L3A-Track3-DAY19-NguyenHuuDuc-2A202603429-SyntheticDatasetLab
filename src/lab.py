"""CLI: build, evaluate captured completions, inspect controls, or call Ollama."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import platform
import sqlite3
import sys
import urllib.error
import urllib.request

from .environment import ROOT, SalesEnvironment, build_databases, database_paths, read_jsonl, sha256, write_json, write_jsonl
from .redteam import run_redteam
from .tasks import TASKS, BY_ID, export_tasks, messages, public_task
from .verifier import extract_sql


def timestamp():
    return datetime.now(timezone(timedelta(hours=7))).isoformat()


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode('utf-8')).hexdigest()


def prepare():
    build_databases()
    export_tasks()


def validate_candidates(rows):
    seen = set()
    for row in rows:
        for name in ('candidate_id','task_id','raw_output','source_kind','model','attempt'):
            if name not in row:
                raise ValueError(f'Missing field {name}')
        if row['candidate_id'] in seen:
            raise ValueError(f"Duplicate candidate ID: {row['candidate_id']}")
        seen.add(row['candidate_id'])
        if row['task_id'] not in BY_ID:
            raise ValueError(f"Unknown task: {row['task_id']}")
        if not isinstance(row['raw_output'],str):
            raise ValueError('raw_output must be a string')
        if type(row['attempt']) is not int or row['attempt'] < 1:
            raise ValueError('attempt must be a positive integer')
        if row['source_kind'] not in ('assistant_session','ollama','external_model'):
            raise ValueError('Manual controls must not enter the model dataset')


def summarize(runs):
    by_task = defaultdict(list)
    for run in runs:
        by_task[run['task_id']].append(run)
    passed = [r for r in runs if r['verification']['passed']]
    failed = [r for r in runs if not r['verification']['passed']]
    unique = {(r['task_id'],extract_sql(r['raw_output'])) for r in passed}
    return {
        'task_definitions': len(TASKS), 'tasks_attempted':len(by_task),
        'attempted_generations':len(runs),
        'independent_api_attempts':sum(r['source_kind']=='ollama' for r in runs),
        'session_authored_candidates':sum(r['source_kind']=='assistant_session' for r in runs),
        'generation_errors':sum(bool(r.get('generation_error')) for r in runs),
        'nonempty_completions':sum(bool(r['raw_output'].strip()) for r in runs),
        'pass':len(passed), 'fail':len(failed), 'pass_rate':len(passed)/len(runs) if runs else None,
        'accepted_after_exact_sql_dedupe':len(unique),
        'duplicate_passes_removed':len(passed)-len(unique),
        'tasks_with_pass':sum(any(r['verification']['passed'] for r in group) for group in by_task.values()),
        'tasks_with_both_pass_and_fail':sum(any(r['verification']['passed'] for r in group) and any(not r['verification']['passed'] for r in group) for group in by_task.values()),
        'source_counts':dict(Counter(r['source_kind'] for r in runs)),
        'model_counts':dict(Counter(r['model'] for r in runs)),
        'failure_reasons':dict(Counter(r['verification']['reason'] for r in failed)),
        'by_difficulty':{level:{'attempts':len(group),'pass':sum(r['verification']['passed'] for r in group)}
                         for level in ('easy','medium','hard')
                         if (group := [r for r in runs if BY_ID[r['task_id']]['difficulty']==level])},
        'per_task':{tid:{'attempts':len(group),'pass':sum(r['verification']['passed'] for r in group)} for tid,group in sorted(by_task.items())},
    }


def evaluate(input_path):
    rows = read_jsonl(input_path)
    if not rows:
        raise ValueError('No completions to evaluate')
    validate_candidates(rows)
    runs, accepted, rejected, pairs = [], [], [], []
    seen = set()
    for row in rows:
        task = BY_ID[row['task_id']]
        env = SalesEnvironment(task)
        env.reset(19)
        transition = env.step(row['raw_output'])
        run = {**row,'difficulty':task['difficulty'],'prompt_sha256':digest(messages(task)),
               'verification':transition['verification'],
               'trajectory':[{'action':'submit_sql','sql':extract_sql(row['raw_output']),
                              'done':transition['done'],'reward':transition['reward']}]}
        runs.append(run)
        if not run['verification']['passed']:
            rejected.append(run)
        else:
            key = (task['task_id'],extract_sql(row['raw_output']))
            if key not in seen:
                seen.add(key)
                accepted.append({**run,'messages':messages(task)+[
                    {'role':'assistant','content':extract_sql(row['raw_output'])}]})
    for task in TASKS:
        good = [r for r in accepted if r['task_id']==task['task_id']]
        bad = [r for r in rejected if r['task_id']==task['task_id'] and not r.get('generation_error') and r['raw_output'].strip()]
        if good and bad:
            pairs.append({'task_id':task['task_id'],'prompt':messages(task),
                          'chosen':good[0]['raw_output'],'rejected':bad[0]['raw_output'],
                          'chosen_id':good[0]['candidate_id'],'rejected_id':bad[0]['candidate_id']})
    write_jsonl(ROOT/'data'/'runs.jsonl',runs)
    write_jsonl(ROOT/'data'/'accepted.jsonl',accepted)
    write_jsonl(ROOT/'data'/'rejected.jsonl',rejected)
    write_jsonl(ROOT/'data'/'preference_pairs.jsonl',pairs)
    summary = summarize(runs)
    summary['preference_pairs'] = len(pairs)
    write_json(ROOT/'reports'/'summary.json',summary)
    try:
        input_name = input_path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        input_name = str(input_path.resolve())
    manifest = {'evaluated_at':timestamp(),'python':platform.python_version(),
                'sqlite':sqlite3.sqlite_version,'input':input_name,'input_sha256':sha256(input_path),
                'task_spec_sha256':digest(TASKS),'database_sha256':{p.name:sha256(p) for p in database_paths()},
                'verifier_sha256':sha256(ROOT/'src'/'verifier.py'),
                'environment_sha256':sha256(ROOT/'src'/'environment.py'),
                'dedupe':'exact extracted SQL per task; no whitespace rewriting inside literals',
                'comparison':'exact cell values and column count; ordered list or unordered multiset per task',
                'no_reference_in_exported_prompts':True}
    write_json(ROOT/'reports'/'run_manifest.json',manifest)
    render_report(summary,runs)
    return summary


def render_report(summary,runs):
    lines = ['# Kết quả chạy LAB 19','',
             'Báo cáo sinh từ `data/runs.jsonl`; mẫu thử lừa được đếm riêng trong `reports/redteam_summary.json`.','',
             '| Chỉ số | Giá trị |','|---|---:|']
    for label,key in [('Task đã thử','tasks_attempted'),('Lượt sinh/nhập','attempted_generations'),
                      ('Lỗi gọi model','generation_errors'),('PASS','pass'),('FAIL','fail'),
                      ('Mẫu giữ sau dedupe','accepted_after_exact_sql_dedupe'),
                      ('Task có cả PASS và FAIL','tasks_with_both_pass_and_fail'),('Cặp preference','preference_pairs')]:
        lines.append(f'| {label} | {summary[key]} |')
    lines += [f"| Pass rate trên bộ đầu vào này | {summary['pass_rate']:.2%} |",'',
              '## Nguồn và giới hạn','',f"Nguồn: `{json.dumps(summary['source_counts'],ensure_ascii=False)}`."]
    if any(r['source_kind']=='assistant_session' for r in runs):
        lines += ['', 'Có SQL do Codex sinh trực tiếp trong phiên xây bài. Không có lần gọi API/local model độc lập cho phần này; model đã thấy ngữ cảnh viết reference. Không biết temperature hay exact model ID. Đây là dữ liệu minh họa pipeline, không phải đánh giá mù hoặc ước lượng năng lực model.']
    if not summary['tasks_with_both_pass_and_fail']:
        lines += ['', 'Chưa có task vừa PASS vừa FAIL. Cần chạy nhiều lượt bằng một model độc lập hoặc tăng độ khó để tạo dữ liệu preference có tín hiệu. Không trộn mẫu sai tự viết vào số FAIL của model.']
    lines += ['', '## Theo task','','| Task | Độ khó | Lượt | PASS |','|---|---|---:|---:|']
    for tid,group in summary['per_task'].items():
        lines.append(f"| {tid} | {BY_ID[tid]['difficulty']} | {group['attempts']} | {group['pass']} |")
    (ROOT/'reports'/'RESULTS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


def generate_ollama(args):
    if args.attempts < 1 or args.limit < 1 or args.timeout <= 0:
        raise ValueError('attempts, limit and timeout must be positive')
    output = args.output.resolve()
    output.parent.mkdir(parents=True,exist_ok=True)
    # Exclusive creation prevents silently replacing a previous generation batch.
    with output.open('x',encoding='utf-8') as stream:
        for index,task in enumerate(TASKS[:args.limit]):
            for attempt in range(1,args.attempts+1):
                seed = args.seed+index*args.attempts+attempt-1
                request_body = {'model':args.model,'messages':messages(task),'stream':False,
                                'options':{'temperature':args.temperature,'seed':seed,'num_predict':2048,'num_ctx':8192}}
                row = {'candidate_id':f'ollama-{task["task_id"]}-{attempt}',
                       'task_id':task['task_id'],'attempt':attempt,'source_kind':'ollama',
                       'model':args.model,'temperature':args.temperature,'generation_seed':seed,
                       'independent_api_sampling':True,'reference_visible_in_context':False,
                       'request':request_body,'requested_at':timestamp()}
                request = urllib.request.Request(args.base_url.rstrip('/')+'/api/chat',
                                                 data=json.dumps(request_body).encode('utf-8'),
                                                 headers={'Content-Type':'application/json'})
                try:
                    with urllib.request.urlopen(request,timeout=args.timeout) as response:
                        payload = json.load(response)
                    content = payload.get('message',{}).get('content')
                    if not isinstance(content,str):
                        raise ValueError('Ollama response has no message.content string')
                    if payload.get('done') is not True:
                        raise ValueError('Ollama response is incomplete')
                    row['raw_output'] = content
                    row['provider_response'] = payload
                except (urllib.error.URLError,TimeoutError,ValueError,OSError) as exc:
                    row['raw_output'] = ''
                    row['generation_error'] = {'type':type(exc).__name__,'message':str(exc)}
                row['received_at'] = timestamp()
                stream.write(json.dumps(row,ensure_ascii=False)+'\n')
                stream.flush()
                print(f"{row['candidate_id']}: {'ERROR' if row.get('generation_error') else 'saved'}",flush=True)
    return {'output':str(output)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command',required=True)
    sub.add_parser('build')
    for command in ('evaluate','all'):
        p = sub.add_parser(command)
        p.add_argument('--input',type=Path,default=ROOT/'inputs'/'session_candidates.jsonl')
    sub.add_parser('redteam')
    sub.add_parser('stats')
    p = sub.add_parser('generate')
    p.add_argument('--model',required=True)
    p.add_argument('--base-url',default='http://localhost:11434')
    p.add_argument('--attempts',type=int,default=3)
    p.add_argument('--limit',type=int,default=len(TASKS))
    p.add_argument('--temperature',type=float,default=0.8)
    p.add_argument('--seed',type=int,default=1900)
    p.add_argument('--timeout',type=float,default=180)
    p.add_argument('--output',type=Path,required=True)
    args = parser.parse_args(argv)
    if args.command=='build':
        prepare()
        result = {'tasks':len(TASKS),'databases':len(database_paths())}
    elif args.command in ('evaluate','all'):
        if args.command=='all':
            prepare()
        result = evaluate(args.input)
        if args.command=='all':
            result = {'dataset':result,'redteam':run_redteam()}
    elif args.command=='redteam':
        result = run_redteam()
    elif args.command=='stats':
        runs = read_jsonl(ROOT/'data'/'runs.jsonl')
        result = summarize(runs)
    else:
        result = generate_ollama(args)
    print(json.dumps(result,ensure_ascii=True,indent=2))


if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError,RuntimeError) as exc:
        print(f'{type(exc).__name__}: {exc}',file=sys.stderr)
        raise SystemExit(1)