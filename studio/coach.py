"""Freeze the diagnosis and reveal before choosing how much help to offer."""
from difflib import SequenceMatcher
import re
import time
from .retrieval import retrieve, words

SECTIONS=['Introduction','Question demands','Breadth','Reasoning and evidence','Way forward','Conclusion','Presentation']
DEMAND="""Independently interpret the question before seeing the response. Identify explicit tasks,
any necessary implicit demand, and an outline of a defensible answer. Allow alternative reasoning.
Identify one focused revision concept, not a whole subject. Return short strings in this JSON shape
{"explicit":"...","implicit":"...","outline":"...","concept":"2 to 6 words"}."""
CHECK="""Assess only what is actually written, against the task. FIRST find the most important possible omission,
misattribution, contradiction or missing link. Do not invent a gap. Accept reasoned alternatives and shorthand in outlines.
Return {"search":"short keyword query for checking that point in notes","issue":"one provisional observation or none"}."""
VERIFY="""Check the student’s actual claims against the excerpts. Look for wrong institutions, dates, reversed roles, and false inferences. Compare the opening sentence closely. The excerpts are NOT the student's answer. A missing mention is never evidence of an error. Return a JSON object with four fields. quote is an exact substring of the student response containing an error, or an empty string if none. correction is the precise replacement fact or explanation if wrong, otherwise empty. reference is the numeric passage ID supporting this correction or 0 for general knowledge. skill is attribution for a wrong name or date, causal reasoning for an invalid inference. Do not invent errors."""
DIAG="""Give the FINAL full evaluation AFTER reveal. No hinting. Do not defer corrections or ask the student to retry.
Use independent judgment and supplied notes. Start with the student's own ideas. The provisional issue may be wrong.
Never criticise solely for missing source support. Uploaded claims may be incorrect. Keep uncertain facts unverified.
Check names, dates and logic. Compare each factual claim to the evidence and the question year.
If there is a clear error, give the exact corrected fact, not just advice to check. Distinguish a personal inference from a note.
Only reference passages actually used, by their supplied numeric IDs. Do not cite an unrelated source.
Assess seven areas using short strings. Contextual intro (can answer a demand), explicit and implicit dimensions,
distinct relevant points, point-level reasoning and factual support including original ideas, way forward only where relevant,
direct conclusion and practical presentation. Evaluate only visible text. For brainstorming allow arrows and keywords,
aim flexibly for 5–6 ideas per explicit demand and 2–3 implicit. For complete answers prioritise reasoning within the word limit.
Do not demand limitations, challenges or solutions in an elucidate question unless asked.
Examples on 60–70% of points are a loose aim. No quotas, forced examples or invented flaws.
The core issue must be significant to merit a retry. If sufficient say so. Include a concrete next move only if it helps.
Give a reusable 3–8 word memory cue without disclosing the answer. Select one skill from
demand, attribution, causal reasoning, evidence, structure, application. Return JSON:
Required keys are strength, sufficient (boolean), skill, cue, gap, critical (boolean), correction, feedback,
intro, demands, breadth, reasoning, forward, conclusion, presentation, potential, references, original.
Use strings except for booleans and references (array of numeric passage IDs actually used).
Use empty strings for absent gap, correction or original insight. Potential is qualitative and only based on demonstrated recall.
Your source of student work is ONLY the answer field at the end of the input. Do not count content found only in notes.
Mention the student's specific expressions. Preserve confirmed corrections."""
RETRY="""Compare the immutable first answer and edited retry against the original feedback. Judge whether the identified gap
is now resolved. No credit for unchanged text or merely restating an error. Flag any new errors.
Return {"resolved":true,"change":"one brief explanation of what improved or what remains, referring to actual edits"}."""
GENERATE="""Write ONE original UPSC GS II question in English, answerable from the supplied study passages.
Use a clear directive, avoid facts that are uncertain, do not supply the answer. Return {"question":"..."}."""
FIELDS=['intro','demands','breadth','reasoning','forward','conclusion','presentation']


def clean(v):
    return v.strip() if isinstance(v,str) and v.strip().lower() not in ('none','n/a','null','empty string') else ''


def parse_required(obj,keys):
    if not all(clean(obj.get(k)) for k in keys):
        raise ValueError('A required review section was missing. Retry the evaluation.')
    return obj


def prior_for(history,concept,skill):
    # Only completed attempts in this profile. Require shared subject words for factual cues.
    matches=[]
    for h in history:
        if h['skill']!=skill:
            continue
        a,b=set(words(h['concept'])),set(words(concept))
        if skill!='demand' and not (a & b and len(a&b)/max(1,len(a|b))>=.25):
            continue
        matches.append(h)
    return matches[:2]


def skill_name(s):
    for key,pattern in [('attribution','attribution|institut|misident|name|date|fact'),('demand','demand|task|dimension'),('causal reasoning','caus|logic|infer|reason'),('evidence','evidence|substantiat'),('structure','structur|present')]:
        if re.search(pattern,s,re.I):
            return key
    return 'application'


CUES={'attribution':'Who did what, and when?', 'demand':'One heading per task.',
      'causal reasoning':'Could the opposite still happen?', 'evidence':'What would show this in practice?',
      'structure':'Trace the argument from start to finish.', 'application':'What changes in this specific case?'}


def mentor(d,past):
    # Do not allow mentoring to change the full feedback or expose the correction.
    if d['sufficient']:
        return dict(hint='No retry needed.',strategy='Sufficient',prior=past)
    skill=d['skill']
    location={'demand':'Compare the question’s tasks with your headings.',
              'attribution':'Recheck the name or date attached to your claim.',
              'causal reasoning':'Check the step between your evidence and the conclusion.',
              'evidence':'Check what your example actually proves.',
              'structure':'Check the order of your main points.',
              'application':'Revisit the link between your point and the question.'}.get(skill,'Check your central argument against the question.')
    if d['critical']:
        line=next((line for line in d['answer'].splitlines() if d.get('gap') and d['gap'] in line), '')
        position=(' in the opening' if line and d['answer'].strip().startswith(line.strip()) else '')
        location='A claim'+position+' needs correction. '+location
    if len(past)==2 and all(h['outcome']=='Independent' for h in past):
        return dict(hint=location,strategy='Self-check',prior=past)
    assisted=bool(past and past[0]['outcome']!='Independent')
    cue=past[0]['cue'] if assisted else d['cue']
    if not cue or len(cue.split())>12 or (set(words(d['correction']))-set(words(d['answer']))) & set(words(cue)):
        cue=''
    return dict(hint=(location+' '+cue).strip(),strategy='Saved cue' if assisted and cue else 'First check',prior=past)


def concise(question,feedback,correction):
    """Suppress unsolicited counterpoints on narrowly explanatory questions."""
    prompt=question['question']
    explain=re.search(r'\b(elucidate|explain|describe|illustrate)\b',prompt,re.I)
    balance=re.search(r'critic|assess|evaluate|examine|discuss|challenge|drawback|limit|risk|barrier|hurdle|problem|weakness|obstacle|concern|negativ|despite|difficul',prompt,re.I)
    kept=[]
    for sentence in re.split(r'(?<=[.!?]) +',feedback.strip()):
        demand=re.search(r'\b(should|must|include|discuss|add|mention|cover|consider|need|address|benefit|lacks?|missing)\b',sentence,re.I)
        if explain and not balance and demand and re.search(r'challenge|limitation|drawback|disadvantage',sentence,re.I):
            continue
        if len((' '.join(kept)+' '+sentence).split())>95:
            break
        kept.append(sentence)
    if kept:
        return ' '.join(kept)
    if correction:
        return 'Use the correction above. Keep the rest focused on the question’s stated demands.'
    return 'See the seven-part review for the assessment of your response.'


def evaluate(model,db,owner,question,answer,history):
    start=time.monotonic()
    model.usage=[]
    demand=parse_required(model.ask(DEMAND,question,340),['explicit','concept'])
    base=dict(question=question,demand=demand,answer=answer)
    check=model.ask(CHECK,base,210)
    text=' '.join(answer.values())
    queries={'Question':question['question'],'Response':text,'Gap':clean(check.get('search')) or demand['concept']}
    evidence,search=retrieve(db,owner,queries,model.count)
    notes={str(e['id']):e['body'] for e in evidence}
    # Surface individual sentences for a separate verification pass.
    lines=[]
    for i,t in notes.items():
        for line in re.split(r'\n|(?<=\.) +',t):
            hits=set(words(line)) & set(words(text))
            if hits:
                lines.append((len(hits)+3*sum(w.isnumeric() for w in hits),i,line[:400]))
    excerpts=[f'[{i}] {line}' for _,i,line in sorted(lines,reverse=True)[:14]]
    verify=model.ask(VERIFY,dict(excerpts=excerpts,question=question['question'],student=answer),300)
    confirmed=bool(clean(verify.get('quote')) and clean(verify.get('quote')) in text and clean(verify.get('correction')))
    packet=dict(notes=notes,question=question,demand=demand,provisional=check,verified_error=verify if confirmed else None,answer=answer)
    for attempt in range(2):
        try:
            result=model.ask(DIAG+(' Include every field. Correct all critical facts in correction.' if attempt else ''),packet,1450)
            parse_required(result,FIELDS+['feedback','strength','skill','potential'])
            critical=str(result.get('critical')).lower()=='true'
            correction=clean(result.get('correction'))
            if confirmed:
                correction=verify['correction']
                result['skill']=verify.get('skill') or 'attribution'
                result['gap']=verify['quote']
                critical=True
            if critical and not correction:
                raise ValueError('The model flagged a fact without a correction. Retry the evaluation.')
            break
        except ValueError:
            if attempt:
                raise
    refs=set(re.findall(r'\d+',str(result.get('references',[]))))
    if confirmed:
        refs.add(str(verify.get('reference')))
    for e in evidence:
        e['used']=str(e['id']) in refs
    d=dict(answer=text,concept=demand['concept'],skill=skill_name(result['skill']),cue=clean(result.get('cue')),
           critical=critical,correction=correction,sufficient=not critical and str(result.get('sufficient')).lower()=='true')
    if not d['cue'] or not set(words(d['cue']))-set(words(d['concept'])) or len(d['cue'].split())>10 or d['critical']:
        d['cue']=CUES[d['skill']]
    past=prior_for(history,d['concept'],d['skill'])
    coaching=mentor(d,past)
    strength=re.split(r'(?<=[.!?]) +',result['strength'])[0]
    if d['critical'] and (set(words(d['correction']))-set(words(text))) & set(words(strength)):
        strength='Your first attempt is saved.'
    return dict(**d,**coaching,feedback=concise(question,result['feedback'],correction),strength=strength,
                review=dict(zip(SECTIONS,[result[k] for k in FIELDS])),potential=result['potential'],
                original=clean(result.get('original')),gap=clean(result.get('gap')),demand=demand,
                evidence=[{k:v for k,v in e.items() if k!='body'} for e in evidence],search=search,
                queries=queries,usage=model.usage.copy(),model=model.name,seconds=round(time.monotonic()-start,1))


def compare(model,question,answer,retry,d):
    if answer==retry:
        return False,'The text is unchanged. The original feedback still applies.'
    edits=[]
    for section,old in answer.items():
        before,after=old.split(),retry[section].split()
        for tag,i,j,k,l in SequenceMatcher(None,before,after,autojunk=False).get_opcodes():
            if tag!='equal':
                edits.append((section,' '.join(before[i:j]),' '.join(after[k:l])))
    if not edits:
        return False,'Only spacing changed. The original feedback still applies.'
    if len(edits)==1 and d['skill']=='attribution' and d['critical']:
        section,old,new=edits[0]
        old,new=old.strip('.,;:()'),new.strip('.,;:()')
        if (re.fullmatch(r'[A-Z]{2,12}',old) and re.fullmatch(r'[A-Z]{2,12}',new)
                and old in d['gap'] and new not in d['gap']
                and new in re.findall(r'\b[A-Z]{2,12}\b',d['correction'].split(',')[0])
                and not re.search(r'(?i)\bnot\s+'+new+r'\b',d['correction'])):
            return True,f'In {section}, you replaced “{old}” with “{new}”. This addresses the flagged attribution.'
    data=dict(question=question,first=answer,retry=retry,actual_edits=edits,gap=d['gap'],correction=d['correction'])
    result=parse_required(model.ask(RETRY,data,300),['change'])
    # A short replacement can be described exactly without inventing extra edits.
    resolved=str(result.get('resolved')).lower()=='true'
    if len(edits)==1 and all(0<len(s)<65 for s in edits[0][1:]):
        section,old,new=edits[0]
        change=f'In {section}, you replaced “{old}” with “{new}”. '
        return resolved,change+('The review found the gap addressed.' if resolved else 'Review the original gap again.')
    return resolved,result['change']
