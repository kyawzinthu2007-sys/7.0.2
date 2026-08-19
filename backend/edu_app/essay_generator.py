"""Offline, non-AI essay generator ("humanize essay" mode).

Generates a full model essay for a given title/topic, essay type and CEFR
level entirely locally — no external AI call, no API key, no network
request. It works by:

  1. Extracting topic words from the title and expanding them into a
     related "topic family" (reusing the same family map the writing coach
     uses to check relevance), so the essay is actually about what the
     student typed rather than generic filler.
  2. Selecting a pool of essay-type-appropriate sentence templates (one set
     per task type: opinion, discussion, advantages/disadvantages, etc.)
     and filling them in with topic words and level-appropriate connectors.
  3. Randomly varying sentence openers, connectors, hedging phrases and
     synonym choices on every call, so two essays on the same title do not
     come out identical — this is the "humanize" pass that keeps the
     output from reading like a single fixed template.
  4. Trimming/padding paragraphs to land close to the requested word count.

This intentionally does not try to reproduce Gemini-quality prose. It
produces a structurally correct, on-topic, level-appropriate model essay
using the same linguistic resources (transitions, vocabulary bands) that
the rest of TSO Edu already uses for analysis, so the "Analyze" and
"Generate Essay" features stay internally consistent.
"""
import random
import re

from .writing_coach import TRANSITIONS, CONCLUSION_LINKS, normalize_topic

# Same topic-family expansion used by topic_relevance() in writing_coach.py,
# duplicated here (rather than imported) so this module has its own small,
# self-contained vocabulary bank per family for essay content generation.
TOPIC_FAMILIES = {
    'education': {
        'keywords': {'education', 'school', 'student', 'learning', 'teacher', 'university', 'study', 'exam', 'curriculum', 'classroom'},
        'nouns': ['students', 'teachers', 'schools', 'universities', 'school leaders', 'exam boards', 'young learners'],
        'benefits': ['improve academic performance', 'give students more confidence', 'prepare young people for future careers', 'make learning more accessible', 'help teachers identify individual needs'],
        'drawbacks': ['increase pressure on students', 'widen the gap between well-resourced and under-resourced schools', 'reduce time for practical or social skills', 'place extra strain on teachers', 'be difficult for some families to access'],
    },
    'technology': {
        'keywords': {'technology', 'digital', 'internet', 'online', 'computer', 'ai', 'artificial', 'smartphone', 'app'},
        'nouns': ['technology companies', 'internet users', 'smartphones', 'social media platforms', 'digital tools', 'online services', 'software developers'],
        'benefits': ['save people significant amounts of time', 'connect people across long distances', 'make information far easier to access', 'automate repetitive and time-consuming tasks', 'open up new opportunities for small businesses'],
        'drawbacks': ['reduce face-to-face interaction', 'raise serious concerns about privacy', 'make people overly dependent on devices', 'spread misinformation quickly', 'widen the gap between those with and without access'],
    },
    'environment': {
        'keywords': {'environment', 'climate', 'pollution', 'green', 'carbon', 'energy', 'nature', 'sustainability', 'recycling', 'wildlife'},
        'nouns': ['governments', 'local communities', 'industries', 'future generations', 'environmental agencies', 'residents'],
        'benefits': ['reduce harmful emissions', 'protect natural habitats for future generations', 'encourage more sustainable consumption habits', 'lower long-term energy costs', 'improve public health in urban areas'],
        'drawbacks': ['require significant upfront investment', 'be difficult to enforce consistently', 'place a heavier burden on lower-income households', 'take years to produce measurable results', 'meet resistance from established industries'],
    },
    'health': {
        'keywords': {'health', 'exercise', 'diet', 'medical', 'doctor', 'disease', 'fitness', 'hospital', 'wellbeing', 'nutrition'},
        'nouns': ['patients', 'healthcare workers', 'hospitals', 'public health systems', 'individuals', 'families'],
        'benefits': ['improve long-term physical wellbeing', 'reduce pressure on hospitals and clinics', 'help people manage stress more effectively', 'catch health problems earlier', 'encourage healthier daily habits'],
        'drawbacks': ['be expensive for many families to maintain', 'require lifestyle changes that are hard to sustain', 'not be equally accessible in every region', 'take time before any real benefit is felt', 'depend heavily on individual motivation'],
    },
    'transport': {
        'keywords': {'transport', 'traffic', 'bus', 'car', 'road', 'travel', 'commute', 'cycling', 'train'},
        'nouns': ['commuters', 'city planners', 'public transport networks', 'drivers', 'local authorities'],
        'benefits': ['reduce traffic congestion in busy cities', 'cut travel time for daily commuters', 'lower overall transport emissions', 'make city centres safer for pedestrians', 'give people more affordable travel options'],
        'drawbacks': ['require substantial public investment', 'be inconvenient for people living outside major cities', 'take considerable time to plan and build', 'face opposition from existing car users', 'need ongoing maintenance to remain reliable'],
    },
    'work': {
        'keywords': {'work', 'job', 'employee', 'employment', 'career', 'office', 'salary', 'workplace', 'remote', 'employer', 'home'},
        'nouns': ['employees', 'employers', 'companies', 'job seekers', 'the workforce', 'managers'],
        'benefits': ['give employees greater flexibility', 'improve overall productivity', 'reduce unnecessary commuting time', 'help companies attract wider talent', 'improve work-life balance'],
        'drawbacks': ['make teamwork more difficult to coordinate', 'blur the boundary between work and personal life', 'disadvantage employees without a suitable home setup', 'weaken informal workplace communication', 'be harder for managers to monitor fairly'],
    },
    'government': {
        'keywords': {'government', 'policy', 'public', 'state', 'law', 'tax', 'citizen', 'politics', 'regulation'},
        'nouns': ['governments', 'policymakers', 'taxpayers', 'local authorities', 'citizens', 'public institutions'],
        'benefits': ['create clearer standards for everyone to follow', 'protect vulnerable groups more effectively', 'improve accountability in public spending', 'provide more consistent public services', 'build greater public trust in institutions'],
        'drawbacks': ['be slow and costly to implement', 'face resistance from affected groups', 'be applied inconsistently across regions', 'require careful long-term monitoring', 'place additional strain on public budgets'],
    },
    'crime': {
        'keywords': {'crime', 'criminal', 'police', 'prison', 'punishment', 'illegal', 'safety'},
        'nouns': ['the police', 'local communities', 'the justice system', 'offenders', 'victims'],
        'benefits': ['deter potential offenders', 'make communities feel safer', 'reduce repeat offending over time', 'improve public confidence in law enforcement', 'address the root causes of criminal behaviour'],
        'drawbacks': ['be expensive to fund adequately', 'take years to show measurable results', 'risk unfairly affecting certain groups', 'not address the underlying social causes', 'require close, ongoing oversight'],
    },
    'media': {
        'keywords': {'media', 'news', 'television', 'social', 'advertising', 'journalism', 'newspaper', 'broadcasting'},
        'nouns': ['news organisations', 'the public', 'advertisers', 'journalists', 'media companies'],
        'benefits': ['keep the public better informed', 'give a wider range of voices a platform', 'hold powerful institutions accountable', 'make information more immediately accessible', 'encourage open public debate'],
        'drawbacks': ['spread unverified information quickly', 'be driven more by attention than accuracy', 'reduce trust in mainstream reporting', 'expose audiences to biased content', 'blur the line between fact and opinion'],
    },
    'family': {
        'keywords': {'family', 'parent', 'child', 'children', 'marriage', 'household', 'upbringing'},
        'nouns': ['parents', 'children', 'families', 'households', 'young people'],
        'benefits': ['strengthen family relationships', 'give children a greater sense of stability', 'allow parents more time with their children', 'support healthier emotional development', 'ease pressure on busy households'],
        'drawbacks': ['add financial pressure on families', 'be difficult to balance with work commitments', 'vary widely depending on individual circumstances', 'require consistent effort to maintain', 'not suit every family situation equally'],
    },
}

GENERIC_FAMILY = {
    'nouns': ['individuals', 'communities', 'organisations', 'policymakers', 'society as a whole'],
    'benefits': ['produce clear practical benefits', 'save valuable time and resources', 'improve outcomes for the people involved', 'create new opportunities', 'address a genuine and growing need'],
    'drawbacks': ['bring some notable drawbacks', 'be difficult to implement fairly', 'require careful long-term planning', 'not suit every situation equally', 'take time before real benefits appear'],
}

HEDGES = ['can', 'may', 'is likely to', 'can often', 'in many cases can']

# TRANSITIONS in writing_coach.py mixes true sentence-linking adverbs
# ("however", "furthermore") with subordinating conjunctions ("because",
# "while", "first") that are grammatical mid-clause but not as a
# standalone "Connector, ..." sentence opener. Keep our own filtered pool
# per level so every generated connector sentence is grammatical.
SAFE_CONNECTORS = {
    'A1': ['Also', 'And', 'So'],
    'A2': ['Also', 'However', 'For example'],
    'B1': ['However', 'Therefore', 'In addition', 'As a result', 'For example'],
    'B2': ['Furthermore', 'In addition', 'As a result', 'Nevertheless', 'For instance'],
    'C1': ['Moreover', 'Conversely', 'Consequently', 'By contrast', 'In light of this'],
    'C2': ['Nevertheless', 'Accordingly', 'Conversely', 'By the same token', 'Notwithstanding this'],
}
OPENERS_INTRO = [
    "In recent years, {topic_phrase} has become an increasingly debated issue.",
    "{topic_phrase} is a subject that continues to attract widespread attention and disagreement.",
    "There is growing discussion around {topic_phrase} in modern society.",
    "{topic_phrase} has become a significant topic for {actor} in recent times.",
    "The question of {topic_phrase} is one that affects {actor} in different ways.",
]
OPENERS_BODY = [
    "One of the main reasons for this is that",
    "A further point worth considering is that",
    "It is also important to note that",
    "Another significant factor is that",
    "This can be explained by the fact that",
]


def _title_phrase(title):
    """Turn a raw title into a short lowercase noun-ish phrase for reuse in
    generated sentences, e.g. "The impact of technology on education" ->
    "the impact of technology on education" (used as-is, it's already a
    noun phrase). Falls back to a safe generic phrase ("this policy" /
    "this practice" / "this topic") for titles phrased as a question or a
    full clause (e.g. "Should schools ban homework?", "Governments do more
    to protect the environment") — splicing those verb-bearing titles into
    a noun-phrase slot ("I believe that schools ban homework may...")
    produces ungrammatical sentences, so those are deliberately not spliced
    in and a generic noun phrase is used instead."""
    t = re.sub(r'[?!.]+$', '', title or '').strip()
    if not t:
        return "this topic"
    is_question = bool(re.match(r'^(should|do|does|is|are|can|will|why|how|what)\b', t, flags=re.I))
    # A body of text still reads as a clause (subject + finite verb) rather
    # than a noun phrase if, after the leading question/aux word and any
    # article, the next content word is a common finite verb form. This is
    # a lightweight heuristic (no POS tagger available offline) but catches
    # the two failure patterns seen in testing: "schools ban homework" and
    # "governments do more to protect the environment".
    rest = t
    if is_question:
        rest = re.sub(r'^(should|do|does|is|are|can|will|why|how|what)\s+', '', t, flags=re.I)
        rest = re.sub(r'^(is|are|does|do|can|will)\s+', '', rest, flags=re.I)
    words_in_rest = rest.split()
    finite_verbs = {'ban', 'do', 'does', 'make', 'help', 'protect', 'improve', 'reduce', 'increase',
                    'stop', 'allow', 'require', 'need', 'affect', 'cause', 'solve', 'change', 'support',
                    'harm', 'benefit', 'damage', 'encourage', 'discourage', 'limit', 'promote'}
    has_finite_verb = any(w.lower().rstrip('.,') in finite_verbs for w in words_in_rest[1:3])
    looks_like_clause = is_question or has_finite_verb or len(words_in_rest) > 9
    if looks_like_clause:
        policy_signal_words = {'ban', 'law', 'policy', 'government', 'governments', 'should', 'regulate', 'tax'}
        low_title = t.lower()
        if any(w in low_title.split() for w in policy_signal_words):
            return "this policy"
        return "this topic"
    out = t[0].lower() + t[1:] if t else t
    return out or "this topic"


def _detect_family(title):
    tw = normalize_topic(title or '')
    best, best_overlap = None, 0
    for name, data in TOPIC_FAMILIES.items():
        overlap = len(tw & data['keywords'])
        if overlap > best_overlap:
            best, best_overlap = name, overlap
    return TOPIC_FAMILIES[best] if best else GENERIC_FAMILY


def _pick(seq, rng, k=None):
    if k is None:
        return rng.choice(seq)
    return rng.sample(seq, min(k, len(seq)))


def _connectors(level, rng, kind='mid'):
    pool = SAFE_CONNECTORS.get(level, SAFE_CONNECTORS['B2'])
    return rng.choice(pool)


def _conclusion_opener(level, rng):
    pool = CONCLUSION_LINKS.get(level, CONCLUSION_LINKS['B2'])
    return rng.choice(pool)


def _build_intro(title, essay_type, family, level, rng, actor, has_position):
    topic_phrase = _title_phrase(title)
    opener = rng.choice(OPENERS_INTRO).format(topic_phrase=topic_phrase, actor=actor)
    stance_by_type = {
        'opinion': [
            f"I strongly believe that {topic_phrase} {rng.choice(HEDGES)} bring real benefits when it is approached carefully.",
            f"In my opinion, {topic_phrase} is, on balance, a positive development, although it is not without concerns.",
        ],
        'discussion': [
            f"This essay will examine both sides of the debate before presenting a balanced conclusion on {topic_phrase}.",
            f"There are convincing arguments on both sides of this debate, and this essay will consider each in turn.",
        ],
        'advantages_disadvantages': [
            f"This essay will explore the main advantages and disadvantages of {topic_phrase} before reaching a conclusion.",
            f"While {topic_phrase} offers several clear benefits, it also raises some legitimate concerns worth examining.",
        ],
        'problem_solution': [
            f"This essay will outline the main causes of this problem and suggest some practical solutions.",
            f"Several factors contribute to this issue, and a number of realistic measures could help address it.",
        ],
        'two_part': [
            f"This essay will answer both parts of the question by examining {topic_phrase} in detail.",
            f"There are several reasons behind this trend, and it brings both opportunities and challenges.",
        ],
        'cause_effect': [
            f"This essay will consider the main causes of this trend as well as its most significant effects.",
            f"A number of interconnected factors help to explain why this trend has emerged, along with its consequences.",
        ],
        'positive_negative': [
            f"On balance, I would argue that {topic_phrase} represents a largely positive development for {actor}.",
            f"While {topic_phrase} brings clear advantages, whether it is ultimately positive depends on how it is managed.",
        ],
    }
    stance = rng.choice(stance_by_type.get(essay_type, stance_by_type['opinion']))
    return f"{opener} {stance}"


def _build_body_paragraph(kind, family, level, rng, topic_phrase, actor, para_index, used_points):
    """kind: 'benefit' or 'drawback' or 'cause' or 'solution'.
    used_points avoids picking the same supporting point twice within one essay
    (e.g. two 'cause' paragraphs in a problem_solution essay)."""
    connector = _connectors(level, rng)
    body_opener = rng.choice(OPENERS_BODY)
    pool_key = 'drawbacks' if kind in ('drawback', 'cause', 'cause2') else 'benefits'
    available = [p for p in family[pool_key] if p not in used_points] or family[pool_key]
    point = rng.choice(available)
    used_points.add(point)
    if kind == 'benefit':
        sent1 = f"{body_opener} {topic_phrase} can {point}, which directly benefits {actor}."
        sent2 = f"{connector}, this kind of improvement tends to have a positive knock-on effect over time."
        sent3 = f"For example, {actor} who experience this change often report noticeably better outcomes than before."
    elif kind == 'drawback':
        sent1 = f"{body_opener} {topic_phrase} can also {point}, which is a genuine concern for {actor}."
        sent2 = f"{connector}, this drawback should not be dismissed simply because the overall trend is positive."
        sent3 = f"Without careful planning, this issue could outweigh some of the benefits described above."
    elif kind == 'cause':
        sent1 = f"{body_opener} rapid change in this area can {point}, which helps explain why the problem has grown."
        sent2 = f"{connector}, {actor} are often unable to adapt quickly enough to keep pace with these changes."
        sent3 = "As a result, the underlying issue tends to become more difficult to manage over time."
    elif kind == 'cause2':
        sent1 = f"A second, related factor is that a lack of coordinated planning can {point}."
        sent2 = f"{connector}, this makes the problem harder to resolve through small, isolated changes alone."
        sent3 = f"Left unaddressed, this factor tends to reinforce the difficulties {actor} already face."
    else:  # solution
        sent1 = f"{body_opener} targeted measures could help {actor} {point}."
        sent2 = f"{connector}, clear guidelines and adequate funding would make such measures considerably more effective."
        sent3 = "If implemented consistently, this approach could produce a measurable improvement within a reasonable timeframe."
    return f"{sent1} {sent2} {sent3}"


def _build_conclusion(title, essay_type, family, level, rng):
    topic_phrase = _title_phrase(title)
    opener = _conclusion_opener(level, rng)
    by_type = {
        'opinion': f"{opener} I maintain my view that {topic_phrase} is largely beneficial, provided that any risks are properly managed.",
        'discussion': f"{opener} both perspectives have merit, but a balanced approach that considers the concerns on each side is the most realistic way forward.",
        'advantages_disadvantages': f"{opener} the advantages of {topic_phrase} appear to outweigh the disadvantages, particularly when appropriate safeguards are in place.",
        'problem_solution': f"{opener} addressing this problem will require sustained effort, but the solutions outlined above offer a realistic starting point.",
        'two_part': f"{opener} {topic_phrase} brings both opportunities and challenges, and the right response depends on the specific context.",
        'cause_effect': f"{opener} the causes described above are closely linked to the effects that follow, and addressing them early would limit further damage.",
        'positive_negative': f"{opener} {topic_phrase} is, on balance, a positive development, although its success ultimately depends on how well it is managed.",
    }
    return by_type.get(essay_type, by_type['opinion'])



def _generate_myanmar_essay(title, essay_type='opinion', level='B2', target_words=250, seed=None):
    """Deterministic Myanmar-language model essay generator.
    This is intentionally local/offline and returns Burmese prose suitable for
    the same Edu editor. Burmese does not use spaces between every word, so
    target_words is treated as an approximate token/segment target.
    """
    rng = random.Random(seed)
    title = (title or '').strip() or "ဤအကြောင်းအရာ"
    type_openers = {
        'opinion': "ဤအကြောင်းအရာနှင့် ပတ်သက်၍ ကျွန်ုပ်အမြင်အရ အကျိုးကျေးဇူးများနှင့် အခက်အခဲများကို ချိန်ဆပြီး ရှင်းလင်းစွာ သုံးသပ်သင့်သည်။",
        'discussion': "ဤကိစ္စတွင် အမြင်နှစ်ဖက်စလုံးကို မျှတစွာ စဉ်းစားရန် လိုအပ်ပြီး နောက်ဆုံးတွင် အကြောင်းပြချက်ရှိသော သဘောထားတစ်ရပ်ကို ချမှတ်နိုင်သည်။",
        'advantages_disadvantages': "ဤအကြောင်းအရာတွင် အားသာချက်များနှင့် အားနည်းချက်များ နှစ်မျိုးစလုံး ရှိသောကြောင့် အကျိုးဆက်များကို သေချာစွာ ချိန်ဆသင့်သည်။",
        'problem_solution': "ဤပြဿနာ၏ အကြောင်းရင်းများကို နားလည်ပြီး လက်တွေ့ကျသော ဖြေရှင်းနည်းများကို အဆင့်ဆင့် စဉ်းစားရန် လိုအပ်သည်။",
        'two_part': "ဤမေးခွန်းကို ဖြေဆိုရာတွင် အပိုင်းနှစ်ပိုင်းစလုံးကို သီးခြားစီ စဉ်းစားပြီး ဆက်စပ်မှုရှိသော အကြောင်းပြချက်များဖြင့် ရှင်းပြသင့်သည်။",
        'cause_effect': "ဤအကြောင်းအရာကို နားလည်ရန် အဓိကအကြောင်းရင်းများနှင့် ဖြစ်ပေါ်လာနိုင်သည့် အကျိုးဆက်များကို ခွဲခြမ်းစိတ်ဖြာရန် လိုအပ်သည်။",
        'positive_negative': "ဤဖွံ့ဖြိုးတိုးတက်မှုသည် လူတစ်ဦးချင်းနှင့် လူ့အဖွဲ့အစည်းအပေါ် မည်သို့သက်ရောက်သည်ကို အပြုသဘောနှင့် အနုတ်သဘော နှစ်ဖက်စလုံးမှ သုံးသပ်သင့်သည်။",
    }
    transitions = ["ထို့အပြင်", "သို့သော်", "ထို့ကြောင့်", "အခြားတစ်ဖက်တွင်", "အထူးသဖြင့်", "အဆုံးတွင်"]
    bodies = [
        f"ပထမအချက်အနေဖြင့် {title} သည် နေ့စဉ်ဘဝနှင့် ပညာရေး၊ အလုပ်အကိုင် သို့မဟုတ် လူမှုဘဝတို့တွင် ထင်ရှားသော သက်ရောက်မှုရှိနိုင်သည်။ မှန်ကန်စွာ အသုံးချပါက အချိန်ကို ချွေတာနိုင်ပြီး သတင်းအချက်အလက်နှင့် အခွင့်အလမ်းများကို ပိုမိုလွယ်ကူစွာ ရရှိစေနိုင်သည်။",
        f"{rng.choice(transitions)} အကျိုးကျေးဇူးများရှိသကဲ့သို့ စိန်ခေါ်မှုများလည်း ရှိနိုင်သည်။ စနစ်တကျ မစီမံပါက အချိန်ကုန်ဆုံးမှု၊ မညီမျှမှု သို့မဟုတ် မလိုလားအပ်သော အကျိုးဆက်များ ဖြစ်ပေါ်လာနိုင်သည်။ ထို့ကြောင့် တာဝန်ရှိစွာ အသုံးပြုခြင်းနှင့် သင့်လျော်သော စည်းမျဉ်းများထားရှိခြင်းသည် အရေးကြီးသည်။",
        f"ထို့အပြင် လူငယ်များနှင့် ကျောင်းသားများအတွက် ဤအကြောင်းအရာကို ဝေဖန်စဉ်းစားနိုင်စွမ်းဖြင့် လေ့လာခြင်းက အကျိုးရှိသည်။ မတူညီသော အမြင်များကို နားထောင်ပြီး အထောက်အထားနှင့် ကိုက်ညီသော ဆုံးဖြတ်ချက်ကို ချမှတ်သင့်သည်။",
    ]
    conclusion = f"အနှစ်ချုပ်အားဖြင့် {title} သည် အခွင့်အလမ်းများနှင့် စိန်ခေါ်မှုများကို တစ်ပြိုင်နက်တည်း ဖြစ်စေနိုင်သော အကြောင်းအရာတစ်ရပ် ဖြစ်သည်။ သင့်လျော်သော စီမံခန့်ခွဲမှု၊ ပညာပေးမှုနှင့် တာဝန်ယူမှုတို့ဖြင့် ကောင်းကျိုးများကို တိုးမြှင့်ပြီး အားနည်းချက်များကို လျှော့ချနိုင်မည်ဟု ယုံကြည်သည်။"
    paras=[type_openers.get(essay_type,type_openers['opinion']), *bodies, conclusion]
    # Add useful supporting sentences until roughly the requested size.
    extras=[
        "ယင်းအချက်သည် အခြေအနေတစ်ခုနှင့်တစ်ခု မတူညီနိုင်သောကြောင့် ဒေသအလိုက် လိုအပ်ချက်များကိုလည်း ထည့်သွင်းစဉ်းစားသင့်သည်။",
        "အထောက်အထားများကို စစ်ဆေးပြီး အကျိုးရှိသော နည်းလမ်းများကို ရွေးချယ်ခြင်းက ပိုမိုကောင်းမွန်သော ရလဒ်ကို ဖြစ်စေနိုင်သည်။",
        "မိသားစု၊ ကျောင်းနှင့် လူမှုအသိုင်းအဝိုင်းတို့ ပူးပေါင်းပါဝင်ပါက အပြောင်းအလဲကို ပိုမိုတည်ငြိမ်စွာ ဆောင်ရွက်နိုင်သည်။",
        "ရေရှည်တွင် ပညာရေးနှင့် အသိပညာမြှင့်တင်မှုသည် ဤကိစ္စကို ဖြေရှင်းရာတွင် အရေးပါသော အခြေခံတစ်ရပ် ဖြစ်လာမည်။",
    ]
    def count_units(parts):
        return sum(len(re.findall(r'[\u1000-\u109F]+', x)) for x in parts)
    guard=0
    while count_units(paras) < target_words and guard < len(extras)*2:
        paras[1 + guard % len(bodies)] += " " + extras[guard % len(extras)]
        guard += 1
    return {"title": title, "essay": "\n\n".join(paras), "engine": "offline-myanmar"}


def _generate_custom_edu_essay(title, essay_type, level, target_words, language='en', mode='essay', seed=None):
    """Generate the four school essay types plus Debate mode locally."""
    rng = random.Random(seed)
    title = (title or '').strip() or ("ဤအကြောင်းအရာ" if language == 'my' else "This topic")
    if language == 'my':
        intros = {
            'descriptive': f"ဤစာစီစာကုံးတွင် {title} အကြောင်းကို အသေးစိတ် သရုပ်ဖော်တင်ပြမည်ဖြစ်သည်။",
            'process': f"{title} နှင့် သက်ဆိုင်သော ဖြစ်စဉ်ကို အဆင့်ဆင့် ရှင်းလင်းတင်ပြရန် လိုအပ်သည်။",
            'expository': f"{title} ကို နားလည်နိုင်ရန် အဓိပ္ပာယ်၊ အကြောင်းရင်းနှင့် အရေးပါမှုများကို ဖွင့်ဆိုရှင်းပြမည်ဖြစ်သည်။",
            'argumentative': f"{title} နှင့် ပတ်သက်၍ အဆိုနှင့် အကြောင်းပြချက်များကို အထောက်အထားဖြင့် တင်ပြမည်ဖြစ်သည်။",
        }
        if mode == 'debate':
            intros = {'debate': f"{title} နှင့် ပတ်သက်၍ အဆိုဘက်နှင့် အချေဘက် အမြင်နှစ်ရပ်ကို မျှတစွာ တင်ပြပြီး အကြောင်းပြချက်များဖြင့် သုံးသပ်မည်ဖြစ်သည်။"}
        intro = intros.get('debate' if mode == 'debate' else essay_type, intros.get('argumentative'))
        bodies = [
            f"ပထမအချက်အနေဖြင့် {title} သည် လူတစ်ဦးချင်း၊ ကျောင်းသားများနှင့် လူမှုအသိုင်းအဝိုင်းအပေါ် သက်ရောက်မှုရှိနိုင်သည်။ အခြေအနေကို သေချာစွာ လေ့လာပါက အရေးကြီးသော အချက်များကို နားလည်နိုင်သည်။",
            f"ထို့အပြင် {title} ၏ အကျိုးကျေးဇူးများကို စဉ်းစားသကဲ့သို့ အခက်အခဲများနှင့် ကန့်သတ်ချက်များကိုလည်း ထည့်သွင်းစဉ်းစားသင့်သည်။ အထောက်အထားနှင့် လက်တွေ့အခြေအနေကို အခြေခံ၍ ဆုံးဖြတ်ခြင်းက ပိုမိုသင့်လျော်သည်။",
            f"အခြားတစ်ဖက်တွင် မတူညီသော အမြင်များ ရှိနိုင်သောကြောင့် အဆိုနှင့် အချေ နှစ်ဖက်စလုံးကို နားထောင်ပြီး အကြောင်းပြချက်ခိုင်လုံမှုကို နှိုင်းယှဉ်သင့်သည်။",
        ]
        conclusion = f"အနှစ်ချုပ်အားဖြင့် {title} ကို တစ်ဖက်တည်းမှ မကြည့်ဘဲ အကြောင်းအချက်များနှင့် အထောက်အထားများကို ချိန်ဆ၍ သုံးသပ်သင့်သည်။"
    else:
        intros = {
            'descriptive': f"This essay describes {title} by examining its main features, setting and effects in a clear and organised way.",
            'process': f"This essay explains the process connected with {title} in a logical sequence, from the starting point to the final outcome.",
            'expository': f"This essay explains {title} by defining the issue, examining its causes and effects, and clarifying why it matters.",
            'argumentative': f"This essay presents a clear position on {title} and supports it with reasons, examples and consideration of an opposing view.",
        }
        if mode == 'debate':
            intro = f"This debate examines {title} from both the supporting and opposing positions before reaching a reasoned conclusion."
            bodies = [
                f"Supporters argue that {title} can bring practical benefits and create meaningful opportunities. This position is strengthened when the available evidence shows clear advantages.",
                f"However, opponents point out that {title} may also create limitations, costs or unintended consequences. These concerns should not be dismissed when judging the overall issue.",
                f"On balance, the strongest position is one that compares both sides carefully and distinguishes strong evidence from unsupported claims.",
            ]
            conclusion = f"In conclusion, {title} should be judged through a balanced comparison of the arguments for and against it."
        else:
            intro = intros.get(essay_type, intros['argumentative'])
            bodies = [
                f"One important aspect of {title} is its direct effect on individuals and communities. Clear examples can help explain why this issue deserves attention.",
                f"Furthermore, the wider consequences of {title} should be considered rather than focusing only on its immediate effects. Different circumstances can lead to different outcomes.",
                f"Another useful perspective is to examine the issue from more than one angle. A balanced explanation is more convincing when it recognises limitations as well as strengths.",
            ]
            conclusion = f"In conclusion, {title} should be understood through clear explanation, relevant examples and careful consideration of its wider implications."
    paras=[intro]+bodies+[conclusion]
    extras = ([
        "ဤအချက်သည် အခြေအနေအလိုက် ကွဲပြားနိုင်သောကြောင့် လက်တွေ့လိုအပ်ချက်များကိုလည်း ထည့်သွင်းစဉ်းစားသင့်သည်။",
        "ပညာရေးနှင့် လူမှုအသိုင်းအဝိုင်း ပူးပေါင်းပါဝင်ပါက ရလဒ်ကောင်းများ ရရှိနိုင်သည်။",
    ] if language=='my' else [
        "This point can vary according to context, so practical circumstances should also be considered.",
        "Education and cooperation between schools, families and communities can improve the final outcome.",
    ])
    def units():
        return sum(len(re.findall(r'[\u1000-\u109F]+',p)) if language=='my' else len(p.split()) for p in paras)
    guard=0
    while units() < int(target_words)*0.75 and guard < 6:
        paras[1 + guard%len(bodies)] += " " + extras[guard%len(extras)]
        guard += 1
    return {"title": title, "essay": "\n\n".join(paras), "engine": "offline", "mode": mode}

def generate_essay_offline(title, essay_type='opinion', level='B2', target_words=250, seed=None, language='en', mode='essay'):
    """Build a complete model essay locally, with no AI call.

    Returns a dict: {"title": str, "essay": str, "engine": "offline"}.
    Randomised per call (unless a seed is given) so repeated generations on
    the same title are not identical — this is the "humanize" variation
    pass that keeps output from reading like one fixed canned template.
    """
    language = 'my' if str(language or 'en').lower().startswith('my') else 'en'
    if mode == 'debate' or essay_type in {'descriptive','process','expository','argumentative'}:
        return _generate_custom_edu_essay(title, essay_type=essay_type, level=level, target_words=target_words, language=language, mode=mode, seed=seed)
    if language == 'my':
        return _generate_myanmar_essay(title, essay_type=essay_type, level=level, target_words=target_words, seed=seed)
    rng = random.Random(seed)
    title = (title or '').strip() or "This issue"
    essay_type = essay_type if essay_type else 'opinion'
    level = (level or 'B2').upper()
    target_words = max(120, min(500, int(target_words or 250)))

    family = _detect_family(title)
    topic_phrase = _title_phrase(title)
    # Pick one actor for the whole essay (not a fresh one per paragraph) so
    # the essay consistently refers to the same group throughout, and avoid
    # any noun that duplicates a word already in the topic phrase itself
    # (e.g. topic "governments do more..." picking actor "governments" would
    # produce "...which directly benefits governments").
    topic_words = set(topic_phrase.lower().split())
    actor_candidates = [n for n in family['nouns'] if not (set(n.lower().split()) & topic_words)] or family['nouns']
    actor = rng.choice(actor_candidates)

    intro = _build_intro(title, essay_type, family, level, rng, actor, has_position=True)

    if essay_type == 'problem_solution':
        kinds = ['cause', 'cause2', 'solution']
    elif essay_type in ('advantages_disadvantages', 'discussion', 'two_part', 'positive_negative'):
        kinds = ['benefit', 'drawback']
    elif essay_type == 'cause_effect':
        kinds = ['cause', 'drawback']
    else:  # opinion
        kinds = ['benefit', 'drawback']

    body_paragraphs = []
    used_points = set()
    for i, kind in enumerate(kinds):
        body_paragraphs.append(
            _build_body_paragraph(kind, family, level, rng, topic_phrase, actor, i, used_points)
        )

    conclusion = _build_conclusion(title, essay_type, family, level, rng)

    paragraphs = [intro] + body_paragraphs + [conclusion]

    # Adjust length toward target_words: add or trim a supporting sentence
    # in the longest body paragraph rather than truncating mid-sentence.
    def word_count(paras):
        return sum(len(p.split()) for p in paras)

    extra_sentences = [
        f"This is particularly true given how quickly circumstances can change for {actor}.",
        "Public opinion on this matter also continues to shift as new evidence emerges.",
        "Different countries and communities have approached this issue in noticeably different ways.",
        "The long-term impact will likely depend on decisions made over the next few years.",
        f"{actor.capitalize()} who are directly affected often have strong and differing views on the matter.",
        "Recent research suggests that the situation is likely to keep evolving over the coming decade.",
        "It is also worth considering how much circumstances can vary from one context to another.",
        "Ultimately, striking the right balance is likely to require ongoing review rather than a single fixed policy.",
    ]
    used_extras = set()
    guard = 0
    while word_count(paragraphs) < target_words - 15 and guard < len(extra_sentences):
        available = [s for s in extra_sentences if s not in used_extras]
        if not available:
            break
        idx = 1 + (guard % max(1, len(body_paragraphs)))
        choice = rng.choice(available)
        used_extras.add(choice)
        paragraphs[idx] = paragraphs[idx] + " " + choice
        guard += 1

    guard = 0
    while word_count(paragraphs) > target_words + 25 and guard < 6:
        # Trim the last sentence of the longest body paragraph.
        idx = max(range(1, len(paragraphs) - 1), key=lambda i: len(paragraphs[i].split()))
        sents = re.split(r'(?<=[.!?])\s+', paragraphs[idx])
        if len(sents) > 2:
            paragraphs[idx] = ' '.join(sents[:-1])
        guard += 1

    essay_text = "\n\n".join(paragraphs)
    clean_title = title[0].upper() + title[1:] if title else title
    return {"title": clean_title, "essay": essay_text, "engine": "offline"}
