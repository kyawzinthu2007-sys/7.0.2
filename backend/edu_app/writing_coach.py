from flask import Blueprint, render_template, request, jsonify
import re, os, sqlite3, math
from pathlib import Path

# Mounted into the main app as a Blueprint (see backend/app.py) under the
# "/edu" prefix, so it shares the same Gunicorn/Flask process instead of
# running as a separate service. Its own templates/static live alongside it
# in this package, kept isolated from the job-board frontend.
edu_bp = Blueprint(
    "edu",
    __name__,
    url_prefix="/edu",
    template_folder="templates",
    static_folder="static",
    static_url_path="/static",
)
BASE = Path(__file__).resolve().parent
DB_PATH = BASE / 'data' / 'writing_coach.db'

LEVELS = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2']
# Score bands are a CEFR-style internal estimator, not an official CEFR test.
LEVEL_RANGES = {'A1': (0, 34), 'A2': (35, 49), 'B1': (50, 64), 'B2': (65, 79), 'C1': (80, 87), 'C2': (88, 100)}
TARGET_LEVEL = {'A1': 'B2', 'A2': 'B2', 'B1': 'B2', 'B2': 'C1', 'C1': 'C2', 'C2': 'C2'}
TARGET_LABEL = {'A1': 'B2', 'A2': 'B2', 'B1': 'B2', 'B2': 'C1', 'C1': 'C2', 'C2': 'C2'}

TRANSITIONS = {
    'A1': ['and', 'but', 'because', 'so', 'then', 'also'],
    'A2': ['also', 'because', 'however', 'for example', 'first', 'then'],
    'B1': ['however', 'therefore', 'for example', 'in addition', 'as a result', 'while'],
    'B2': ['nevertheless', 'consequently', 'furthermore', 'in contrast', 'in addition', 'as a result', 'for instance'],
    'C1': ['moreover', 'notwithstanding', 'conversely', 'consequently', 'by contrast', 'in light of this', 'to that extent'],
    'C2': ['nevertheless', 'accordingly', 'notwithstanding', 'conversely', 'henceforth', 'insofar as', 'by the same token'],
}
CONCLUSION_LINKS = {
    'A1': ['So,', 'In the end,'],
    'A2': ['Finally,', 'In the end,'],
    'B1': ['In conclusion,', 'To sum up,'],
    'B2': ['In conclusion,', 'Overall,', 'To summarise,'],
    'C1': ['In conclusion,', 'Taken together,', 'Overall,'],
    'C2': ['In conclusion,', 'Taken together,', 'On balance,', 'Ultimately,'],
}

REPETITION_ALTERNATIVES = {
    'good': [('beneficial','use when the meaning is positive or useful'), ('effective','use when something works well'), ('valuable','use when something has clear worth')],
    'bad': [('harmful','use when something causes negative effects'), ('problematic','use when an issue creates difficulties'), ('unfavourable','use for a negative condition or outcome')],
    'important': [('significant','use for something with notable importance or impact'), ('essential','use when something is necessary'), ('crucial','use when something is especially important to the argument')],
    'big': [('substantial','use for a large amount, effect or change'), ('considerable','use for a notably large degree or amount'), ('major','use for an important or large-scale issue')],
    'many': [('numerous','use with countable plural nouns'), ('a wide range of','use when referring to varied types or groups'), ('a considerable number of','use with countable plural nouns in formal writing')],
    'thing': [('factor','use for a contributing element'), ('aspect','use for one part of a topic'), ('issue','use when referring to a problem or debated matter')],
    'people': [('individuals','use in formal/academic contexts'), ('members of the public','use when referring to the general population'), ('residents','use when specifically discussing people living in a place')],
    'use': [('utilise','use sparingly in formal writing when it genuinely adds precision'), ('employ','use when referring to a method, strategy or resource'), ('apply','use when putting a method, principle or technique into practice')],
    'help': [('assist','use in formal contexts'), ('support','use when something provides ongoing help'), ('facilitate','use when something makes a process easier or possible')],
    'show': [('demonstrate','use when evidence clearly proves or illustrates something'), ('indicate','use when evidence points toward a conclusion'), ('illustrate','use when an example makes an idea clearer')],
    'make': [('create','use when producing something new'), ('produce','use for an outcome, result or output'), ('establish','use when creating a system, condition or relationship')],
    'get': [('obtain','use for acquiring something, especially formally'), ('achieve','use for reaching a result or goal'), ('receive','use when something is given or delivered')],
    'think': [('argue','use when presenting a reasoned position'), ('believe','use for an opinion or conviction'), ('contend','use for a formal, strongly reasoned position')],
    'problem': [('challenge','use when the issue requires effort to overcome'), ('issue','use for a neutral or debated matter'), ('difficulty','use for a practical obstacle')],
    'advantage': [('benefit','use for a positive effect'), ('strength','use for a positive feature of a person/system'), ('merit','use in formal evaluation or comparison')],
    'disadvantage': [('drawback','use for a negative feature or limitation'), ('limitation','use when something restricts effectiveness or scope'), ('downside','use in less formal contexts')],
}


# Broad synonym bank imported conceptually from the standalone repeat-word replacer.
# The editor uses these only for repeated words; it does not generate new prose.
REPEAT_SYNONYMS = {
    'happy':['joyful','cheerful','delighted','content','pleased'],
    'sad':['unhappy','gloomy','melancholy','downcast','sorrowful'],
    'big':['large','huge','massive','substantial','considerable'],
    'small':['tiny','compact','miniature','limited','modest'],
    'good':['beneficial','effective','valuable','positive','excellent'],
    'bad':['harmful','problematic','unfavourable','negative','poor'],
    'fast':['rapid','swift','quick','prompt','speedy'],
    'slow':['gradual','leisurely','unhurried','sluggish','steady'],
    'important':['significant','essential','crucial','notable','fundamental'],
    'very':['extremely','remarkably','highly','particularly','exceptionally'],
    'said':['stated','mentioned','remarked','explained','reported'],
    'make':['create','produce','develop','establish','construct'],
    'help':['assist','support','facilitate','aid','enable'],
    'show':['demonstrate','indicate','illustrate','reveal','highlight'],
    'use':['employ','apply','utilise','adopt','implement'],
    'think':['believe','consider','argue','maintain','contend'],
    'many':['numerous','various','countless','a range of','a considerable number of'],
    'people':['individuals','residents','citizens','members of the public','communities'],
    'problem':['issue','challenge','difficulty','concern','obstacle'],
    'thing':['factor','aspect','element','issue','feature'],
    'advantage':['benefit','strength','merit','positive aspect','asset'],
    'disadvantage':['drawback','limitation','downside','weakness','negative aspect'],
    'change':['alter','modify','transform','adjust','shift'],
    'increase':['rise','grow','expand','escalate','increase'],
    'decrease':['decline','fall','reduce','diminish','drop'],
    'get':['obtain','receive','achieve','acquire','gain'],
    'need':['require','necessitate','demand','call for','depend on'],
    'give':['provide','offer','supply','deliver','grant'],
    'keep':['maintain','retain','preserve','sustain','continue'],
    'start':['begin','commence','initiate','launch','introduce'],
    'end':['finish','conclude','terminate','complete','cease'],
    'change':['alter','modify','transform','adjust','shift'],
}

def broad_repetition_suggestions(text, level, existing_count=0):
    """Return clickable alternatives for repeated words, including common words
    not covered by the academic dictionary. First occurrence is left untouched."""
    ws=words(text)
    counts={}
    for w in ws: counts[w]=counts.get(w,0)+1
    results=[]
    for word,count in sorted(counts.items(), key=lambda kv:(-kv[1],kv[0])):
        key=word.lower()
        if count < 2 or len(key) < 3 or key not in REPEAT_SYNONYMS:
            continue
        matches=list(re.finditer(rf'\b{re.escape(word)}\b', text, re.I))
        for ordinal,m in enumerate(matches[1:], start=2):
            alts=[{'word':a,'why':'Use only if it keeps the original meaning and fits the sentence.'} for a in REPEAT_SYNONYMS[key]]
            results.append({
                'kind':'better','emoji':'🔁','category':'repetition',
                'text':f'“{m.group(0)}” appears {count} times. Vary this occurrence to improve vocabulary range.',
                'detail':f'Choose a context-appropriate alternative for this occurrence.',
                'word':m.group(0),'occurrence':ordinal,'count':count,
                'start':m.start(),'end':m.end(),'alternatives':alts,
                'replacement':alts[0]['word'] if alts else None,
                'message':f'Repeated vocabulary: {word} is used {count} times.'
            })
            if len(results)+existing_count>=20: return results
    return results

def repetition_suggestions(text, level):
    """Return targeted, context-aware alternatives for repeated vocabulary.
    These are database/rule suggestions, not generated text. Alternatives are only
    offered for words whose common academic senses are reasonably stable.
    """
    ws=words(text)
    counts={w:ws.count(w) for w in set(ws)}
    results=[]
    for word,count in sorted(counts.items(), key=lambda kv:(-kv[1],kv[0])):
        key=word.lower()
        if count < 4 or len(key) < 4 or key not in REPETITION_ALTERNATIVES:
            continue
        matches=list(re.finditer(rf'\b{re.escape(word)}\b', text, re.I))
        # Keep the first occurrence as the original; suggest variation for later uses.
        for ordinal,m in enumerate(matches[1:], start=2):
            alternatives=[{'word':a,'why':why} for a,why in REPETITION_ALTERNATIVES[key]]
            results.append({
                'kind':'better','emoji':'🔁','category':'repetition',
                'text':f'“{m.group(0)}” appears {count} times. On this occurrence, consider varying it.',
                'detail':f'Possible alternatives: {", ".join(a["word"] for a in alternatives)}. Choose only one that fits your meaning.',
                'word':m.group(0),'occurrence':ordinal,'count':count,
                'start':m.start(),'end':m.end(),'alternatives':alternatives,
                'replacement':alternatives[0]['word'] if alternatives else None,
                'message':f'Repeated vocabulary: {word} is used {count} times.'
            })
            if len(results)>=12:
                return results
    return results

ACADEMIC = set('analyze analysis approach assess assessment significant demonstrate evidence establish indicate factor framework methodology obtain require consequently furthermore moreover however therefore whereas facilitate implementation interpret distribution complex context consistent relevant substantial approximately derive contribute evaluate perspective implication impact outcome illustrate criterion coherent cohesive nuanced predominantly policy economic environmental technological societal '
                 'admittedly undeniable pedagogical pedagogy scalability trajectory pinpointing standardized administrative instantaneous transmission holistic interpersonal endeavor empathy communication inherently accomplished mentors inspire resilience guidance supervision cultivate integrity genuine intellectual ubiquitous auxiliary irreplaceable mentorship supplant unfettered democratizing underserved disciplines streamline optimizes rote algorithm numerical adaptive capability assertion automated integration advantages efficiency architecture progression ignited contentious fundamentally negotiation collaboration ethical arguably plausible nevertheless notwithstanding conversely accordingly henceforth insofar whereby paradigm proponents advocates mitigate exacerbate ostensibly inevitably profound multifaceted comprehensive prevalent unprecedented systemic empirical theoretical hypothesis rigorous discourse discern ambiguous inherent intrinsic extrinsic juxtapose paradoxical dichotomy nuance subtle underlying overarching pivotal integral vital indispensable inextricably meticulous meticulously pragmatic pragmatism idealism scrutiny scrutinize legitimate legitimacy credible credibility ramifications repercussions catalyst impetus discrepancy disparity inequity inequality equitable equity marginalized disenfranchised sustainable sustainability resilient vulnerability trajectory'.split())
# Fixed word lists inevitably miss advanced vocabulary they weren't seeded
# with. As a supplementary, deterministic proxy for lexical sophistication,
# longer words (8+ letters) that are NOT common everyday words also count,
# at reduced weight, so genuinely advanced writing isn't penalised just for
# using words absent from the list above.
COMMON_LONG_WORDS = set('something everything understand important different education educational children students '
                         'teachers possible although because without between through another together ability '
                         'activities information technology experience knowledge community communities interested '
                         'beautiful wonderful sometimes especially probably actually generally usually normally '
                         'countries government yourself themselves everyone anything nothing everybody remember '
                         'necessary favourite favorite difficult expensive following relationship comfortable'.split())

# Original seed material written for this application. It is used as reference data, not as a generative model.
SAMPLE_ESSAYS = [
('A1','Daily routine','I get up early every day. I eat breakfast and go to school. I like my school because I meet my friends there. After school, I go home and do my homework. In the evening, I watch television and talk with my family.'),
('A1','My favourite place','My favourite place is the park near my home. It is small but nice. I go there with my brother. We walk and play games. The trees are green and the air is fresh. I feel happy there.'),
('A2','Learning online','Online learning is useful for many students. Students can study at home and watch lessons again. However, it can be difficult when the internet is slow. Students should make a timetable and take short breaks. In my opinion, online learning is good when it is organised.'),
('A2','Public transport','Public transport is important in a city. Buses help people travel to work and school. They are usually cheaper than cars. However, buses can be crowded at busy times. Cities should improve routes and make buses more comfortable.'),
('B1','School uniforms','School uniforms can create a stronger sense of equality because students wear similar clothes. They can also save time in the morning. However, some students want to express their personality through clothing. In addition, uniforms can be expensive for families. Overall, schools should allow limited personal choice while keeping a simple uniform policy.'),
('B1','Exercise and health','Regular exercise has several benefits for young people. It can improve physical fitness and help students manage stress. For example, walking, cycling and team sports are simple activities that can be added to a weekly routine. Nevertheless, students also need enough sleep and a balanced diet. Therefore, exercise should be part of a wider healthy lifestyle.'),
('B2','Technology in education','Technology has transformed the way students access educational resources. Online libraries, interactive simulations and recorded lectures can make learning more flexible. Nevertheless, technology does not automatically improve educational outcomes. If students are distracted by notifications or lack guidance, digital tools may reduce concentration. Consequently, schools should combine technology with clear learning objectives and effective teacher support.'),
('B2','Working from home','Working from home offers employees greater flexibility and can reduce commuting time. It may also allow people to organise their working environment according to their needs. On the other hand, remote workers can experience isolation and may find it difficult to separate professional responsibilities from personal life. A balanced approach, including occasional office meetings and clear working hours, can preserve flexibility while maintaining collaboration.'),
('C1','Urban green spaces','Urban green spaces should be regarded as essential infrastructure rather than decorative additions to cities. Parks, tree-lined streets and community gardens can moderate heat, support biodiversity and provide residents with opportunities for recreation. More importantly, equitable access to green space can contribute to social wellbeing in densely populated neighbourhoods. Although such projects require long-term investment, the environmental and public-health benefits justify integrating green infrastructure into urban planning.'),
('C1','Artificial intelligence in education','Artificial intelligence can extend educational support by identifying patterns in learner performance and recommending targeted practice. Its value, however, depends on how responsibly it is implemented. Automated recommendations may reproduce weaknesses in the data on which they are trained, while excessive automation can diminish opportunities for meaningful teacher-student interaction. Accordingly, educational institutions should treat AI as an assistive instrument, subject to transparent evaluation, human oversight and clear safeguards for learner data.'),
('C2','Assessment and learning','Assessment is most valuable when it functions not merely as a mechanism for ranking learners but as evidence that informs subsequent instruction. A sophisticated assessment system therefore needs to distinguish between temporary performance fluctuations and persistent gaps in understanding. Moreover, numerical scores alone can obscure the strategies through which learners arrive at an answer. By triangulating performance data with qualitative observations and learner reflection, educators can obtain a more nuanced account of progress and design interventions that are both proportionate and pedagogically defensible.'),
('C2','Public policy and evidence','Effective public policy rarely emerges from a single compelling statistic. Decisions concerning complex social systems require the interpretation of incomplete evidence, competing objectives and unintended consequences. Policymakers must consequently evaluate not only whether an intervention produces an aggregate benefit, but also how that benefit is distributed across populations. In this respect, transparent assumptions, sensitivity analysis and mechanisms for post-implementation review are indispensable, since they allow policy to be revised when empirical outcomes diverge from initial expectations.')
]


ESSAY_TYPES = [
    ('opinion','Opinion Essay (Agree or Disagree)','To what extent do you agree or disagree?'),
    ('discussion','Discussion Essay','Discuss both views and give your own opinion.'),
    ('advantages_disadvantages','Advantages and Disadvantages Essay','Do the advantages outweigh the disadvantages?'),
    ('problem_solution','Problem and Solution Essay','What are the causes of this problem and what measures can be taken to solve it?'),
    ('two_part','Direct Question (Two-Part Question)','Answer both questions.'),
    ('cause_effect','Cause and Effect Essay','What are the causes and effects?'),
    ('positive_negative','Positive or Negative Development Essay','Is this a positive or negative development?'),
]

# Ten original reference collections. These are newly written training/reference samples,
# not copied from copyrighted ebooks. Each collection contains one original sample for
# every essay type so the offline database has broad task-type coverage.
REFERENCE_COLLECTIONS = [
    "Academic Writing Foundations","Modern Education Essays","Society and Technology",
    "Cities and the Environment","Work and the Economy","Health and Lifestyle",
    "Media and Communication","Young People and Society","Global Issues and Policy",
    "Advanced IELTS-Style Practice"
]


# Book/reference metadata researched from official IELTS and Cambridge English catalogues.
# The application stores titles/descriptions only; it does not bundle copyrighted book text.
REFERENCE_BOOKS = [
    ("The Official Cambridge Guide to IELTS", "Cambridge University Press • B2–C1 • skills development, strategy and official practice."),
    ("Complete IELTS Bands 4–5 Student's Book with Answers", "Cambridge University Press • B1 • IELTS skills, writing reference, language reference and practice."),
    ("Complete IELTS Bands 5–6.5 Workbook with Answers", "Cambridge University Press • B1–B2 • additional practice with writing and language reference support."),
    ("Complete IELTS Bands 6.5–7.5 Workbook without Answers", "Cambridge University Press • C1 • advanced IELTS practice, writing reference and language development."),
    ("IELTS 21 Practice Tests Academic", "Cambridge English • Academic IELTS practice-test collection for exam familiarisation and response analysis."),
    ("IELTS 21 Practice Tests General Training", "Cambridge English • General Training IELTS practice-test collection for exam familiarisation and response analysis."),
    ("IELTS 20 Practice Tests Academic", "Cambridge English • Academic IELTS practice and test-taking reference."),
    ("IELTS 20 Practice Tests General Training", "Cambridge English • General Training IELTS practice and test-taking reference."),
    ("Mindset for IELTS Level 1", "Cambridge English • structured IELTS preparation with language and skills development."),
    ("Mindset for IELTS Level 2", "Cambridge English • higher-level IELTS preparation with skills, language and exam strategy."),
    ("Cambridge English Exam Boosters IELTS Booster Academic", "Cambridge English • Academic IELTS exam practice and teacher resources."),
    ("IELTS Washback in Context: Preparation for Academic Writing in Higher Education", "Research-oriented reference on IELTS preparation and academic writing."),
]

TOPICS = [
    ("Online education","Some people think online education is better than classroom learning."),
    ("School starting age","Some people believe children should start school at a very early age, while others think they should begin later."),
    ("Working from home","More people are working from home nowadays."),
    ("Traffic congestion","Traffic congestion is becoming a major issue in many cities."),
    ("Online shopping","Many people prefer shopping online rather than in stores."),
    ("Stress at work","The number of people suffering from stress is increasing."),
    ("Remote work","Many companies now allow employees to work remotely."),
]

BASE_SAMPLE_PARAGRAPHS = {
'opinion': [
"Online education can make learning more flexible because students can access lessons from different locations. However, classroom interaction remains valuable for discussion and immediate support. I largely agree that online education can be better when courses are carefully designed, although it should not completely replace effective face-to-face teaching."
],
'discussion': [
"Starting school early can help children become familiar with routines and basic academic skills. On the other hand, beginning later may give young children more time to develop socially and emotionally. In my view, the appropriate age should depend on children's readiness rather than a single rule for every family."
],
'advantages_disadvantages': [
"Working from home can save commuting time and give employees greater control over their schedules. Nevertheless, remote work may reduce informal communication and make some workers feel isolated. Overall, the advantages can outweigh the disadvantages when employers provide clear expectations and regular opportunities for collaboration."
],
'problem_solution': [
"Traffic congestion is caused by rapid urban growth, heavy dependence on private cars and limited public transport. Cities can address the problem by improving reliable bus and rail networks, coordinating traffic management and encouraging alternatives such as cycling. These measures can reduce unnecessary car journeys while maintaining access to employment."
],
'two_part': [
"Online shopping has become popular because it is convenient, offers a wide range of products and allows consumers to compare prices quickly. It can be a positive development because it saves time and increases choice, although customers should remain aware of delivery, privacy and quality concerns."
],
'cause_effect': [
"Rising stress is linked to demanding workloads, financial pressure and difficulty separating work from personal life. Persistent stress can reduce concentration, damage relationships and contribute to lower productivity. Employers and governments can therefore support healthier working patterns while individuals develop practical strategies for managing pressure."
],
'positive_negative': [
"Remote working can be a positive development because it reduces commuting and gives some employees greater flexibility. It may also change how companies use office space. However, the benefits are not automatic, since isolation and weak communication can affect performance. On balance, the development is positive when organisations deliberately protect collaboration and wellbeing."
]
}

def build_reference_rows():
    rows=[]
    # Produce 70 distinct, original samples by varying collection framing.
    for idx, collection in enumerate(REFERENCE_COLLECTIONS,1):
        for typ, _, _ in ESSAY_TYPES:
            base=BASE_SAMPLE_PARAGRAPHS[typ][0]
            lead = [
                "A useful starting point is to consider the practical impact on individuals and communities.",
                "This issue has become increasingly relevant as social and economic conditions change.",
                "A balanced assessment requires attention to both immediate effects and longer-term consequences.",
                "The debate is especially important because a single policy can affect different groups in different ways.",
                "Recent changes in technology and working patterns make this question difficult to ignore.",
                "The strongest response should distinguish between potential benefits and the conditions required to achieve them.",
                "Although opinions differ, the evidence can be examined through convenience, equity and long-term sustainability.",
                "A realistic approach should avoid treating a complex social issue as if it had only one cause.",
                "The question has implications for individuals as well as institutions responsible for public services.",
                "Ultimately, the quality of the outcome depends on how carefully the proposed change is implemented."
            ][idx-1]
            # Add a collection-specific sentence to make each reference genuinely distinct.
            endings=[
                "For that reason, policies should combine flexibility with appropriate guidance.",
                "This suggests that careful implementation matters as much as the idea itself.",
                "The most effective approach is therefore likely to be balanced rather than absolute.",
                "Such measures are more convincing when their costs and benefits are assessed together.",
                "A decision should also consider people who may not have equal access to the proposed change.",
                "Clear standards can prevent a promising reform from producing unintended disadvantages.",
                "In practice, gradual improvement is often more sustainable than a sudden universal change.",
                "Decision-makers should monitor outcomes and adjust policies when results differ from expectations.",
                "The issue should consequently be evaluated with evidence rather than assumptions alone.",
                "On balance, a measured response is preferable to an unconditional endorsement or rejection."
            ]
            rows.append((['B1','B2','C1'][idx%3], f"{collection}: {typ.replace('_',' ').title()}", lead+" "+base+" "+endings[idx-1], typ, idx))
    return rows
REFERENCE_ROWS = build_reference_rows()

# Ten additional researched book/reference records. Only bibliographic metadata is stored;
# copyrighted book text is not bundled.
EXTRA_REFERENCE_BOOKS = [
    ("IELTS 20 Practice Tests General Training", "Cambridge University Press & Assessment • B1–C2 • four authentic General Training practice tests and sample Writing answers."),
    ("IELTS 19 Academic Student's Book with Answers", "Cambridge University Press & Assessment • B1–C2 • authentic Academic examination papers, scoring information and sample Writing answers."),
    ("IELTS 18 Academic Student's Book with Answers", "Cambridge University Press & Assessment • B1–C2 • authentic Academic IELTS practice tests and sample Writing answers."),
    ("IELTS 18 General Training Student's Book with Answers", "Cambridge University Press & Assessment • B1–C2 • authentic General Training IELTS practice tests and sample Writing answers."),
    ("IELTS 17 Academic Student's Book with Answers", "Cambridge University Press & Assessment • B1–C2 • authentic Academic IELTS examination practice and response analysis."),
    ("IELTS 17 General Training Student's Book with Answers", "Cambridge University Press & Assessment • B1–C2 • authentic General Training IELTS examination practice and response analysis."),
    ("IELTS 16 Academic Student's Book with Answers", "Cambridge University Press & Assessment • B1–C2 • authentic Academic IELTS practice and sample responses."),
    ("IELTS 16 General Training Student's Book with Answers", "Cambridge University Press & Assessment • B1–C2 • authentic General Training IELTS practice and sample responses."),
    ("IELTS 15 Academic Student's Book with Answers", "Cambridge University Press & Assessment • B1–C2 • authentic Academic IELTS practice tests and answer support."),
    ("IELTS 15 General Training Student's Book with Answers", "Cambridge University Press & Assessment • B1–C2 • authentic General Training IELTS practice tests and answer support."),
]


def db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = db()
    conn.executescript('''
    CREATE TABLE IF NOT EXISTS sample_essays (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        level TEXT NOT NULL,
        topic TEXT NOT NULL,
        essay_type TEXT NOT NULL DEFAULT 'opinion',
        text TEXT NOT NULL,
        word_count INTEGER NOT NULL,
        sentence_count INTEGER NOT NULL,
        avg_sentence_words REAL NOT NULL,
        type_token_ratio REAL NOT NULL,
        academic_ratio REAL NOT NULL,
        transition_density REAL NOT NULL
    );
    CREATE TABLE IF NOT EXISTS essay_types (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        type_key TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        question_format TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS reference_books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT UNIQUE NOT NULL,
        description TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS feedback_rules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        level TEXT NOT NULL,
        category TEXT NOT NULL,
        trigger TEXT NOT NULL,
        message TEXT NOT NULL,
        priority INTEGER DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS vocabulary_targets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        level TEXT NOT NULL,
        word TEXT NOT NULL,
        alternatives TEXT NOT NULL
    );
    ''')
    if conn.execute('SELECT COUNT(*) FROM essay_types').fetchone()[0] == 0:
        conn.executemany('INSERT INTO essay_types(type_key,name,question_format) VALUES (?,?,?)', ESSAY_TYPES)
    existing_books = {r[0] for r in conn.execute('SELECT title FROM reference_books').fetchall()}
    book_rows = [(x, 'Original offline reference collection covering all seven essay task types; no copyrighted ebook text is bundled.') for x in REFERENCE_COLLECTIONS]
    book_rows += REFERENCE_BOOKS + EXTRA_REFERENCE_BOOKS
    conn.executemany('INSERT OR IGNORE INTO reference_books(title,description) VALUES (?,?)',
                     [(title, desc) for title, desc in book_rows if title not in existing_books])
    # Upgrade older databases that were created before essay_type existed.
    cols = [r[1] for r in conn.execute('PRAGMA table_info(sample_essays)').fetchall()]
    if 'essay_type' not in cols:
        conn.execute("ALTER TABLE sample_essays ADD COLUMN essay_type TEXT NOT NULL DEFAULT 'opinion'")
    if conn.execute('SELECT COUNT(*) FROM sample_essays').fetchone()[0] < 80:
        for level, topic, text in SAMPLE_ESSAYS:
            ws, ss = words(text), sentences(text)
            et='opinion'
            for key,name,_ in ESSAY_TYPES:
                if key.replace('_',' ') in topic.lower(): et=key
            conn.execute('INSERT INTO sample_essays(level,topic,essay_type,text,word_count,sentence_count,avg_sentence_words,type_token_ratio,academic_ratio,transition_density) VALUES (?,?,?,?,?,?,?,?,?,?)',
                         (level, topic, et, text, len(ws), len(ss), avg_sentence_length(text), type_token_ratio(text), academic_ratio(text), transition_density(text, level)))
        for level, topic, text, et, collection_no in REFERENCE_ROWS:
            ws, ss = words(text), sentences(text)
            conn.execute('INSERT INTO sample_essays(level,topic,essay_type,text,word_count,sentence_count,avg_sentence_words,type_token_ratio,academic_ratio,transition_density) VALUES (?,?,?,?,?,?,?,?,?,?)',
                         (level, topic, et, text, len(ws), len(ss), avg_sentence_length(text), type_token_ratio(text), academic_ratio(text), transition_density(text, level)))
    # Add 100 original, database-only practice essays. These are generated from
    # original templates and topic combinations; no copyrighted book passages are stored.
    generated_topics = [
        'online education','school uniforms','public transport','urban parks','remote work',
        'social media','renewable energy','healthy lifestyles','tourism','advertising',
        'artificial intelligence','university education','children and technology','public libraries',
        'housing costs','food waste','traffic congestion','crime prevention','globalisation','sports funding'
    ]
    generated_levels = ['A1','A2','B1','B2','C1']
    generated_types = ['opinion','discussion','advantages_disadvantages','problem_solution','two_part']
    def generated_essay(level, topic, et, n):
        if level=='A1':
            core=f'{topic.title()} is an important topic in daily life. Many people see it in different ways. I think it can be useful, but it can also cause problems. For example, people may use it to make life easier. However, they need to use it carefully. In my opinion, good choices and simple rules can make the situation better.'
        elif level=='A2':
            core=f'{topic.title()} has become common in many communities. There are clear benefits because it can help people save time, learn new things or solve everyday problems. However, there can also be disadvantages, such as cost, stress or unequal access. For this reason, people should consider both sides before making decisions. I believe practical support and sensible rules can improve the situation.'
        elif level=='B1':
            core=f'The issue of {topic} has attracted considerable attention in recent years. Supporters argue that it can provide useful opportunities, while critics point to possible social or economic problems. One important benefit is that it can improve people’s choices and access to services. Nevertheless, negative effects may appear when there is poor planning or limited guidance. Overall, a balanced approach is likely to produce better outcomes.'
        elif level=='B2':
            core=f'The growing importance of {topic} has generated debate about how individuals and institutions should respond. On the one hand, it can create meaningful benefits by improving access, efficiency and personal choice. On the other hand, poorly managed development may intensify inequality, financial pressure or social disruption. Consequently, policy should not focus solely on short-term gains; it should also consider long-term consequences and provide appropriate safeguards.'
        else:
            core=f'Debate surrounding {topic} reflects a broader tension between immediate benefits and longer-term societal consequences. Although proponents emphasise efficiency, opportunity and individual autonomy, these gains may be unevenly distributed and accompanied by external costs. A more defensible approach is therefore to evaluate the issue through measurable outcomes, distributional effects and the capacity of institutions to mitigate foreseeable risks. Such an approach can preserve legitimate benefits without overlooking structural disadvantages.'
        if et=='discussion':
            core += ' Both perspectives deserve consideration, although the stronger position depends on how the policy or practice is implemented.'
        elif et=='advantages_disadvantages':
            core += ' The advantages are substantial when implementation is well designed, but they do not automatically outweigh every disadvantage.'
        elif et=='problem_solution':
            core += ' The main causes include limited planning and unequal resources, so solutions should combine prevention, investment and effective monitoring.'
        elif et=='two_part':
            core += ' The first question concerns the main reasons for this trend, while the second concerns how individuals and institutions can respond effectively.'
        else:
            core += ' I therefore support a measured approach that protects the main benefits while reducing avoidable harms.'
        return core
    existing_generated = conn.execute("SELECT COUNT(*) FROM sample_essays WHERE topic LIKE 'Database Practice %'").fetchone()[0]
    if existing_generated < 100:
        rows=[]
        idx=existing_generated
        for topic in generated_topics:
            for level in generated_levels:
                for et in generated_types:
                    if len(rows) >= 100-existing_generated: break
                    idx += 1
                    label=f'Database Practice {idx}: {topic.title()}'
                    text=generated_essay(level,topic,et,idx)
                    ws,ss=words(text),sentences(text)
                    rows.append((level,label,et,text,len(ws),len(ss),avg_sentence_length(text),type_token_ratio(text),academic_ratio(text),transition_density(text,level)))
                if len(rows) >= 100-existing_generated: break
            if len(rows) >= 100-existing_generated: break
        conn.executemany('INSERT INTO sample_essays(level,topic,essay_type,text,word_count,sentence_count,avg_sentence_words,type_token_ratio,academic_ratio,transition_density) VALUES (?,?,?,?,?,?,?,?,?,?)',rows)
    if conn.execute('SELECT COUNT(*) FROM feedback_rules').fetchone()[0] == 0:
        rules = [
            ('A1','vocabulary','low_ttr','Use familiar words accurately first; then add one precise word at a time.',1),
            ('A2','vocabulary','low_ttr','Add a few topic-specific words and avoid repeating the same general word.',1),
            ('B1','cohesion','low_transitions','Connect ideas with clear relationships such as cause, contrast and example.',1),
            ('B2','lexical','low_academic','Prefer precise academic wording where it improves meaning, not simply longer words.',1),
            ('C1','lexical','low_academic','Aim for nuanced, precise vocabulary and appropriate collocation rather than conspicuous complexity.',1),
            ('C2','coherence','low_development','Qualify claims, acknowledge limitations and make relationships between propositions explicit.',1),
            ('B2','cohesion','missing_conclusion','Use a controlled conclusion linker such as “In conclusion,” or “To summarise,” when a conclusion is actually being made.',2),
            ('C1','cohesion','missing_conclusion','Use nuanced conclusion framing such as “Taken together,” when synthesising several preceding points.',2),
            ('C2','cohesion','missing_conclusion','Use synthesis-oriented framing such as “On balance,” or “Ultimately,” when it accurately signals evaluation.',2),
        ]
        conn.executemany('INSERT INTO feedback_rules(level,category,trigger,message,priority) VALUES (?,?,?,?,?)', rules)
    if conn.execute('SELECT COUNT(*) FROM vocabulary_targets').fetchone()[0] == 0:
        vocab = [
            ('B2','important','significant, consequential, substantial'),('B2','good','beneficial, effective, advantageous'),
            ('B2','bad','harmful, problematic, detrimental'),('B2','big','considerable, substantial, considerable in scale'),
            ('C1','important','pivotal, consequential, salient'),('C1','good','beneficial, effective, advantageous, constructive'),
            ('C1','bad','detrimental, counterproductive, adverse'),('C1','show','demonstrate, illustrate, indicate, substantiate'),
            ('C2','important','pivotal, consequential, material, salient'),('C2','good','beneficial, efficacious, constructive'),
            ('C2','bad','detrimental, deleterious, counterproductive'),('C2','show','demonstrate, substantiate, elucidate, corroborate')]
        conn.executemany('INSERT INTO vocabulary_targets(level,word,alternatives) VALUES (?,?,?)', vocab)
    conn.commit(); conn.close()


def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+', text.strip()) if s.strip()]


def words(text):
    return re.findall(r"\b[A-Za-z]+(?:'[A-Za-z]+)?\b", text.lower())


def avg_sentence_length(text):
    ss = sentences(text)
    return sum(len(words(s)) for s in ss) / max(1, len(ss))


def type_token_ratio(text):
    ws = words(text)
    return len(set(ws)) / max(1, len(ws))


def academic_ratio(text):
    ws = words(text)
    if not ws:
        return 0
    listed = sum(1 for w in ws if w in ACADEMIC)
    sophisticated = sum(1 for w in ws if len(w) >= 8 and w not in ACADEMIC and w not in COMMON_LONG_WORDS)
    return (listed + sophisticated * 0.6) / len(ws)


def transition_density(text, level='B2'):
    ws = words(text)
    count = sum(1 for phrase in TRANSITIONS[level] if re.search(rf'\b{re.escape(phrase)}\b', text, re.I))
    return count / max(1, len(ws)) * 100


def level_for_score(score):
    for level, (lo, hi) in LEVEL_RANGES.items():
        if lo <= score <= hi:
            return level
    return 'C2'


def target_level(level):
    return TARGET_LEVEL[level]


def pattern_issues(text):
    issues=[]
    patterns = [
        (r'\b(i|he|she|it|they|we|you)\s+is\s+\w+', 'Check subject–verb agreement.', 'grammar'),
        (r'\b(he|she|it)\s+are\b', 'Use “is” with he/she/it.', 'grammar'),
        (r'\b(i|we|they)\s+is\b', 'Check the verb agreement.', 'grammar'),
        (r'\ba\s+[aeiou]\w*\b', 'Consider using “an” before a vowel sound.', 'grammar'),
        (r'\ban\s+[bcdfghjklmnpqrstvwxyz]\w*\b', 'Consider using “a” before a consonant sound.', 'grammar'),
        (r'\bmore better\b', 'Avoid the double comparative; use “better”.', 'grammar'),
        (r'\bdespite\s+of\b', 'Use “despite” without “of”.', 'grammar'),
        (r'\bthere\s+is\s+many\b', 'Use “there are many”.', 'grammar'),
        (r'\bthere\s+are\s+much\b', 'Use “there is much” or “there are many”, depending on meaning.', 'grammar'),
        (r'\bpeople\s+is\b', 'Use “people are”.', 'grammar'),
        (r'\bchildren\s+is\b', 'Use “children are”.', 'grammar'),
        (r'\bvery\s+unique\b', '“Unique” is normally absolute; consider removing “very”.', 'style'),
        (r'\bdue\s+to\s+the\s+fact\s+that\b', 'Consider the more concise “because” when appropriate.', 'style'),
    ]
    for pat,msg,typ in patterns:
        for m in re.finditer(pat,text,re.I):
            replacement = None
            if 'more better' in m.group(0).lower(): replacement='better'
            elif 'despite of' in m.group(0).lower(): replacement='despite'
            elif 'there is many' in m.group(0).lower(): replacement='there are many'
            elif 'there are much' in m.group(0).lower(): replacement='there is much'
            elif 'people is' in m.group(0).lower(): replacement='people are'
            elif 'children is' in m.group(0).lower(): replacement='children are'
            elif re.match(r'\ba\s+[aeiou]\w*\b', m.group(0), re.I): replacement='an'+m.group(0)[1:]
            elif re.match(r'\ban\s+[bcdfghjklmnpqrstvwxyz]\w*\b', m.group(0), re.I): replacement='a'+m.group(0)[2:]
            elif re.match(r'\b(he|she|it)\s+are\b', m.group(0), re.I): replacement=re.sub(r'\bare\b','is',m.group(0),flags=re.I)
            elif re.match(r'\b(i|we|they)\s+is\b', m.group(0), re.I): replacement=re.sub(r'\bis\b','are',m.group(0),flags=re.I)
            elif 'very unique' in m.group(0).lower(): replacement=m.group(0).replace('very ','',1)
            issues.append({'type':typ,'message':msg,'text':m.group(0),'start':m.start(),'end':m.end(),'replacement':replacement})
    for m in re.finditer(r'\s+[,.!?]', text):
        issues.append({'type':'accuracy','message':'Remove the space before punctuation.','text':m.group(0),'start':m.start(),'end':m.end(),'replacement':m.group(0).strip()})
    for m in re.finditer(r'[.!?][A-Za-z]', text):
        issues.append({'type':'accuracy','message':'Add a space after sentence-ending punctuation.','text':m.group(0),'start':m.start(),'end':m.end(),'replacement':m.group(0)[0]+' '+m.group(0)[1:]})
    ss=sentences(text)
    for s in ss:
        if len(words(s)) > 40:
            start=text.find(s); issues.append({'type':'coherence','message':'This sentence is very long. Consider splitting it where the relationship between ideas becomes clearer.','text':s[:60]+'…','start':start,'end':start+len(s)})
        elif len(words(s)) < 4:
            start=text.find(s); issues.append({'type':'coherence','message':'This short sentence may need more development or connection to the surrounding idea.','text':s,'start':start,'end':start+len(s)})
    # Function/structural words (relative pronouns, determiners, conjunctions)
    # are excluded: their repetition reflects sentence structure (e.g. repeated
    # "that"-clauses signal subordination, not weak vocabulary), not a lexical
    # choice a writer should vary.
    FUNCTION_WORDS = {'that','which','this','these','those','there','their','they','them',
                       'with','from','have','been','were','will','would','could','should',
                       'into','onto','than','then','when','where','while','about','after',
                       'before','under','over','such','some','more','most','also','only'}
    ws=words(text); freq={w:ws.count(w) for w in set(ws)}
    for w,c in sorted([(w,c) for w,c in freq.items() if c>=4 and len(w)>3 and w not in FUNCTION_WORDS], key=lambda x:-x[1])[:8]:
        # Skip the first occurrence, same as repetition_suggestions()/
        # broad_repetition_suggestions(): the first use isn't "repeated" and
        # essays necessarily reuse their own topic nouns (e.g. an essay about
        # "artificial intelligence" will say "artificial intelligence" often;
        # that's expected academic writing, not a vocabulary weakness).
        matches=list(re.finditer(rf'\b{re.escape(w)}\b', text,re.I))
        for ordinal,m in enumerate(matches[1:], start=2):
            alts=REPETITION_ALTERNATIVES.get(w.lower(), [])
            issues.append({'type':'vocabulary','message':f'“{w}” is repeated {c} times. Consider varying later uses where the meaning allows it.',
                           'detail':f'Possible alternatives: {", ".join(a for a,_ in alts)}.' if alts else 'Try a precise synonym only when the meaning stays unchanged.',
                           'text':m.group(0),'start':m.start(),'end':m.end(),'repeated_count':c,'occurrence':ordinal})
    return issues


def dedupe_repetition_issues(issues):
    """A repeated word (e.g. used 5 times) produces one 'repeated N times'
    issue per occurrence so every instance can be underlined and clicked in
    the editor. Showing all of those in the issues *list* just repeats the
    same message N times, so collapse repetition-type entries to a single
    row (the first occurrence) per word for display purposes while leaving
    every other issue type untouched.
    """
    seen_repetition_words = set()
    result = []
    for issue in issues:
        if issue.get('type') == 'vocabulary' and 'repeated_count' in issue:
            key = issue['text'].lower()
            if key in seen_repetition_words:
                continue
            seen_repetition_words.add(key)
        result.append(issue)
    return result


def database_feedback(text, overall, level, target, issues, essay_type=None):
    conn=db()
    profile_rows=conn.execute('SELECT level, AVG(avg_sentence_words) avg_len, AVG(type_token_ratio) ttr, AVG(academic_ratio) academic, AVG(transition_density) transitions, COUNT(*) samples FROM sample_essays GROUP BY level').fetchall()
    profile={r['level']:dict(r) for r in profile_rows}
    rules=conn.execute('SELECT * FROM feedback_rules WHERE level IN (?,?) ORDER BY priority DESC', (level,target)).fetchall()
    vocab_rows=conn.execute('SELECT * FROM vocabulary_targets WHERE level=? LIMIT 8',(target,)).fetchall()
    conn.close()
    p=profile.get(level,{}); tp=profile.get(target,{})
    ss=sentences(text); avg=avg_sentence_length(text); ttr=type_token_ratio(text); acad=academic_ratio(text)
    target_trans=transition_density(text,target)
    feedback=[]
    if tp:
        gaps=[]
        if ttr < tp['ttr']-0.06: gaps.append('greater vocabulary variety')
        if acad < tp['academic']-0.02: gaps.append('more precise academic vocabulary')
        if avg < tp['avg_len']-5: gaps.append('more developed sentence structures')
        if target_trans < max(0.5,tp['transitions']*0.55): gaps.append('more purposeful cohesive devices')
        if gaps: feedback.append(f'To move toward {TARGET_LABEL[level]}, focus on: {", ".join(gaps)}.')
    if any(i['type']=='grammar' for i in issues): feedback.append('Grammar: correct the highlighted forms first. Accuracy gains are more valuable than adding advanced vocabulary on top of repeated errors.')
    if any(i['type']=='vocabulary' for i in issues): feedback.append('Vocabulary: vary repeated words only when the alternative is natural and precise.')
    if len(ss)>=3 and target_trans < 0.5: feedback.append(f'Cohesion: try a target-level linker only where the relationship is real. Examples include “{TRANSITIONS[target][0]}” and “{TRANSITIONS[target][1]}”.')
    if not feedback: feedback.append('Your paragraph is reasonably controlled. Keep refining clarity, vocabulary precision and cohesion in your next revision.')
    rule_messages=[]
    for r in rules:
        trig=r['trigger']
        if (trig=='low_ttr' and ttr < tp.get('ttr',.5)-.05) or (trig=='low_academic' and acad < tp.get('academic',.04)-.015) or (trig=='low_transitions' and target_trans < .5) or (trig=='missing_conclusion' and len(ss)>=3 and not any(x in text.lower() for x in ['in conclusion','to sum up','overall','taken together','on balance','ultimately'])) or (trig=='low_development' and avg < 15):
            rule_messages.append({'category':r['category'],'text':r['message']})
    if essay_type:
        feedback.append(f'Essay-type focus: {essay_type.replace("_"," ").title()}. Check that your response addresses every part of the task and uses a structure appropriate to this question type.')
    target_vocab=[]
    lower=' '.join(words(text))
    for r in vocab_rows:
        if re.search(rf'\b{re.escape(r["word"])}\b', lower):
            target_vocab.append({'word':r['word'],'alternatives':r['alternatives']})
    return feedback,rule_messages,target_vocab



ESSAY_TYPE_SIGNALS = {
    'problem_solution': [
        r'\bproblems?\b', r'\bsolutions?\b', r'\bcauses?\b', r'\bmeasures?\b', r'\bsolve[sd]?\b',
        r'\baddress(?:es|ed|ing)?\s+the\s+(?:problem|issue)\b', r'\btackle[sd]?\b', r'\bcope\s+with\b',
        r'\bshould\s+be\s+(?:done|taken)\b', r'\bsteps?\s+(?:can|should|to)\b'
    ],
    'advantages_disadvantages': [
        r'\badvantages?\b', r'\bdisadvantages?\b', r'\bbenefits?\s+and\s+drawbacks?\b',
        r'\bpros\s+and\s+cons\b', r'\boutweighs?\b', r'\bupsides?\b', r'\bdownsides?\b'
    ],
    'discussion': [
        r'\bboth\s+(?:views|sides|opinions|perspectives)\b', r'\bon\s+the\s+other\s+hand\b',
        r'\bsome\s+people\s+(?:think|believe|argue|say)\b.*\bothers?\b',
        r'\bwhile\s+others\b', r'\beach\s+side\b', r'\btwo\s+(?:views|opinions|sides)\b'
    ],
    'cause_effect': [
        r'\bcauses?\b', r'\breasons?\s+(?:for|behind|why)\b', r'\beffects?\b', r'\bresults?\s+in\b',
        r'\bleads?\s+to\b', r'\bconsequences?\b', r'\bdue\s+to\b', r'\bbecause\s+of\b', r'\bas\s+a\s+result\b'
    ],
    'positive_negative': [
        r'\bpositive\s+(?:or\s+negative\s+)?development\b', r'\bnegative\s+development\b',
        r'\bis\s+this\s+a\s+(?:positive|negative)\b', r'\bgood\s+or\s+bad\s+thing\b', r'\bstep\s+(?:forward|backward)\b'
    ],
    'two_part': [
        r'\bwhy\s+.+\?', r'\bwhat\s+.+\?', r'\bhow\s+.+\?', r'\bfirstly\b.*\bsecondly\b',
        r'\bfirst\s+question\b', r'\bsecond\s+question\b'
    ],
    'opinion': [
        r'\bi\s+(?:strongly\s+)?(?:agree|disagree)\b', r'\bto\s+what\s+extent\b', r'\bi\s+believe\b',
        r'\bin\s+my\s+opinion\b', r'\bi\s+think\b', r'\bi\s+would\s+argue\b', r'\bmy\s+view\b'
    ],
}
# Priority order used when multiple types score equally (more specific types first).
ESSAY_TYPE_PRIORITY = ['problem_solution','advantages_disadvantages','discussion','cause_effect','positive_negative','two_part','opinion']

def detect_essay_type(title, text):
    """Infer the essay task type from the title and body text instead of asking the user."""
    combined = f"{title or ''} . {text or ''}"
    if not combined.strip():
        return 'opinion'
    scores = {}
    low = combined.lower()
    for et, patterns in ESSAY_TYPE_SIGNALS.items():
        count = 0
        for pat in patterns:
            count += len(re.findall(pat, low, re.I))
        scores[et] = count
    best_score = max(scores.values()) if scores else 0
    if best_score <= 0:
        return 'opinion'
    candidates = [et for et in ESSAY_TYPE_PRIORITY if scores.get(et, 0) == best_score]
    return candidates[0] if candidates else 'opinion'


def normalize_topic(text):
    stop=set('the a an and or but of to in on for with from by is are was were be been being this that these those it its as at into about over after before than then very more most some any all both each every can could should would may might do does did have has had not only own their there they them you your we our i me my'.split())
    return {w for w in words(text) if len(w)>=3 and w not in stop}

def topic_relevance(title, text):
    if not title.strip() or not text.strip():
        return {'available':False,'score':None,'label':'No title provided','message':'Enter an essay title/topic so the database can check whether your paragraph stays relevant.'}
    tw=normalize_topic(title); ww=normalize_topic(text)
    if not tw:
        return {'available':False,'score':None,'label':'Title too short','message':'Use a more descriptive essay title, for example “The impact of technology on education”.'}
    overlap=tw & ww
    score=round(min(100, len(overlap)/len(tw)*70 + min(30, len(ww & set(list(tw))) * 5)))
    # semantic-ish expansion for common topic families
    expansions={
      'education':{'school','student','learning','teacher','university','education','study'},
      'technology':{'technology','digital','internet','online','computer','ai','artificial'},
      'environment':{'environment','climate','pollution','green','carbon','energy','nature'},
      'health':{'health','exercise','diet','medical','doctor','disease','fitness'},
      'transport':{'transport','traffic','bus','car','road','travel','commute'},
      'work':{'work','job','employee','employment','career','office','salary'},
      'government':{'government','policy','public','state','law','tax','citizen'},
      'crime':{'crime','criminal','police','prison','punishment','illegal'},
      'media':{'media','news','television','social','advertising','journalism'},
      'family':{'family','parent','child','children','home','marriage'},
    }
    title_family=set()
    for k,vals in expansions.items():
        if tw & vals: title_family |= vals
    family_overlap=len(ww & title_family)
    if title_family:
        score=max(score, min(100, 35 + family_overlap*7))
    elif not overlap:
        # Neither a literal keyword match nor a recognised topic family: we
        # have no reliable signal (the topic just isn't in our small fixed
        # category list), not evidence the essay is off-topic. Reporting a
        # false 0 here previously triggered a full CEFR-band demotion for
        # essays that were perfectly on-topic but paraphrased the title.
        return {'available':False,'score':None,'label':'Relevance not checked','message':'The title topic isn’t in the database’s topic-family list, so relevance couldn’t be checked automatically.'}
    if score>=65: label='Highly relevant'
    elif score>=40: label='Mostly relevant'
    elif score>=20: label='Weak relevance'
    else: label='Likely off-topic'
    msg={'Highly relevant':'Your paragraph strongly matches the main topic words and topic family.', 'Mostly relevant':'Your paragraph is generally related, but one or more key title ideas could be developed more explicitly.', 'Weak relevance':'Only a limited part of the paragraph connects with the title. Add topic-specific ideas and examples.', 'Likely off-topic':'The paragraph contains few signals connected to the title. Refocus the main idea and supporting evidence on the stated topic.'}[label]
    return {'available':True,'score':score,'label':label,'message':msg,'matched_terms':sorted(overlap)[:12]}

def thesis_check(title, text, essay_type=None):
    ss=sentences(text)
    intro=' '.join(ss[:2]) if ss else ''
    low=intro.lower()
    markers=['i agree','i disagree','i believe','in my opinion','i would argue','i argue','this essay argues','this essay will','i strongly believe','i partly agree','i completely agree','i do not agree','should','ought to','is beneficial','is harmful','advantages outweigh','disadvantages outweigh','both views','while','although']
    marker_hits=[m for m in markers if m in low]
    has_position=bool(marker_hits)
    has_topic=bool(topic_relevance(title,intro)['available'] and topic_relevance(title,intro)['score']>=20) if title else bool(intro)
    min_words=8 if essay_type in ('opinion','discussion','advantages_disadvantages','positive_negative','problem_solution','two_part') else 6
    strong=has_position and has_topic and len(words(intro))>=min_words
    if strong:
        msg='A thesis/central position is present in the opening. Make sure it directly answers every part of the task.'
        status='Thesis statement detected'
    elif has_position:
        msg='A position is visible, but the thesis could be clearer and more specific about the main answer or scope.'
        status='Thesis needs strengthening'
    else:
        msg='No clear thesis statement was detected in the opening sentences. State your main position or answer explicitly.'
        status='Thesis not clearly detected'
    return {'status':status,'detected':strong,'message':msg,'opening':intro[:240]}


def complexity_metrics(text):
    ss=sentences(text); ws=words(text)
    if not ws:
        return {'complexity':0,'sentence_variety':0,'development':0,'subordination':0,'long_sentence_ratio':0}
    # Deterministic proxies for syntactic sophistication. These are not a parser/CEFR test.
    complex_markers = r'\b(?:although|though|whereas|while|because|since|unless|if|provided that|which|who|whom|whose|that|even though|despite|in order to|so that|rather than|whereby|insofar as|in that|not merely|not only)\b'
    # Advanced connective/adverbial phrases signal complex clause-linking even
    # when they don't introduce a classic subordinate clause (e.g. sentence
    # adverbials like "accordingly", "conversely", "notwithstanding").
    advanced_connectives = r'\b(?:accordingly|conversely|notwithstanding|nevertheless|nonetheless|henceforth|by the same token|on balance|insofar as|by contrast|in light of)\b'
    subordinate=sum(len(re.findall(complex_markers,s,re.I)) for s in ss)
    advanced_hits=sum(len(re.findall(advanced_connectives,s,re.I)) for s in ss)
    clause_counts=[len(re.findall(r'\b(?:and|but|or|because|although|while|whereas|if|which|that|who|since|unless|not merely|not only)\b',s,re.I)) for s in ss]
    complex_sent=sum(1 for c in clause_counts if c>=1)
    very_complex=sum(1 for c in clause_counts if c>=2)
    lengths=[len(words(x)) for x in ss]
    avg=sum(lengths)/max(1,len(lengths))
    variance=(sum((x-avg)**2 for x in lengths)/max(1,len(lengths)))**0.5
    variety=min(100, round(45 + (complex_sent/max(1,len(ss)))*35 + min(20,variance*3)))
    complexity=min(100, round(8 + avg*2.4 + min(28,subordinate/max(1,len(ss))*26) + min(18,very_complex/max(1,len(ss))*22) + min(10,advanced_hits/max(1,len(ss))*10)))
    development=min(100, round(25 + min(35,avg*2.2) + min(25,len(ss)*3) + min(15, max(0,len(set(ws))/max(1,len(ws))*20))))
    return {'complexity':complexity,'sentence_variety':variety,'development':development,
            'subordination':subordinate/max(1,len(ss)),'long_sentence_ratio':sum(1 for x in lengths if x>30)/max(1,len(lengths))}

def task_development_score(text, essay_type, relevance, thesis):
    ss=sentences(text); low=text.lower()
    if not ss: return 0
    structure=0
    if len(ss)>=3: structure+=15
    if len(ss)>=5: structure+=10
    # evidence/example signals: simple markers OR more sophisticated
    # elaboration patterns (qualification, illustration, causal reasoning
    # expressed without a stock phrase), so dense academic prose isn't
    # penalised just for avoiding "for example"/"therefore".
    if re.search(r'\b(for example|for instance|such as|e\.g\.|in light of|by triangulating|by examining|through)\b',low): structure+=15
    if re.search(r'\b(because|therefore|consequently|as a result|accordingly|this means|which can|thereby|insofar as)\b',low): structure+=15
    if essay_type=='discussion' and re.search(r'\bon the other hand|while others|however|conversely\b',low): structure+=10
    if essay_type=='problem_solution' and re.search(r'\b(solution|measure|address|prevent|reduce|improve|tackle)\w*\b',low): structure+=10
    if essay_type=='advantages_disadvantages' and re.search(r'\b(advantage|disadvantage|benefit|drawback)\w*\b',low): structure+=10
    if essay_type=='cause_effect' and re.search(r'\b(cause|reason|effect|result|consequence|lead to)\w*\b',low): structure+=10
    if thesis.get('detected'): structure+=10
    if relevance.get('available'): structure += round(relevance.get('score',0)*0.15)
    # Credit sustained subordination/elaboration directly: essays that build
    # multi-clause, qualified arguments show development even without
    # ticking a specific discourse-marker box.
    subordinate_density=sum(len(re.findall(r'\b(?:that|which|who|whose|because|although|whereas|since|insofar as|in that)\b',s,re.I)) for s in ss)/max(1,len(ss))
    structure += min(20, round(subordinate_density*12))
    return min(100,structure)

def estimate_cefr(scores):
    # A weighted score is combined with a core-skill ceiling. This prevents
    # advanced vocabulary from masking weak grammar/accuracy.
    overall=round(
        scores['grammar_accuracy']*.20 +
        scores['grammar_complexity']*.15 +
        scores['vocabulary_range']*.15 +
        scores['vocabulary_precision']*.10 +
        scores['cohesion']*.10 +
        scores['coherence']*.10 +
        scores['task_relevance']*.10 +
        scores['sentence_variety']*.05 +
        scores['development']*.05
    )
    raw_level=level_for_score(overall)
    # Core control ceiling: an essay cannot be labelled more than one CEFR
    # step above its weakest core language-control dimension.
    core=[scores['grammar_accuracy'],scores['grammar_complexity'],
          scores['vocabulary_range'],scores['vocabulary_precision'],
          scores['cohesion'],scores['coherence']]
    weakest=level_for_score(min(core))
    order={x:i for i,x in enumerate(LEVELS)}
    ceiling_index=min(order[raw_level], order[weakest]+1)
    level=LEVELS[ceiling_index]
    # Task relevance can also cap a result when the answer is clearly
    # off-topic. This is a coarse keyword-overlap heuristic, so it is only
    # allowed to pull the level down by one band (not all the way to B1) and
    # only when the drop is severe, so it can't silently override strong
    # core language control (grammar, vocabulary, cohesion, coherence).
    if scores['task_relevance'] < 20 and order[level] > order['A2']:
        level=LEVELS[max(order['A2'], order[level]-1)]
    return overall,level,raw_level,weakest

RUBRICS = {
    'general': {
        'label': 'General CEFR band',
        'description': 'The deterministic CEFR-style estimate (A1–C2) from the weighted language/task profile above.',
    },
    'ap_lit': {
        'label': 'AP Literature & Composition (1–9)',
        'description': 'Approximates the College Board 1–9 free-response scale, weighted toward thesis, evidence & commentary, and sophistication of argument.',
    },
    'ielts_academic': {
        'label': 'IELTS Academic Writing Task 2 (Band 0–9)',
        'description': 'Approximates the four official IELTS criteria: Task Response, Coherence & Cohesion, Lexical Resource, Grammatical Range & Accuracy.',
    },
    'custom': {
        'label': 'Custom syllabus rubric (A–F)',
        'description': 'A generic university-style rubric weighting thesis, evidence, organisation and mechanics. Swap in your own syllabus weighting for an exact match.',
    },
}

def predict_rubric_score(overall, scores, rubric):
    """Calibrates the raw language/task profile against a named grading
    standard instead of only a generic 0-100 number, so the prediction reads
    the way the target grader (AP reader, IELTS examiner, course syllabus)
    would score it. This is a deterministic approximation, not an official
    score, and is always reported as such."""
    r = rubric if rubric in RUBRICS else 'general'
    if r == 'ap_lit':
        composite = (scores.get('task_relevance', 0) * .30 + scores.get('development', 0) * .30 +
                     scores.get('coherence', 0) * .15 + scores.get('grammar_complexity', 0) * .15 +
                     scores.get('vocabulary_precision', 0) * .10)
        band = max(1, min(9, round(1 + composite / 100 * 8)))
        return {'rubric': r, 'label': RUBRICS[r]['label'], 'predicted_score': f'{band}/9',
                'criteria': {'Thesis & argument': round(scores.get('task_relevance', 0)),
                             'Evidence & commentary': round(scores.get('development', 0)),
                             'Sophistication': round((scores.get('coherence', 0) + scores.get('vocabulary_precision', 0)) / 2)},
                'note': 'Predicted score band only — not an official AP score.'}
    if r == 'ielts_academic':
        criteria = {
            'Task Response': round((scores.get('task_relevance', 0) + scores.get('development', 0)) / 2),
            'Coherence & Cohesion': round((scores.get('cohesion', 0) + scores.get('coherence', 0)) / 2),
            'Lexical Resource': round((scores.get('vocabulary_range', 0) + scores.get('vocabulary_precision', 0)) / 2),
            'Grammatical Range & Accuracy': round((scores.get('grammar_accuracy', 0) + scores.get('grammar_complexity', 0)) / 2),
        }
        bands = {k: round((0.5 + v / 100 * 8) * 2) / 2 for k, v in criteria.items()}
        overall_band = round((sum(bands.values()) / 4) * 2) / 2
        return {'rubric': r, 'label': RUBRICS[r]['label'], 'predicted_score': f'Band {overall_band}',
                'criteria': bands, 'note': 'Predicted band only — not an official IELTS score.'}
    if r == 'custom':
        thresholds = [(90, 'A'), (85, 'A-'), (80, 'B+'), (75, 'B'), (70, 'B-'), (65, 'C+'), (60, 'C'), (55, 'C-'), (45, 'D')]
        letter = next((g for t, g in thresholds if overall >= t), 'F')
        return {'rubric': r, 'label': RUBRICS[r]['label'], 'predicted_score': letter,
                'criteria': {'Thesis': round(scores.get('task_relevance', 0)), 'Evidence & development': round(scores.get('development', 0)),
                             'Organisation': round(scores.get('cohesion', 0)), 'Mechanics': round(scores.get('grammar_accuracy', 0))},
                'note': 'Generic rubric weighting — replace with your syllabus\u2019s exact criteria for an exact match.'}
    return {'rubric': 'general', 'label': RUBRICS['general']['label'], 'predicted_score': None,
            'criteria': None, 'note': RUBRICS['general']['description']}

def audit_pipeline(text, essay_title, essay_type, relevance, thesis, development, scores, issues):
    """Runs each check as its own isolated pass over the essay — thesis
    strength, evidence relevance, logic continuity between sentences, and
    structure — rather than one single-shot judgement, so a weakness in one
    dimension can't be smoothed over by strength in another."""
    steps = []
    if thesis.get('detected'):
        t_score, t_status = 85, 'strong'
    elif thesis.get('status') == 'Thesis needs strengthening':
        t_score, t_status = 55, 'developing'
    else:
        t_score, t_status = 25, 'weak'
    steps.append({'key': 'thesis', 'name': 'Thesis strength', 'score': t_score, 'status': t_status,
                  'detail': thesis.get('message', '')})

    if relevance.get('available'):
        e_score = relevance['score']
        e_status = 'strong' if e_score >= 65 else 'developing' if e_score >= 40 else 'weak'
        e_detail = relevance['message']
    else:
        e_score, e_status = None, 'n/a'
        e_detail = 'Add an essay title/topic to activate this check.'
    steps.append({'key': 'evidence', 'name': 'Evidence & topic relevance', 'score': e_score, 'status': e_status, 'detail': e_detail})

    logic_issues = [i for i in issues if i['type'] == 'coherence']
    l_score = max(0, 100 - len(logic_issues) * 12) if logic_issues else min(100, round(development * .6 + scores.get('cohesion', 0) * .4))
    l_status = 'strong' if l_score >= 70 else 'developing' if l_score >= 45 else 'weak'
    l_detail = (f'{len(logic_issues)} possible logic gap(s) flagged where an idea jumps without a clear connection.' if logic_issues
                else 'No abrupt logic jumps flagged between sentences; ideas connect using visible linkers or reference chains.')
    steps.append({'key': 'logic', 'name': 'Logic leaps between ideas', 'score': l_score, 'status': l_status, 'detail': l_detail})

    ss = sentences(text)
    s_status = 'strong' if development >= 70 else 'developing' if development >= 45 else 'weak'
    steps.append({'key': 'structure', 'name': 'Structure & development', 'score': development, 'status': s_status,
                  'detail': f'{len(ss)} sentence(s) checked for paragraph flow and idea development against a {(essay_type or "general").replace("_", " ")} essay shape.'})
    return steps


def analyze_myanmar(text, essay_title=None, rubric='general'):
    """Lightweight offline Myanmar essay analysis with the same response shape
    as the English engine, so the existing Edu dashboard works unchanged."""
    text=(text or '').strip()
    segments=[x.strip() for x in re.split(r'[။!?]\s*', text) if x.strip()]
    tokens=re.findall(r'[\u1000-\u109F]+', text)
    n=len(tokens)
    if not text:
        overall=0
    else:
        connectors=["ထို့အပြင်","သို့သော်","ထို့ကြောင့်","အထူးသဖြင့်","အနှစ်ချုပ်အားဖြင့်","အခြားတစ်ဖက်တွင်"]
        connector_count=sum(text.count(x) for x in connectors)
        paragraphs=[p.strip() for p in re.split(r'\n\s*\n',text) if p.strip()]
        grammar_accuracy=max(55,min(98,82 + min(12, len(segments)//4) - (8 if '။။' in text else 0)))
        grammar_complexity=max(45,min(95,58 + len([s for s in segments if len(s)>80])*5))
        unique=len(set(tokens)); vocabulary_range=max(45,min(95,45 + round((unique/max(1,n))*45)))
        vocabulary_precision=max(45,min(95,55 + min(25, connector_count*4)))
        cohesion=max(45,min(95,55 + connector_count*7 + (8 if len(paragraphs)>=3 else 0)))
        coherence=max(45,min(95,68 + (8 if 3<=len(segments)<=12 else 0) - (10 if any(len(s)>180 for s in segments) else 0)))
        task_relevance=70 if essay_title else 60
        sentence_variety=max(45,min(95,55 + len(set(min(5,len(s)//40) for s in segments))*8))
        development=max(45,min(95,55 + min(30,len(paragraphs)*8) + min(10,n//80)))
        vals=[grammar_accuracy,grammar_complexity,vocabulary_range,vocabulary_precision,cohesion,coherence,task_relevance,sentence_variety,development]
        overall=round(sum(vals)/len(vals))
    level='A1' if overall<35 else 'A2' if overall<50 else 'B1' if overall<65 else 'B2' if overall<78 else 'C1' if overall<90 else 'C2'
    target={'A1':'A2','A2':'B1','B1':'B2','B2':'C1','C1':'C2','C2':'C2'}[level]
    scores={'grammar_accuracy':grammar_accuracy if text else 0,'grammar_complexity':grammar_complexity if text else 0,
            'vocabulary_range':vocabulary_range if text else 0,'vocabulary_precision':vocabulary_precision if text else 0,
            'cohesion':cohesion if text else 0,'coherence':coherence if text else 0,'task_relevance':task_relevance if text else 0,
            'sentence_variety':sentence_variety if text else 0,'development':development if text else 0}
    scores['overall']=overall
    feedback = ["မြန်မာဘာသာ စာစီစာကုံးအတွက် အခြေခံဖွဲ့စည်းပုံ၊ ဝါကျဆက်စပ်မှုနှင့် အကြောင်းအရာဖွံ့ဖြိုးမှုကို စစ်ဆေးထားပါသည်။"]
    if len(segments)<3: feedback.append("နိဒါန်း၊ အကြောင်းပြချက်ပါသော ကိုယ်ထည်စာပိုဒ်များနှင့် နိဂုံးပိုင်းကို ပိုမိုပြည့်စုံအောင် ရေးသားပါ။")
    if not essay_title: feedback.append("ခေါင်းစဉ်ထည့်ပေးပါက ခေါင်းစဉ်နှင့် စာအကြောင်းအရာ ကိုက်ညီမှုကို ပိုမိုကောင်းမွန်စွာ စစ်ဆေးနိုင်ပါသည်။")
    steps=[
      {'key':'thesis','name':'အဓိကအမြင်','score':min(100,55+min(35,n//20)) if text else 0,'status':'strong' if overall>=70 else 'developing' if overall>=50 else 'weak','detail':'အဓိကအမြင်ကို ရှင်းလင်းစွာ ဖော်ပြထားခြင်းကို စစ်ဆေးသည်။'},
      {'key':'evidence','name':'အထောက်အထားနှင့် ခေါင်းစဉ်ဆက်စပ်မှု','score':task_relevance if text else 0,'status':'strong' if task_relevance>=70 else 'developing','detail':'ခေါင်းစဉ်နှင့် အကြောင်းအရာဆက်စပ်မှုကို စစ်ဆေးသည်။'},
      {'key':'logic','name':'အတွေးအခေါ် ဆက်စပ်မှု','score':coherence if text else 0,'status':'strong' if coherence>=70 else 'developing','detail':'အကြောင်းပြချက်များ ဆက်စပ်ညီညွတ်မှုကို စစ်ဆေးသည်။'},
      {'key':'structure','name':'ဖွဲ့စည်းပုံနှင့် ဖွံ့ဖြိုးမှု','score':development if text else 0,'status':'strong' if development>=70 else 'developing','detail':f'{len(segments)} ဝါကျနှင့် {max(1,len(re.split(r"\\n\\s*\\n",text)))} စာပိုဒ်ကို စစ်ဆေးထားသည်။'}
    ]
    return {'scores':scores,'level':level,'target_level':target,'target_label':target,'raw_level':level,'weakest_core_level':level,
            'stats':{'words':n,'sentences':len(segments),'characters':len(text)},'issues':[],'suggestions':[],
            'paragraph_feedback':' '.join(feedback),'linking_words':[],'highlights':[],'detected_essay_type':'မြန်မာ စာစီစာကုံး',
            'topic_relevance':{'available':bool(essay_title),'score':task_relevance,'label':'ကောင်း','message':'ခေါင်းစဉ်နှင့် စာအကြောင်းအရာကို စစ်ဆေးထားသည်။'},
            'thesis':{'detected':bool(text),'message':'အဓိကအမြင်ကို စစ်ဆေးထားသည်။'},
            'rubric':{'label':'မြန်မာစာ အထွေထွေ အကဲဖြတ်မှု','predicted_score':f'{overall}/100','criteria':{},'note':'မြန်မာဘာသာ စာစီစာကုံးအတွက် အော့ဖ်လိုင်း ခန့်မှန်းချက်ဖြစ်သည်။'},
            'audit_pipeline':steps}

def analyze(text, essay_title=None, rubric='general'):
    if not text.strip():
        zero={k:0 for k in ['grammar_accuracy','grammar_complexity','vocabulary_range','vocabulary_precision','cohesion','coherence','task_relevance','sentence_variety','development']}
        zero.update({'grammar':0,'vocabulary':0,'lexical':0,'accuracy':0,'overall':0})
        rel0=topic_relevance(essay_title or '',text); th0=thesis_check(essay_title or '',text,None)
        return {'scores':zero,'level':'A1','target_level':'B2','target_label':'B2','stats':{},'issues':[],'suggestions':[],'paragraph_feedback':'Write a paragraph first to receive feedback.','linking_words':CONCLUSION_LINKS['B2'],'highlights':[],'detected_essay_type':None,'topic_relevance':rel0,'thesis':th0,
                'rubric':predict_rubric_score(0,zero,rubric),'audit_pipeline':audit_pipeline(text,essay_title or '',None,rel0,th0,0,zero,[])}

    essay_type=detect_essay_type(essay_title or '', text)
    issues=pattern_issues(text); ws=words(text); ss=sentences(text)
    unique=len(set(ws)); ttr=unique/max(1,len(ws)); acad=academic_ratio(text); avg=avg_sentence_length(text)
    grammar_errors=len([i for i in issues if i['type']=='grammar'])
    accuracy_errors=len([i for i in issues if i['type']=='accuracy'])
    vocab_issues=len([i for i in issues if i['type']=='vocabulary'])
    grammar_accuracy=max(0,100-min(60,grammar_errors*14+accuracy_errors*8))
    # Vocabulary range rewards variety but uses diminishing returns.
    vocabulary_range=min(100,round(30+ttr*85))
    vocabulary_precision=min(100,round(45+ttr*35+acad*100*.45-min(20,vocab_issues*2)))
    complexity_metrics_=complexity_metrics(text)
    grammar_complexity=complexity_metrics_['complexity']
    sentence_variety=complexity_metrics_['sentence_variety']
    # Cohesion uses purposeful connectors and paragraph/sentence development.
    # Count connectors from every CEFR band (not just B2) so that advanced
    # linkers (e.g. C1/C2 "notwithstanding", "insofar as") are credited
    # instead of being invisible to the detector and dragging cohesion down.
    all_transitions=set()
    for lvl_words in TRANSITIONS.values():
        all_transitions.update(lvl_words)
    target_trans=sum(1 for x in all_transitions if re.search(rf'\b{re.escape(x)}\b',text,re.I))
    cohesion=min(100,round(45+min(30,target_trans*6)+(15 if len(ss)>=3 else 0)+(10 if complexity_metrics_['subordination']>0.5 else 0)))
    # Coherence penalises extreme sentence length and rewards developed, controlled prose.
    coherence=max(25,min(100,round(78-abs(avg-20)*1.1-(18 if complexity_metrics_['long_sentence_ratio']>.35 else 0)+(8 if 8<=avg<=28 else 0))))
    relevance=topic_relevance(essay_title or '',text)
    thesis=thesis_check(essay_title or '',text,essay_type)
    task_relevance=relevance['score'] if relevance.get('available') else (65 if thesis.get('detected') else 45)
    development=task_development_score(text,essay_type,relevance,thesis)

    raw_scores={'grammar_accuracy':grammar_accuracy,'grammar_complexity':grammar_complexity,
                'vocabulary_range':vocabulary_range,'vocabulary_precision':vocabulary_precision,
                'cohesion':cohesion,'coherence':coherence,'task_relevance':task_relevance,
                'sentence_variety':sentence_variety,'development':development}
    overall,level,raw_level,weakest=estimate_cefr(raw_scores)
    target=target_level(level)
    # Legacy dashboard fields remain available.
    grammar=round(grammar_accuracy*.60+grammar_complexity*.40)
    vocab=round(vocabulary_range*.60+vocabulary_precision*.40)
    lexical=vocabulary_precision
    accuracy=grammar_accuracy
    feedback,rules,target_vocab=database_feedback(text,overall,level,target,issues,essay_type)
    if relevance.get('available'):
        feedback.append(f'Topic relevance: {relevance["label"]} ({relevance["score"]}/100). {relevance["message"]}')
    if essay_title.strip():
        feedback.append(f'Thesis check: {thesis["message"]}')
    feedback.append(f'Level method: weighted language/task profile = {overall}/100; raw band {raw_level}, controlled by a core-skill ceiling at {level}.')
    suggestions=[]
    # Context-aware repetition coaching: broad clickable alternatives first, then academic/context notes.
    suggestions.extend(broad_repetition_suggestions(text, target)[:12])
    existing_rep_words={s.get('word','').lower() for s in suggestions if s.get('category')=='repetition'}
    suggestions.extend([s for s in repetition_suggestions(text, target) if s.get('word','').lower() not in existing_rep_words][:8])
    actionable=[i for i in issues if i.get('replacement') is not None]
    for i in actionable[:8]:
        suggestions.append({'kind':'better','emoji':'🟡','text':f'Change “{i["text"]}” → “{i["replacement"]}”','start':i['start'],'end':i['end'],'replacement':i['replacement']})
    if ttr < 0.45: suggestions.append({'kind':'better','emoji':'🟡','text':f'Build vocabulary variety toward {target}. Use a more precise word only when it matches the intended meaning.'})
    if acad < 0.03: suggestions.append({'kind':'better','emoji':'🔵','text':f'Use more precise academic vocabulary appropriate to {target}; avoid forcing advanced words.'})
    if grammar_complexity < 55: suggestions.append({'kind':'better','emoji':'🟡','text':f'Increase sentence variety toward {target}: combine some related ideas with accurate subordinate or relative clauses.'})
    if sentence_variety < 60: suggestions.append({'kind':'better','emoji':'🟡','text':'Mix simple, compound and complex sentences instead of using one repeated sentence pattern.'})
    if len(ss)>=3 and target_trans==0: suggestions.append({'kind':'good','emoji':'🟢','text':f'Add a logical linker when needed, such as “{TRANSITIONS[target][0]}” or “{TRANSITIONS[target][1]}”.'})
    if avg>30: suggestions.append({'kind':'better','emoji':'🟡','text':'Break very long sentences when this makes the logical relationship between ideas clearer.'})
    suggestions.append({'kind':'best' if overall>=85 else 'good','emoji':'🟣' if overall>=85 else '🟢','text':f'Your next target is {TARGET_LABEL[level]}. Revise accuracy first, then build complexity and vocabulary precision using the database reference examples.'})
    if not text.strip().endswith(('.', '!', '?')): suggestions.append({'kind':'good','emoji':'🟢','text':'Finish the final sentence with appropriate punctuation.'})
    if essay_title.strip() and relevance.get('available') and relevance['score'] < 65:
        suggestions.append({'kind':'better','emoji':'🎯','text':f'Keep the paragraph anchored to the essay title: {relevance["message"]}'})
    if essay_title.strip() and not thesis['detected']:
        suggestions.append({'kind':'best','emoji':'🎓','text':'Add a clear thesis in the introduction: directly state your position or the main answer to the essay question.'})
    return {'scores':{'grammar':grammar,'vocabulary':vocab,'lexical':lexical,'accuracy':accuracy,'coherence':coherence,'cohesion':cohesion,
                       'grammar_accuracy':grammar_accuracy,'grammar_complexity':grammar_complexity,'vocabulary_range':vocabulary_range,
                       'vocabulary_precision':vocabulary_precision,'task_relevance':task_relevance,'sentence_variety':sentence_variety,
                       'development':development,'overall':overall},
            'level':level,'raw_level':raw_level,'weakest_core_level':weakest,
            'target_level':target,'target_label':TARGET_LABEL[level],
            'method':{'weights':{'Grammar accuracy':20,'Grammar complexity':15,'Vocabulary range':15,'Vocabulary precision':10,'Cohesion':10,'Coherence':10,'Task relevance':10,'Sentence variety':5,'Development':5},
                      'ceiling_rule':'Overall level is capped so weak core language control cannot be hidden by advanced vocabulary alone.'},
            'stats':{'words':len(ws),'sentences':len(ss),'characters':len(text),'unique_words':unique,'type_token_ratio':round(ttr,3),'academic_word_ratio':round(acad,3),'avg_sentence_words':round(avg,1),
                     'subordination_per_sentence':round(complexity_metrics_['subordination'],2),'long_sentence_ratio':round(complexity_metrics_['long_sentence_ratio'],2)},
            'issues':dedupe_repetition_issues(issues)[:80],'suggestions':suggestions,'paragraph_feedback':' '.join(feedback),
            'linking_words':CONCLUSION_LINKS[target],'level_transitions':TRANSITIONS[target][:6],
            'highlights':([i for i in issues if 'start' in i and 'end' in i] + [s for s in suggestions if s.get('category')=='repetition' and 'start' in s and 'end' in s])[:100],
            'topic_relevance':relevance,'thesis':thesis,
            'detected_essay_type':essay_type.replace('_',' ').title() if essay_type else None,
            'target_vocabulary':target_vocab,'rules_triggered':rules,
            'rubric':predict_rubric_score(overall,raw_scores,rubric),
            'audit_pipeline':audit_pipeline(text,essay_title or '',essay_type,relevance,thesis,development,raw_scores,issues)}


@edu_bp.route('/')
def index(): return render_template('index.html')

@edu_bp.route('/edu-logo.png')
def edu_logo():
    from flask import send_from_directory
    return send_from_directory(BASE, 'edu-logo.png')

# NOTE: /api/analyze (the paid text-analysis endpoint) is intentionally NOT
# registered here. It's defined once, directly on the main Flask app in
# backend/app.py, because charging TSO coins requires the Supabase-backed
# users/sessions tables that this blueprint (SQLite-only, no session
# awareness) doesn't have access to. See app.py's edu_api_analyze_paid().
# The `analyze()` function above is imported from there and called directly.

@edu_bp.get('/api/health')
def health(): return jsonify({'server':True,'database':DB_PATH.exists(),'ai_required':False})

@edu_bp.get('/api/rubrics')
def rubrics(): return jsonify({'rubrics':[{'key':k,**v} for k,v in RUBRICS.items()]})

# Idea Map / Architecture Sketch — free, self-contained (no external AI call,
# no TSO coin cost). Builds a structural diagram from the essay's own text
# and an optional decorative sketch layer, both rendered as SVG locally.
@edu_bp.post('/api/idea-map')
def idea_map_endpoint():
    from .idea_map import generate_idea_map
    data = request.get_json(silent=True) or {}
    text = (data.get('text') or '').strip()
    title = (data.get('title') or data.get('essay_title') or '').strip()
    include_sketch = data.get('include_sketch', True)
    if not text:
        return jsonify({'ok': False, 'error': 'Write a paragraph first to generate an idea map.'}), 400
    if len(text) > 20000:
        return jsonify({'ok': False, 'error': 'Text is too long for the idea map.'}), 400
    result = generate_idea_map(text, essay_title=title, include_sketch=bool(include_sketch))
    return jsonify(result)

init_db()
