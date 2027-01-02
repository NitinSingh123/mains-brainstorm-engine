"""Private passage index. Evidence never depends on successful concept extraction."""
import collections
import json
import math
import re
import subprocess
from pathlib import Path

READER = Path(__file__).resolve().parents[1] / 'students/anviksha/reader'
STOP = set("who this are that should with why how could their what have has and from would into make between can when such only the for does these they which also discuss examine explain assess your answer group".split())


def words(s):
    return [w for w in re.findall(r'[a-z0-9]+', s.lower().replace('shgs', 'shg'))
            if len(w) > 2 and w not in STOP]


def pdf(data, page=None):
    if not data.startswith(b'%PDF-'):
        raise ValueError('Please choose a PDF file.')
    try:
        command = ['scan', str(page)] if page else ['pdf']
        content = subprocess.run([READER, *command], input=data, capture_output=True, timeout=80, check=True)
        pages = json.loads(content.stdout)
    except (subprocess.SubprocessError, ValueError):
        raise ValueError('Could not read that page or PDF. Use an unlocked PDF of at most 600 pages.')
    if sum(map(len, pages)) > 3000000:
        raise ValueError('Please split this document into smaller PDFs.')
    return pages


def chunks(text):
    # Retain page boundaries. Prefer line breaks over splitting a numbered point.
    out = ''
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.isdigit() and len(line)<4:
            continue
        if out and (len(out)+len(line)>850 or (len(out)>350 and line.isupper())):
            yield out
            out = ''
        while len(line)>850:
            n = line.rfind(' ', 0, 850)
            if n < 250:
                n = 850
            yield line[:n]
            line = line[n:].lstrip()
        out = (out+'\n'+line).strip()
    if out:
        yield out


def vectors(texts):
    if not texts:
        return []
    raw = ''.join(' '.join(words(t))+'\n' for t in texts)
    try:
        return json.loads(subprocess.run([READER,'vectors'], input=raw.encode(), capture_output=True,
                                         timeout=60, check=True).stdout)
    except (ValueError, subprocess.SubprocessError):
        return [[] for _ in texts]


def index(db, doc, pages):
    parts = [(page,part) for page,text in pages for part in chunks(text)]
    vecs = vectors([s for _,s in parts])
    db.executemany('insert into passage(doc,page,body,vec) values(?,?,?,?)',
                   [(doc,n,s,json.dumps(v)) for (n,s),v in zip(parts,vecs,strict=True)])


def retrieve(db, profile, queries, count, budget=3000):
    rows = db.execute('select p.id,p.doc,p.page,p.body,p.vec,d.name from passage p join doc d on d.id=p.doc where d.owner=? order by p.id',(profile,)).fetchall()
    if not rows:
        return [], 'No indexed notes'
    bags = [collections.Counter(words(r['body'])) for r in rows]
    sizes = [sum(b.values()) for b in bags]
    avg = max(1,sum(sizes)/len(rows))
    df = collections.Counter(w for b in bags for w in b)
    vecs = [json.loads(r['vec']) for r in rows]
    order = {}
    semantic = False
    for (path,query),v in zip(queries.items(), vectors(queries.values())):
        seq = words(query)
        terms = set(seq)
        pairs = set(zip(seq,seq[1:]))
        scores = collections.Counter()
        for i,bag in enumerate(bags):
            bm = sum(math.log((len(rows)+1)/(df[w]+.5))*bag[w]*2.2 /
                     (bag[w]+1.2*(.25+.75*sizes[i]/avg)) for w in terms.intersection(bag))
            if bm:
                body=words(rows[i]['body'])
                bm+=4*len(pairs.intersection(zip(body,body[1:])))
            sim = sum(x*y for x,y in zip(v,vecs[i]))
            if bm:
                scores[i] = [bm,sim]
            elif sim>.52:
                scores[i] = [0,sim]
            semantic |= sim>0
        fused = collections.Counter()
        for j in (0,1):
            ranking = sorted((i for i in scores if scores[i][j]>0), key=lambda i:-scores[i][j])
            for rank,i in enumerate(ranking,1):
                fused[i] += 1/(10+rank)
        order[path] = [i for i,_ in fused.most_common()]
    selected = {}
    for rank in range(max(map(len,order.values()),default=0)):
        for path,ids in order.items():
            if rank>=len(ids):
                continue
            i = ids[rank]
            if i in selected:
                if rank<5:
                    selected[i]['paths'].append(path)
                continue
            r=rows[i]
            cost=count('['+str(r['id'])+'] '+r['body']+'\n')
            if cost <= budget:
                selected[i] = {**{k:r[k] for k in ('id','doc','page','name','body')},'paths':[path],'tokens':cost}
                budget-=cost
        if budget<25:
            break
    return list(selected.values()), 'Hybrid' if semantic else 'Keyword'
