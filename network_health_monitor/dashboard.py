"""Local multi-service monitor with SQLite history and a static HTML dashboard."""
import argparse
import html
import json
import re
import sqlite3
import time
from pathlib import Path
from urllib.parse import urlsplit
from .monitor import check, summarize

MAX_SERVICES=20
MAX_HISTORY=1000

def config(data):
    if not isinstance(data,list) or not 1<=len(data)<=MAX_SERVICES:
        raise ValueError('Provide a list of 1 to 20 authorized services')
    result={}
    for entry in data:
        if not isinstance(entry,dict): raise ValueError('Invalid service')
        name,url=entry.get('name'),entry.get('url')
        if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 _.-]{0,59}',name):
            raise ValueError('Use a short service label')
        if name in result: raise ValueError('Duplicate service label')
        if not isinstance(url,str): raise ValueError('Expected URL')
        p=urlsplit(url)
        if p.scheme not in ('http','https') or not p.hostname or p.username is not None or p.password is not None or p.query or p.fragment:
            raise ValueError('Use HTTP(S) URLs without credentials, queries or fragments')
        _=p.port
        result[name]=url
    return result

def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS samples (id INTEGER PRIMARY KEY, service TEXT NOT NULL, timestamp TEXT NOT NULL, status INTEGER, healthy INTEGER NOT NULL, latency_ms REAL NOT NULL, error TEXT)')
    db.execute('CREATE INDEX IF NOT EXISTS samples_service_id ON samples(service,id)')
    db.commit()

def record(db,name,sample,limit=MAX_HISTORY):
    with db:
        db.execute('INSERT INTO samples(service,timestamp,status,healthy,latency_ms,error) VALUES (?,?,?,?,?,?)',
                   (name,sample['timestamp'],sample['status'],int(sample['healthy']),sample['latency_ms'],sample['error']))
        db.execute('DELETE FROM samples WHERE service=? AND id NOT IN (SELECT id FROM samples WHERE service=? ORDER BY id DESC LIMIT ?)',(name,name,limit))

def history(db,name,limit=60):
    rows=db.execute('SELECT timestamp,status,healthy,latency_ms,error FROM samples WHERE service=? ORDER BY id DESC LIMIT ?',(name,limit)).fetchall()
    return [dict(zip(('timestamp','status','healthy','latency_ms','error'),r)) for r in reversed(rows)]

def incidents(samples):
    # Runs of failed observations; not proof of continuous outage.
    result=[]
    for s in samples:
        if not s['healthy']:
            if result and result[-1]['recovered'] is None:
                result[-1]['failed_checks']+=1
                result[-1]['last_failure']=s['timestamp']
            else:
                result.append({'first_failure':s['timestamp'],'last_failure':s['timestamp'],'failed_checks':1,'recovered':None})
        elif result and result[-1]['recovered'] is None:
            result[-1]['recovered']=s['timestamp']
    return result

def render(db,names,refresh=30):
    esc=lambda x:html.escape(str(x),quote=True)
    sections=[]
    for name in names:
        rows=history(db,name)
        stats=summarize(rows)
        state='Unknown' if not rows else 'Healthy' if rows[-1]['healthy'] else 'Check failed'
        pct='—' if stats['success_rate'] is None else f"{100*stats['success_rate']:.1f}%"
        median='—' if stats['median_success_ms'] is None else f"{stats['median_success_ms']} ms"
        dots=''.join('<span class="dot '+('good' if s['healthy'] else 'bad')+'" title="'+esc(s['timestamp'])+' '+esc(s['status'])+'" aria-hidden="true"></span>' for s in rows)
        recent=incidents(rows)
        body=''.join('<tr><td>'+esc(i['first_failure'])+'</td><td>'+esc(i['failed_checks'])+'</td><td>'+esc(i['recovered'] or 'Not yet recovered')+'</td></tr>' for i in recent[-5:])
        sections.append(f'<section><h2>{esc(name)}</h2><p class="state">{state}</p><dl><div><dt>Successful checks</dt><dd>{pct}</dd></div><div><dt>Median success latency</dt><dd>{median}</dd></div><div><dt>Samples</dt><dd>{len(rows)}</dd></div></dl><div class="timeline" aria-hidden="true">{dots}</div><p>Latest 60 observations; failed-check groups below.</p><table><thead><tr><th>First failure (UTC)</th><th>Failed checks</th><th>Recovery observation</th></tr></thead><tbody>{body or "<tr><td colspan=3>No observed failure groups</td></tr>"}</tbody></table></section>')
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="refresh" content="'+str(int(refresh))+'"><title>Network Health Monitor</title><style>body{font:16px/1.5 system-ui,sans-serif;background:#f4f6fa;color:#17233a;margin:0}main{max-width:70rem;margin:auto;padding:2rem 1rem}section{background:white;border:1px solid #d6deea;border-radius:12px;padding:1.5rem;margin:1rem 0}h1,h2{line-height:1.2}.state{font-weight:700}dl{display:flex;flex-wrap:wrap;gap:2rem}dt{font-size:.85rem;color:#475569}dd{font-size:1.5rem;font-weight:bold;margin:0}.timeline{display:flex;flex-wrap:wrap;gap:3px}.dot{width:9px;height:20px;border-radius:2px}.good{background:#187b50}.bad{background:#b91c1c}table{width:100%;border-collapse:collapse;overflow-wrap:anywhere}td,th{text-align:left;padding:.5rem;border-bottom:1px solid #d6deea}th{font-size:.85rem}</style></head><body><main><h1>Network Health Monitor</h1><p>Local service observations · successful HTTP HEAD checks, not continuous uptime or application correctness.</p>'+''.join(sections)+'</main></body></html>'

def write_report(path,content):
    # Output path is controlled by the local operator; keep it private.
    temp=path.with_name(path.name+'.tmp')
    temp.write_text(content,encoding='utf-8')
    temp.replace(path)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('config',type=Path)
    p.add_argument('--db',type=Path,default=Path('health.sqlite3'))
    p.add_argument('--output',type=Path,default=Path('dashboard.html'))
    p.add_argument('--rounds',type=int,default=1)
    p.add_argument('--interval',type=int,default=60)
    p.add_argument('--timeout',type=float,default=5)
    a=p.parse_args()
    if not 1<=a.rounds<=1000 or not 10<=a.interval<=3600 or not 0<a.timeout<=60:
        p.error('rounds 1..1000, interval 10..3600 seconds, timeout 0..60 seconds')
    try:
        targets=config(json.loads(a.config.read_text(encoding='utf-8')))
        if len({a.config.resolve(),a.db.resolve(),a.output.resolve(),a.output.with_name(a.output.name+'.tmp').resolve()})!=4:
            raise ValueError('Config, database and report paths must be distinct')
        with sqlite3.connect(a.db) as db:
            initialize(db)
            for i in range(a.rounds):
                for name,url in targets.items():
                    record(db,name,check(url,a.timeout))
                write_report(a.output,render(db,targets,min(a.interval,60)))
                if i+1<a.rounds: time.sleep(a.interval)
    except (OSError,ValueError,sqlite3.Error) as exc:
        p.exit(2,f'Unable to produce report: {exc}\n')
    return 0

if __name__=='__main__': raise SystemExit(main())
