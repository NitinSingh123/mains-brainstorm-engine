import json
import sqlite3
import time
from pathlib import Path
from . import coach,retrieval

QUESTIONS=json.loads(Path(__file__).with_name('questions.json').read_text())
SCHEMA="""
pragma secure_delete=ON;
create table if not exists profile(id integer primary key autoincrement,name text unique);
create table if not exists doc(id integer primary key autoincrement,owner integer references profile on delete cascade,
 name text, data blob, pages integer, pending text);
create table if not exists passage(id integer primary key autoincrement,doc integer references doc on delete cascade,
 page integer, body text, vec text);
create table if not exists attempt(id integer primary key autoincrement,owner integer references profile on delete cascade,
 question text, answer text, review text, created integer, elapsed integer, state text,retry text,change text,outcome text);
create table if not exists draft(owner integer primary key references profile on delete cascade,payload text);
"""


def connect(path):
    db=sqlite3.connect(path,timeout=30)
    db.row_factory=sqlite3.Row
    db.execute('pragma foreign_keys=ON')
    db.execute('pragma secure_delete=ON')
    return db


def init(path):
    with connect(path) as db:
        db.executescript(SCHEMA)
        if not db.execute('select id from profile').fetchone():
            db.execute("insert into profile(name) values ('My practice')")


def required(value,limit=250):
    if not isinstance(value,str) or not value.strip() or len(value)>limit:
        raise ValueError(f'Enter text between 1 and {limit} characters.')
    return value.strip()


def response(raw):
    v={k:str(raw.get(k,'')) for k in ('Intro','Body','Conclusion')}
    required(' '.join(v.values()),12000)
    return v


def question(q):
    marks=float(q['marks'])
    if marks not in (10,12.5,15):
        raise ValueError('Unsupported question size.')
    return dict(question=required(q['question'],1500),marks=marks,maximum_words=int(q.get('maximum_words') or (150 if marks==10 else 250)),
                format=required(q['format'],30),source=str(q.get('source','Custom'))[:160])


def history(db,owner):
    items=[]
    for row in db.execute("select id,question,review,created,outcome,elapsed from attempt where owner=? and state='done' order by id desc",(owner,)):
        d=json.loads(row['review'])
        items.append(dict(id=row['id'],question=json.loads(row['question'])['question'],created=row['created'],
                          outcome=row['outcome'],elapsed=row['elapsed'],**{k:d[k] for k in ['concept','skill','cue']}))
    return items


def get_review(db,owner,i):
    row=db.execute('select * from attempt where id=? and owner=?',(i,owner)).fetchone()
    if not row:
        raise ValueError('Attempt unavailable.')
    return row,json.loads(row['review'])


def view(db,owner,i):
    row,d=get_review(db,owner,i)
    r={k:row[k] for k in ['id','state','elapsed','created','change','outcome']}
    r.update(question=json.loads(row['question']),answer=json.loads(row['answer']),retry=json.loads(row['retry'] or 'null'))
    if row['state']=='pending':
        return dict(**r,**{k:d[k] for k in ['strength','hint','critical','strategy']})
    for e in d['evidence']:
        passage=db.execute('select body from passage join doc on passage.doc=doc.id where passage.id=? and doc.owner=?',(e['id'],owner)).fetchone()
        if passage:
            e['body']=passage[0]
        else:
            e.update(name='Source removed',body='',doc=None)
    d.pop('answer',None)
    return dict(**d,**r)


def handle(db,model,op,a,blob=None):
    owner=int(a.get('owner',0))
    if op=='create':
        return dict(id=db.execute('insert into profile(name) values(?)',(required(a['name'],50),)).lastrowid)
    profiles=[dict(r) for r in db.execute('select * from profile order by id')]
    if owner not in [r['id'] for r in profiles]:
        if op!='home':
            raise ValueError('Choose an existing profile.')
        owner=profiles[0]['id']
    if op=='home':
        docs=[dict(r) for r in db.execute('select id,name,pages,pending,(select count(*) from passage where doc=d.id) parts from doc d where owner=? order by id desc',(owner,))]
        for doc in docs:
            doc['pending']=json.loads(doc['pending'])
        draft=db.execute('select payload from draft where owner=?',(owner,)).fetchone()
        pending=db.execute("select id from attempt where owner=? and state='pending'",(owner,)).fetchone()
        return dict(owner=owner,profiles=profiles,model=model.name,docs=docs,history=history(db,owner),questions=QUESTIONS,
                    pending=pending[0] if pending else None,draft=json.loads(draft[0]) if draft else None)
    if op=='reset' or op=='delete':
        db.execute('delete from attempt where owner=?',(owner,))
        db.execute('delete from draft where owner=?',(owner,))
        if op=='delete':
            db.execute('delete from profile where id=?',(owner,))
            if len(profiles)==1:
                db.execute("insert into profile(name) values ('My practice')")
        return {}
    if op=='upload':
        name=required(a['name'])
        if not name.lower().endswith('.pdf'):
            raise ValueError('Only PDF notes are supported.')
        pages=retrieval.pdf(blob)
        pending=[i for i,s in enumerate(pages,1) if len(s.strip())<30]
        doc=db.execute('insert into doc(owner,name,data,pages,pending) values(?,?,?,?,?)',(owner,name,blob,len(pages),json.dumps(pending))).lastrowid
        retrieval.index(db,doc,[(i,s) for i,s in enumerate(pages,1) if i not in pending])
        return dict(id=doc,pages=len(pages),pending=pending)
    if op in ['pdf','remove','scan','confirm']:
        doc=db.execute('select * from doc where owner=? and id=?',(owner,int(a['id']))).fetchone()
        if not doc:
            raise ValueError('Source removed.')
        if op=='pdf':
            return doc['data']
        if op=='remove':
            db.execute('delete from doc where id=?',(doc['id'],))
            return {}
        page=int(a['page'])
        pending=json.loads(doc['pending'])
        if page not in pending:
            raise ValueError('Choose a page awaiting confirmation.')
        if op=='scan':
            return dict(text=retrieval.pdf(doc['data'],page)[0])
        text=required(a['text'],25000)
        retrieval.index(db,doc['id'],[(page,text)])
        pending.remove(page)
        db.execute('update doc set pending=? where id=?',(json.dumps(pending),doc['id']))
        return {}
    if op=='search':
        items,method=retrieval.retrieve(db,owner,{'Search':required(a['text'])},model.count)
        return dict(items=items,method=method)
    if op=='generate':
        topic=required(a['topic'])
        items,_=retrieval.retrieve(db,owner,{'Topic':topic},model.count,1700)
        if not items:
            raise ValueError('No indexed material matched. Try another topic or add a PDF.')
        reply=model.ask(coach.GENERATE,dict(topic=topic,marks=int(a['marks']),passages=[i['body'] for i in items]),250)
        return dict(question=required(reply.get('question'),1500))
    if op=='draft':
        db.execute('insert or replace into draft values(?,?)',(owner,json.dumps(a['draft'])))
        return {}
    if op=='review':
        return view(db,owner,int(a['id']))
    if op=='submit':
        pending=db.execute("select id from attempt where owner=? and state='pending'",(owner,)).fetchone()
        if pending:
            return view(db,owner,pending[0])
        answer=response(a['answer'])
        q=question(a['question'])
        d=coach.evaluate(model,db,owner,q,answer,history(db,owner))
        done=d['sufficient']
        cur=db.execute('insert into attempt(owner,question,answer,review,created,elapsed,state,outcome) values(?,?,?,?,?,?,?,?)',
                       (owner,json.dumps(q),json.dumps(answer),json.dumps(d),int(time.time()),int(a['elapsed']),
                        'done' if done else 'pending','Independent' if done else None))
        db.execute('delete from draft where owner=?',(owner,))
        return view(db,owner,cur.lastrowid)
    if op in ['retry','reveal']:
        i=int(a['id'])
        row,d=get_review(db,owner,i)
        if row['state']=='done':
            return view(db,owner,i)
        retry=None
        change=''
        outcome='Revealed'
        if op=='retry':
            retry=response(a['answer'])
            success,change=coach.compare(model,json.loads(row['question']),json.loads(row['answer']),retry,d)
            outcome='After hint' if success else 'Review again'
        db.execute("update attempt set state='done',retry=?,change=?,outcome=? where id=?",
                   (json.dumps(retry),change,outcome,i))
        db.execute('delete from draft where owner=?',(owner,))
        return view(db,owner,i)
    raise ValueError('Unknown action.')
