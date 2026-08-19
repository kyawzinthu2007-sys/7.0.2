"""
TSO Edu — Myanmar အဆိုအချေ engine.
Offline, deterministic and aligned with the four Myanmar debate/အဆိုအချေ
patterns supplied for TSO Edu:
A) အကြောင်းအရာနှစ်ခု နှစ်ဖက်မျှ
B) အကြောင်းအရာတစ်ခု ကျိုး/ပြစ် မျှ
C) အကြောင်းအရာတစ်ခု တစ်ဖက်အလေးကဲ
D) အကြောင်းအရာတစ်ခု နှိုင်းယှဉ်ဘက်အများ
The engine classifies a proposition, determines a support/opposition stance,
checks the recommended 4-paragraph architecture, and returns concrete
strengths/weaknesses for generation and analysis. No external AI is required.
"""
import re

TYPE_LABELS = {
    "balanced_two_sided": "အကြောင်းအရာနှစ်ခု နှစ်ဖက်မျှအဆို",
    "balanced_pro_con": "အကြောင်းအရာတစ်ခု ကျိုး/ပြစ်မျှအဆို",
    "one_sided": "အကြောင်းအရာတစ်ခု တစ်ဖက်အလေးကဲအဆို",
    "comparative_many": "အကြောင်းအရာတစ်ခု နှိုင်းယှဉ်ဘက်အများအဆို",
}
STANCE_WORDS = {
    "support": ["ထောက်ခံ", "သဘောတူ", "ကောင်းသည်", "အကျိုးရှိ", "သာလွန်", "အလှဆုံး", "အကောင်းဆုံး", "ပို၍"],
    "oppose": ["ကန့်ကွက်", "သဘောမတူ", "မကောင်း", "အပြစ်", "အားနည်း", "မသင့်", "မဖြစ်သင့်"],
}
COMPARATIVE = ["အကောင်းဆုံး", "အလှဆုံး", "အကောင်းမွန်ဆုံး", "အများဆုံး", "စိတ်ဝင်စားစရာအကောင်းဆုံး"]
ONE_SIDED = ["ပညာနှင့်တူသော", "ကျေးဇူးသိတတ်ခြင်း", "လူ့ယဉ်ကျေးမှု", "မရှိ", "မတန်", "အရေးကြီးသည်", "လိုအပ်သည်"]
BALANCED = ["ထက်", "ဖြစ်ရခြင်းသည်ကောင်း", "ကောင်းသည်", "မကောင်း", "အကျိုး", "အပြစ်", "ကောင်းကျိုး", "ဆိုးကျိုး"]

def classify_proposition(title):
    t = (title or "").strip()
    if any(x in t for x in COMPARATIVE):
        return "comparative_many"
    if any(x in t for x in ONE_SIDED) and not any(x in t for x in ["ထက်", "အကောင်းဆုံး", "အလှဆုံး"]):
        return "one_sided"
    # "A ထက် B" can be a two-sided comparison when neither superlative is present.
    if "ထက်" in t:
        return "balanced_two_sided"
    if any(x in t for x in BALANCED):
        return "balanced_pro_con"
    return "balanced_two_sided"

def detect_stance(text, title=""):
    t = (text or "") + " " + (title or "")
    sup = sum(t.count(x) for x in STANCE_WORDS["support"])
    opp = sum(t.count(x) for x in STANCE_WORDS["oppose"])
    if sup == opp == 0:
        return "support"
    return "support" if sup >= opp else "oppose"

def _paras(text):
    p = [x.strip() for x in re.split(r"\n\s*\n", text.strip()) if x.strip()]
    if len(p) >= 4:
        return p
    # Myanmar full stops are useful fallback paragraph boundaries.
    s = [x.strip() for x in re.split(r"(?<=[။!?])\s*", text.strip()) if x.strip()]
    if not s:
        return p
    n = len(s)
    size = max(1, (n + 3) // 4)
    return [" ".join(s[i:i+size]) for i in range(0, n, size)]

def analyze_debate(text, title=""):
    text = (text or "").strip()
    kind = classify_proposition(title)
    stance = detect_stance(text, title)
    ps = _paras(text)
    score = 0
    issues = []
    strengths = []
    weaknesses = []
    if len(ps) == 4:
        score += 25
        strengths.append("စာပိုဒ် ၄ ပိုဒ်ပါဝင်၍ နိဒါန်း–စာကိုယ်–နိဂုံး ပုံစံကို လိုက်နာထားနိုင်သည်။")
    else:
        weaknesses.append(f"အဆိုအချေအတွက် အကြံပြုထားသော စာပိုဒ် ၄ ပိုဒ်အစား {len(ps)} ပိုဒ်သာ တွေ့ရသည်။")
        issues.append({"type":"structure","message":"နိဒါန်း၊ စာကိုယ်(၂ပိုဒ်)၊ နိဂုံး စာပိုဒ် ၄ ပိုဒ်ဖြင့် ပြန်လည်ဖွဲ့စည်းပါ။"})
    if stance:
        score += 15
        strengths.append("မိမိရပ်တည်ချက်ကို စောစီးစွာ ဖော်ပြထားနိုင်သည်ဟု engine က တွေ့ရှိသည်။")
    else:
        weaknesses.append("ထောက်ခံ/ကန့်ကွက် ရပ်တည်ချက် မရှင်းလင်းပါ။")
    for p in ps:
        if any(x in p for x in ["အကြောင်းမှာ","ထို့ကြောင့်","သို့သော်","အဘယ်ကြောင့်ဆိုသော်","ဥပမာ"]):
            score += 5
    # Type-specific rubric from the supplied rules.
    if kind == "balanced_two_sided":
        if len(ps) >= 4:
            strengths.append("နှစ်ဖက်မျှအဆိုဖြစ်သောကြောင့် မိမိရပ်တည်သောဘက်နှင့် မရပ်တည်သောဘက်ကို နှိုင်းယှဉ်တင်ပြနိုင်သည်။")
        if not any(x in text for x in STANCE_WORDS["oppose"]):
            weaknesses.append("မိမိမရပ်တည်သောဘက်၏ အားနည်းချက်ကို သီးခြားဖော်ပြထားခြင်း နည်းပါးသည်။")
    elif kind == "balanced_pro_con":
        if any(x in text for x in ["အကျိုး", "ကောင်းကျိုး", "အပြစ်", "ဆိုးကျိုး"]):
            strengths.append("အကျိုးနှင့်အပြစ် နှစ်ဖက်ကို ထည့်သွင်းစဉ်းစားထားသည်။")
        else:
            weaknesses.append("အကျိုး/အပြစ် နှစ်ဖက်စလုံးကို ထင်ရှားစွာ မဖော်ပြသေးပါ။")
    elif kind == "one_sided":
        if stance == "support":
            strengths.append("တစ်ဖက်အလေးကဲအဆိုကို ထောက်ခံသည့်ဘက်မှ အားသာချက်များကို အဓိကထားတင်ပြရန် သင့်တော်သည်။")
        else:
            weaknesses.append("တစ်ဖက်အလေးကဲအဆိုကို ကန့်ကွက်ရေးသားခြင်းသည် မူရင်းစနစ်အရ မသင့်လျော်နိုင်သည်။")
    elif kind == "comparative_many":
        if stance == "support":
            strengths.append("ထောက်ခံလျှင် အဆိုက ဖော်ပြသော အရာ၏ ကောင်းကွက်များကို အဓိကထားရန် သင့်တော်သည်။")
        else:
            strengths.append("ကန့်ကွက်လျှင် နှိုင်းယှဉ်ဖက်အခြားအရာများ၏ ကောင်းကွက်များကို ဖော်ထုတ်နိုင်သည်။")
    score = min(100, score + min(20, len(strengths)*5))
    if not issues:
        issues.append({"type":"structure","message":"အဆိုအချေ၏ အဓိကအချက်များကို စနစ်တကျ တင်ပြထားသည်။"})
    return {
        "ok": True, "mode":"debate", "proposition_type":kind,
        "proposition_type_label":TYPE_LABELS[kind], "stance":stance,
        "stance_label":"ထောက်ခံ" if stance=="support" else "ကန့်ကွက်",
        "score":score, "paragraph_count":len(ps),
        "strengths":strengths[:6], "weaknesses":weaknesses[:6],
        "issues":issues[:10],
        "recommended_structure": [
            "၁။ နိဒါန်း — အဆို၏အဓိပ္ပါယ်နှင့် မိမိရပ်တည်ချက်ကို မိတ်ဆက်ပါ။",
            "၂။ စာကိုယ် — မိမိရပ်တည်ချက်ကို အစပြု၍ ကျိုးကြောင်းပြပါ။",
            "၃။ စာကိုယ် — သတ်မှတ်ထားသော အဆိုအမျိုးအစားအလိုက် အားသာချက်/အားနည်းချက်များကို သက်သေ၊ ဥပမာများဖြင့် ဆွေးနွေးပါ။",
            "၄။ နိဂုံး — အဓိကအကြောင်းပြချက်များကို စုစည်းပြီး မိမိရပ်တည်ချက်ကို အတည်ပြုပါ။",
        ]
    }

def generate_debate(title, stance="support", language="my", target_words=300):
    title = (title or "ပညာရေးသည် လူငယ်များအတွက် အရေးကြီးသည်").strip()
    kind = classify_proposition(title)
    stance = "oppose" if stance == "oppose" else "support"
    if language != "my":
        # Keep generation offline but provide a simple English scaffold.
        return (
            f"Introduction: The proposition is “{title}”. I {'agree' if stance=='support' else 'disagree'} with it. "
            f"This discussion considers the main reasons and reaches a clear position.\n\n"
            "First, the chosen position can be supported by practical benefits and relevant examples. "
            "These points should be explained with clear cause-and-effect reasoning.\n\n"
            "However, the opposing side also has limitations. A strong debate should address those weaknesses "
            "rather than ignoring them. The evidence should remain directly connected to the proposition.\n\n"
            f"In conclusion, the evidence supports the position that “{title}”."
        )
    pos = "ထောက်ခံ" if stance=="support" else "ကန့်ကွက်"
    intro = f"“{title}” ဟူသောအဆိုသည် ဆွေးနွေးရန် အရေးပါသောအကြောင်းအရာတစ်ရပ်ဖြစ်သည်။ ဤအဆိုကို {pos}သည့်ဘက်မှ ရပ်တည်၍ ကျိုးကြောင်းဆီလျော်စွာ ဆွေးနွေးမည်။"
    if kind == "balanced_two_sided":
        p2 = f"ပထမဦးစွာ မိမိရပ်တည်သည့်ဘက်တွင် {title} နှင့်ဆက်စပ်သော လက်တွေ့အကျိုးကျေးဇူးများ ရှိသည်။ အကြောင်းအရာကို သေချာစွာစဉ်းစားပါက လူတစ်ဦးချင်းနှင့် လူမှုအသိုင်းအဝိုင်းအတွက် အကျိုးဖြစ်ထွန်းစေနိုင်သည့် အချက်များကို တွေ့ရမည်။ ထို့ကြောင့် မိမိရပ်တည်ချက်သည် သင့်လျော်သည်ဟု ယူဆနိုင်သည်။"
        p3 = f"အခြားတစ်ဖက်တွင်လည်း အဆိုနှင့်ပတ်သက်၍ မတူညီသောအမြင်များ ရှိနိုင်သည်။ သို့သော် ထိုဘက်တွင် ဖြစ်ပေါ်နိုင်သော အားနည်းချက်များကို လက်တွေ့အခြေအနေများနှင့် နှိုင်းယှဉ်ကြည့်ရမည်။ ဥပမာများ၊ အကြောင်းရင်းများနှင့် အကျိုးဆက်များကို ထည့်သွင်းစဉ်းစားလျှင် မိမိရွေးချယ်ထားသောဘက်က ပိုမိုခိုင်မာကြောင်း တွေ့ရသည်။"
    elif kind == "balanced_pro_con":
        p2 = f"{title} နှင့်ပတ်သက်၍ အကျိုးရှိသောအချက်များကို ဦးစွာကြည့်မည်ဆိုလျှင် လူတစ်ဦး၏ အတွေ့အကြုံ၊ အခွင့်အလမ်းနှင့် နေ့စဉ်ဘဝအပေါ် ကောင်းသောသက်ရောက်မှုများ ရှိနိုင်သည်။ ထိုအကျိုးကျေးဇူးများသည် မိမိရပ်တည်ချက်ကို အားပေးသည့် အကြောင်းပြချက်များ ဖြစ်သည်။"
        p3 = f"သို့သော် အပြစ်ဘက်ကိုလည်း လျစ်လျူမရှုသင့်ပေ။ အခြေအနေတစ်ခုနှင့်တစ်ခု မတူညီသောကြောင့် အခက်အခဲများ၊ ကန့်သတ်ချက်များ သို့မဟုတ် ဆိုးကျိုးများ ဖြစ်ပေါ်နိုင်သည်။ ထိုအားနည်းချက်များကို ထည့်သွင်းစဉ်းစားပြီးနောက် မိမိရပ်တည်ချက်သည် ပိုမိုသင့်လျော်ကြောင်း ကျိုးကြောင်းပြနိုင်သည်။"
    elif kind == "one_sided":
        p2 = f"ဤအဆိုသည် တစ်ဖက်ဘက်သို့ အလေးကဲနေသောအဆိုဖြစ်သဖြင့် မိမိရပ်တည်ချက်အရ အားသာချက်များကို အဓိကဖော်ပြသင့်သည်။ {title} သည် လူတစ်ဦး၏ အကျင့်စာရိတ္တနှင့် လူမှုဘဝကို တိုးတက်ကောင်းမွန်စေနိုင်ပြီး အပြန်အလှန်ယုံကြည်မှုကိုလည်း တည်ဆောက်ပေးနိုင်သည်။"
        p3 = "ထို့အပြင် လက်တွေ့ဘဝတွင် အဆိုပါကောင်းကျိုးများကို မိသားစု၊ ကျောင်းနှင့် လူမှုအသိုင်းအဝိုင်းတို့တွင် တွေ့မြင်နိုင်သည်။ ထိုအချက်များသည် အဆို၏ အလေးကဲသဘောကို ပိုမိုခိုင်မာစေသည်။ ထို့ကြောင့် ကောင်းကျိုးများကို ဥပမာနှင့်တကွ ဆက်လက်တင်ပြသင့်သည်။"
    else:
        p2 = f"နှိုင်းယှဉ်ကြည့်လျှင် {title} ဟု ဖော်ပြထားသောဘက်တွင် ထူးခြားသောအားသာချက်များ ရှိသည်။ အရည်အသွေး၊ အသုံးဝင်မှု၊ စိတ်ဝင်စားဖွယ်ကောင်းမှုနှင့် လက်တွေ့အကျိုးရှိမှုတို့ကို အခြေခံ၍ သက်သေပြနိုင်သည်။"
        p3 = "တစ်ဖက်တွင်လည်း နှိုင်းယှဉ်ဖက်အခြားအရာများ၏ အားသာချက်များကို စဉ်းစားရန်လိုသည်။ သို့သော် မိမိရွေးချယ်ထားသောဘက်၏ အဓိကကောင်းကွက်များသည် အခြားအရာများထက် ပိုမိုထင်ရှားကြောင်း ဥပမာများနှင့်တကွ ပြနိုင်သည်။"
    conclusion = f"နိဂုံးချုပ်ရလျှင် “{title}” အဆိုနှင့်ပတ်သက်၍ အထက်ဖော်ပြပါ အကြောင်းပြချက်များအရ မိမိသည် {pos}သည့်ဘက်တွင် ရပ်တည်သည်။ ထို့ကြောင့် မိမိရပ်တည်ချက်သည် ကျိုးကြောင်းဆီလျော်ပြီး လက်တွေ့အခြေအနေများနှင့်လည်း ကိုက်ညီသည်ဟု ယူဆရသည်။"
    return "\n\n".join([intro,p2,p3,conclusion])
