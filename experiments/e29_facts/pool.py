"""Construct an offline pool of short English definitions, with article-level provenance."""
from pathlib import Path
from collections import defaultdict,Counter
import gzip,csv,hashlib,json,os,re,sys
from wirevm import corpus,reading
root=Path(__file__).resolve().parent
base=Path(os.environ.get('WIREVM_DATA','../external-data/wirevm'))
work=base/'e29'
work.mkdir(exist_ok=True)
sys.path.insert(0,str(root.parent/'e20_generalize'))
from prepare_mix import norm,blocked
# Labels are approximate editorial groupings for dataset selection only.
groups={
'places':'capital continent country state province island ocean sea mountain desert lake river region territory peninsula valley bay forest park city town coastal district canal port railway airport archipelago national',
'culture':'painting painter dance novel book music instrument musical singer song composer band rock opera theatre art artist museum poem poetry literature writer film movie television series comedy drama animation cartoon actor festival character guitar sculpture cinema album author orchestra style',
'nature':'animal bird fish dog cat mammal tree plant flower insect reptile frog dinosaur snake butterfly shark lizard parrot whale bear rat spider species genus extinct living fruit grass vegetable tropical organism forest marine seed leaf leaves beetle amphibian turtle bat horse monkey eagle plant genus',
'sports':'sport sports team football soccer baseball player game basketball tennis club hockey cricket racing competition tournament played chess card league rugby skating olympic swimming athletics boxing stadium match',
'food':'food drink cooking bread meat cheese cake dish meal soup rice wine milk sauce tea eating beer sweet chocolate sugar coffee vegetables spice dessert restaurant pasta pizza sandwich',
'science':'science mathematics math physics chemistry energy planet star space chemical element molecule biology scientific temperature light atoms force equation mathematical speed electric electricity gas liquid water solid earth theory universe particles mass oxygen weather material planet object unit measure shape process distance',
'technology':'computer software internet technology programming network machine device electronic engine tool transport vehicle car aircraft machine ship train road plane building bridge structure construction material machines tools equipment computers electricity radio video camera phone data communication',
'society':'education university school college government religion religious politics war history ruler king leader empire organization organisation political community company society law business money people person country language languages word words tradition world event social belief culture holiday church economics trade word term language calendar public city party rights',
}
# Exclude leads needing disambiguation, dated lists, and sensitive or operational material.
exclude=re.compile(r'\b(?:chemical compound|therapy|therapies|psychotherapy|acid|chlorate|nitrate|sulfate|chloride|oxides?|sulfide|peroxide|may refer|can refer|refers to|disambiguation|list of|name of|municipality|commune|comune|village|canton|currently|today|former|now|death|dead|killed|violence|porn\w*|sexual\w*|sex|suicide|kill\w*|weapon\w*|gun\w*|explosi\w*|rifle\w*|pistol\w*|military|missile\w*|bomb\w*|ammunition|drugs?|disease\w*|virus\w*|disorder\w*|cancer|symptom\w*|treatment|illness|medical|medicine|bacteri\w*|pathogen\w*|poison\w*|toxic|vaccine\w*|surgery|infection\w*|drug\w*|patients?|pain|health|blood|body|combat|battle|war)\b',re.I)
def domain(text):
    # Prefer the earliest category noun in the predicate.
    for term in norm(text).split():
        for label,terms in groups.items():
            if term in terms.split():return label
    return 'other'

def digest(text):return hashlib.sha256(text.encode()).hexdigest()
def prompts(subject,verb):
    return [f'What {verb} {subject}?',f'Tell me about {subject}.',
            f'I am curious about {subject}.',f'Could you describe {subject}?',
            f'I was reading about {subject}.',f'What {verb} '+('they?' if verb in ('are','were') else 'it?'),
            f'And what about {subject}?']
def trial(subject):return f'Can you give me a short explanation of {subject}?'
bridge='What would you like to know?'
def select():
    vocab=json.loads((base/'models/e16/current/vocab.json').read_text())
    denied=blocked()
    known={norm(r['subject']) for r in csv.DictReader(gzip.open(corpus.compressed_folder('knowledge-wiki-v1')/'sources.csv.gz','rt'))}
    pool=defaultdict(list)
    for t,s,url,page in map(json.loads,(base/'e23/leads.jsonl').read_text().splitlines()):
        k=norm(t)
        if k in known or exclude.search(s) or len(s.split())>16 or ' ,' in s:continue
        m=re.fullmatch(r'((?:[Aa]n? |[Tt]he )?'+t+r') (is|are|was|were) (.+)\.',s,re.I)
        if not m:continue
        subject,verb,rest=m.groups()
        if re.search(r'\b(?:etc|mr|mrs|dr|jr|sr|prof|vs)$',rest,re.I):continue
        if len(rest.split())<2 or (rest.split()[-1].lower() in ('a','an','on','the','in','of','and','or','to','for','with','by','from','near','such','as','at','called','named','also','like','is','were','was','its','de','la','st')):continue
        if subject.startswith(('A ','An ','The ')):subject=subject[:1].lower()+subject[1:]
        if verb in ('are','were') and subject.startswith(('a ','an ')):continue
        qs=prompts(subject,verb)
        if any(norm(p) in denied for p in qs+[trial(subject)]):continue
        words=re.findall(r'[A-Za-z]+',rest)
        unknown=sum(w not in vocab for w in words)
        if unknown>2:continue
        label=domain(rest)
        rank=(unknown, -sum(vocab.get(w,0) for w in t.lower().split()),digest(k))
        pool[label].append((rank,[t,s,url,page,subject,verb]))
        known.add(k)
    for d,entries in sorted(pool.items()):
        limit=1500 if d=='places' else 2200 if d=='other' else 1800
        ordered=[row for _,row in sorted(entries)[:limit]]
        ordered.sort(key=lambda row:digest('split29/'+norm(row[0])))
        for i,row in enumerate(ordered):yield d,'test' if i%10==0 else 'train',row
def main():
    rows=list(select())
    counts=Counter((d,split) for d,split,row in rows)
    print(len(rows),counts,flush=True)
    (work/'selection.json').write_text(json.dumps(rows))
    texts={bridge}
    for d,split,(t,s,url,page,subject,verb) in rows:
        texts.update([s,trial(subject),*prompts(subject,verb)])
    print(len(texts),'sentences',flush=True)
    if 'read' in sys.argv:
        assert reading.reader_name()=='spacy-direct'
        values=reading.read(sorted(texts),jobs=6)
        print(len(values),sum(not v for v in values),'missing',flush=True)
if __name__=='__main__':main()
