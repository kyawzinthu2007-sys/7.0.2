
// --- Edu language ---------------------------------------------------------
let eduLanguage = localStorage.getItem('tsoEduLanguage') || 'en';
let eduMode = localStorage.getItem('tsoEduMode') || 'essay';
const EDU_I18N = {
  en:{
    language:'Language', mode:'Mode', essayMode:'Essay', debateMode:'Debate', generate:'✨ Generate essay (3 TSO coins)', analyze:'Analyse writing (2 TSO coins)',
    newBtn:'＋ New', clearBtn:'Clear', topicPlaceholder:'e.g. The impact of technology on education',
    editorPlaceholder:'Paste or write your paragraph here…', titleTopic:'Essay title/topic', essayType:'Essay type',
    level:'Level', length:'Length', grading:'Grading standard', currentLevel:'Current writing level',
    nextTarget:'NEXT TARGET', stretch:'Stretch toward', audit:'Multi-step audit', underlined:'Underlined feedback',
    microEdits:'Micro-edits, not rewrites', paragraphFeedback:'Paragraph feedback', ideaMap:'Idea map',
    writingStats:'Writing statistics', eyebrow:'RULE-BASED · CEFR-CALIBRATED',
    heroTitle:'Write it.<br>Measure it. <em>Level up.</em>',
    heroDesc:'Deterministic language checking against an offline reference database — automatic essay-type detection, a CEFR-style level estimate, and click-to-fix corrections. No cloud, no model download.',
    descriptive:'Descriptive Essay', process:'Process Essay', expository:'Expository Essay', argumentative:'Argumentative Essay',
    primary:'Primary', middle:'Middle School', high:'High School', essayMode:'Essay', debateMode:'Debate'
  },
  my:{
    language:'ဘာသာစကား', mode:'မုဒ်', essayMode:'စာစီစာကုံး', debateMode:'အဆိုအချေ', generate:'✨ စာစီစာကုံး ဖန်တီးမည် (TSO coin ၃)', analyze:'စာစီစာကုံး ခွဲခြမ်းမည် (TSO coin ၂)',
    newBtn:'＋ အသစ်', clearBtn:'ရှင်းလင်းမည်', topicPlaceholder:'ဥပမာ - ပညာရေးတွင် နည်းပညာ၏ အကျိုးသက်ရောက်မှု',
    editorPlaceholder:'သင့်စာစီစာကုံးကို ရေးပါ သို့မဟုတ် ကူးထည့်ပါ…', titleTopic:'စာစီစာကုံး ခေါင်းစဉ် / အကြောင်းအရာ',
    essayType:'စာစီစာကုံး အမျိုးအစား', level:'အဆင့်', length:'အရှည်', grading:'အကဲဖြတ်စံနှုန်း',
    currentLevel:'လက်ရှိ စာရေးအဆင့်', nextTarget:'နောက်ထပ် ရည်မှန်းချက်', stretch:'ရည်မှန်းအဆင့်',
    audit:'အဆင့်လိုက် စစ်ဆေးမှု', underlined:'အောက်မျဉ်း feedback', microEdits:'စာကြောင်းအသေးစား ပြင်ဆင်ချက်များ',
    paragraphFeedback:'စာပိုဒ် feedback', ideaMap:'အကြောင်းအရာ မြေပုံ', writingStats:'စာရေးကိန်းဂဏန်းများ',
    eyebrow:'စည်းမျဉ်းအခြေပြု · CEFR အဆင့်သတ်မှတ်မှု',
    heroTitle:'ရေးပါ။<br>တိုင်းတာပါ။ <em>တိုးတက်ပါ။</em>',
    heroDesc:'အင်တာနက်မလိုဘဲ စာစီစာကုံးကို စစ်ဆေး၊ အဆင့်သတ်မှတ်ပြီး ပြင်ဆင်ရန် အကြံပြုချက်များ ပေးပါသည်။',
    descriptive:'သရုပ်ဖော်စာစီစာကုံး', process:'ဖြစ်စဉ်ပြစာစီစာကုံး', expository:'ဖွင့်ဆိုရှင်းပြစာစီစာကုံး', argumentative:'ကျိုးကြောင်းပြစာစီစာကုံး',
    primary:'မူလတန်း', middle:'အလယ်တန်း', high:'အထက်တန်း'
  }
};
const SCORE_LABELS = {
  en:{grammar_accuracy:'Grammar accuracy',grammar_complexity:'Grammar complexity',vocabulary_range:'Vocabulary range',vocabulary_precision:'Vocabulary precision',cohesion:'Cohesion',coherence:'Coherence',task_relevance:'Task relevance',sentence_variety:'Sentence variety',development:'Idea development'},
  my:{grammar_accuracy:'သဒ္ဒါမှန်ကန်မှု',grammar_complexity:'သဒ္ဒါရှုပ်ထွေးမှု',vocabulary_range:'ဝေါဟာရအကျယ်အဝန်း',vocabulary_precision:'ဝေါဟာရတိကျမှု',cohesion:'ဆက်စပ်ညီညွတ်မှု',coherence:'အဓိပ္ပာယ်ဆက်စပ်မှု',task_relevance:'ခေါင်းစဉ်နှင့် ကိုက်ညီမှု',sentence_variety:'ဝါကျအမျိုးမျိုးသုံးနိုင်မှု',development:'အကြောင်းအရာ ဖွံ့ဖြိုးမှု'}
};
function tr(key){return EDU_I18N[eduLanguage]?.[key]||EDU_I18N.en[key]||key}
function applyEduMode(mode, save=true){
  eduMode = mode==='debate'?'debate':'essay';
  if(save)localStorage.setItem('tsoEduMode',eduMode);
  const label=document.getElementById('modeLabel'); if(label) label.textContent=tr('mode');
  const eb=document.getElementById('modeEssay'), db=document.getElementById('modeDebate');
  if(eb){eb.textContent=tr('essayMode');eb.classList.toggle('active',eduMode==='essay');eb.setAttribute('aria-pressed',String(eduMode==='essay'))}
  if(db){db.textContent=tr('debateMode');db.classList.toggle('active',eduMode==='debate');db.setAttribute('aria-pressed',String(eduMode==='debate'))}
  const stanceWrap=document.getElementById('debateStanceWrap'); if(stanceWrap) stanceWrap.style.display=eduMode==='debate'?'block':'none';
  const genType=document.getElementById('genEssayType'); if(genType) genType.disabled=eduMode==='debate';
  const genBtn=document.getElementById('generateEssayBtn'); if(genBtn) genBtn.textContent=tr('generate');
  const analyzeBtn=document.getElementById('analyzeBtn'); if(analyzeBtn) analyzeBtn.textContent=tr('analyze');
  const hint=document.getElementById('detectedTypeHint');
  if(hint) hint.textContent=eduMode==='debate'
    ? (eduLanguage==='my'?'အဆိုအချေ မုဒ်ဖြင့် Generate နှင့် Analyse လုပ်ပါမည်။':'Generate and analyse in Debate mode.')
    : (eduLanguage==='my'?'စာစီစာကုံး မုဒ်ဖြင့် Generate နှင့် Analyse လုပ်ပါမည်။':'Generate and analyse in Essay mode.');
}
document.getElementById('modeEssay')?.addEventListener('click',()=>applyEduMode('essay'));
document.getElementById('modeDebate')?.addEventListener('click',()=>applyEduMode('debate'));
function applyEduLanguage(lang, save=true){
  eduLanguage = lang==='my'?'my':'en';
  if(save)localStorage.setItem('tsoEduLanguage',eduLanguage);
  document.documentElement.lang=eduLanguage==='my'?'my':'en';
  document.querySelectorAll('[data-i18n]').forEach(el=>{const key=el.dataset.i18n;if(tr(key)!=null)el.innerHTML=tr(key)});
  document.querySelectorAll('[data-i18n-label]').forEach(el=>{const key=el.dataset.i18nLabel;if(tr(key))el.childNodes[0].nodeValue=tr(key)+'\n        '});
  document.querySelectorAll('[data-i18n-placeholder]').forEach(el=>el.placeholder=tr(el.dataset.i18nPlaceholder));
  const languageLabel=document.getElementById('languageLabel'); if(languageLabel) languageLabel.textContent=tr('language');
  const modeSwitch=document.getElementById('eduPageModeSwitch');
  if(modeSwitch) modeSwitch.hidden = eduLanguage!=='my';
  applyEduMode(eduMode,false);
  const gen=document.getElementById('generateEssayBtn'), ana=document.getElementById('analyzeBtn');
  if(gen)gen.textContent=tr('generate');
  if(ana)ana.textContent=tr('analyze');
  document.querySelectorAll('.language-btn').forEach(btn=>{
    const active=btn.dataset.lang===eduLanguage; btn.classList.toggle('active',active); btn.setAttribute('aria-pressed',String(active));
  });
}
document.getElementById('langEnglish')?.addEventListener('click',()=>applyEduLanguage('en'));
document.getElementById('langMyanmar')?.addEventListener('click',()=>applyEduLanguage('my'));
document.getElementById('modeEssay')?.addEventListener('click',()=>applyEduMode('essay'));
document.getElementById('modeDebate')?.addEventListener('click',()=>applyEduMode('debate'));
applyEduLanguage(eduLanguage,false);
const e=document.getElementById('editor'),layer=document.getElementById('highlightLayer'),status=document.getElementById('status');
const authToken=new URLSearchParams(window.location.search).get('token')||'';
const coinBalanceHint=document.getElementById('coinBalanceHint');
if(!authToken){status.classList.add('bad');status.innerHTML='<span class="dot"></span> Not signed in — open TSO Edu from the Edu button on Talentshowoff after signing in.'}
const labels=SCORE_LABELS[eduLanguage];
let lastAnalysis=null;
function esc(s){return String(s).replace(/[&<>"']/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]))}
function updateLive(){let t=e.value,w=eduLanguage==='my'?(t.match(/[\u1000-\u109F]+/g)||[]):(t.match(/\b[A-Za-z]+(?:'[A-Za-z]+)?\b/g)||[]),s=t.trim()?t.trim().split(/(?<=[.!?။?])\s+/).filter(Boolean):[];document.getElementById('liveStats').textContent=`${w.length} words · ${s.length} sentences · ${t.length} characters`;syncScroll()}
function syncScroll(){layer.scrollTop=e.scrollTop;layer.scrollLeft=e.scrollLeft}
e.addEventListener('input',()=>{updateLive();if(lastAnalysis){layer.innerHTML='';lastAnalysis=null}});e.addEventListener('scroll',syncScroll);applyEduLanguage(eduLanguage,false);updateLive();
document.getElementById('clearBtn').onclick=()=>{e.value='';lastAnalysis=null;layer.innerHTML='';updateLive();resetUI()};
document.getElementById('newBtn').onclick=()=>{if(e.value.trim()&&!confirm('Start a new document?'))return;e.value='';lastAnalysis=null;layer.innerHTML='';updateLive();resetUI()};
document.getElementById('analyzeBtn').onclick=async()=>{
  const text=(e.value||'').trim();
  if(!text){status.classList.add('bad');status.innerHTML='<span class="dot"></span> Write some text before analyzing.';return}
  if(!authToken){status.classList.add('bad');status.innerHTML='<span class="dot"></span> Please open TSO Edu from the Edu button after signing in.';return}
  const btn=document.getElementById('analyzeBtn');
  const oldText=btn.textContent;
  btn.disabled=true;
  status.classList.remove('bad');
  status.innerHTML='<span class="dot"></span> Analyzing…';
  // The idea map is optional. It must NEVER be allowed to interrupt the main analysis.
  try { Promise.resolve(generateIdeaMap({silent:true,autoScroll:true})).catch(()=>{}); } catch (_) {}
  try{
    const payload={text,essay_title:document.getElementById('essayTitle')?.value||'',rubric:document.getElementById('rubricSelect')?.value||'general',language:eduLanguage,mode:eduMode,token:authToken};
    const controller=new AbortController();
    const timeout=setTimeout(()=>controller.abort(),45000);
    let r;
    try{
      r=await fetch('/edu/api/analyze?token='+encodeURIComponent(authToken),{
        method:'POST',
        headers:{'Content-Type':'application/json','Accept':'application/json','Authorization':'Bearer '+authToken},
        body:JSON.stringify(payload),signal:controller.signal,credentials:'same-origin'
      });
    }finally{clearTimeout(timeout)}
    const raw=await r.text();
    let d={};
    try{d=raw?JSON.parse(raw):{}}catch(_){d={error:raw?raw.slice(0,300):'The server returned an invalid response.'}}
    if(!r.ok||d.ok===false){
      status.classList.add('bad');
      if(r.status===401){status.innerHTML='<span class="dot"></span> Session expired. Sign in again and reopen TSO Edu.'}
      else if(r.status===402){status.innerHTML='<span class="dot"></span> '+esc(d.error||'Not enough TSO coins.');coinBalanceHint.textContent=typeof d.tsoCoins==='number'?`Balance: ${d.tsoCoins} TSO`:''}
      else if(r.status===413){status.innerHTML='<span class="dot"></span> '+esc(d.error||'Text is too large.')}
      else{status.innerHTML='<span class="dot"></span> '+esc(d.error||`Analysis failed (HTTP ${r.status}).`)}
      return;
    }
    if(!d.scores||typeof d.scores.overall!=='number'||!d.level){
      status.classList.add('bad');
      status.innerHTML='<span class="dot"></span> The server completed the request but returned incomplete analysis data.';
      return;
    }
    lastAnalysis=d;
    render(d);
    renderHighlights(d.highlights||[]);
    status.classList.remove('bad');
    status.innerHTML='<span class="dot"></span> Analysis complete';
    if(typeof d.tsoCoins==='number')coinBalanceHint.textContent=`Balance: ${d.tsoCoins} TSO`;
  }catch(err){
    status.classList.add('bad');
    status.innerHTML='<span class="dot"></span> '+(err?.name==='AbortError'?'Analysis timed out. Please try again.':'Analysis request failed. Please try again.');
    console.error('TSO Edu analyze error:',err);
  }finally{btn.disabled=false;btn.textContent=oldText}
};

// --- Generate Essay -----------------------------------------------------
const generateHint=document.getElementById('generateHint');
document.getElementById('generateEssayBtn').onclick=async()=>{
  const title=(document.getElementById('genTitle')?.value||'').trim();
  if(!title){generateHint.classList.add('bad');generateHint.textContent='Enter an essay title/topic first.';return}
  if(!authToken){generateHint.classList.add('bad');generateHint.textContent='Please open TSO Edu from the Edu button after signing in.';return}
  const btn=document.getElementById('generateEssayBtn');
  const oldText=btn.textContent;
  btn.disabled=true;btn.textContent='Generating…';
  generateHint.classList.remove('bad');
  generateHint.textContent='Writing your essay…';
  try{
    const payload={
      title,
      mode:eduMode,
      essay_type:document.getElementById('genEssayType')?.value||'argumentative',
      level:document.getElementById('genLevel')?.value||'high',
      target_words:Number(document.getElementById('genWords')?.value||250),
      stance:document.getElementById('debateStance')?.value||'support',
      language:eduLanguage,
      token:authToken
    };
    const controller=new AbortController();
    const timeout=setTimeout(()=>controller.abort(),60000);
    let r;
    try{
      r=await fetch('/edu/api/generate-essay?token='+encodeURIComponent(authToken),{
        method:'POST',
        headers:{'Content-Type':'application/json','Accept':'application/json','Authorization':'Bearer '+authToken},
        body:JSON.stringify(payload),signal:controller.signal,credentials:'same-origin'
      });
    }finally{clearTimeout(timeout)}
    const raw=await r.text();
    let d={};
    try{d=raw?JSON.parse(raw):{}}catch(_){d={error:raw?raw.slice(0,300):'The server returned an invalid response.'}}
    if(!r.ok||d.ok===false){
      generateHint.classList.add('bad');
      if(r.status===401){generateHint.textContent='Session expired. Sign in again and reopen TSO Edu.'}
      else if(r.status===402){generateHint.textContent=esc(d.error||'Not enough TSO coins.');if(typeof d.tsoCoins==='number')coinBalanceHint.textContent=`Balance: ${d.tsoCoins} TSO`}
      else if(r.status===503){generateHint.textContent=esc(d.error||'Essay generation is not available right now.')}
      else{generateHint.textContent=esc(d.error||`Essay generation failed (HTTP ${r.status}).`)}
      return;
    }
    if(!d.essay){generateHint.classList.add('bad');generateHint.textContent='The server did not return an essay.';return}
    // Load the generated essay straight into the main editor so the student
    // can analyze it, edit it, or use it as a model to compare against.
    e.value=d.essay;
    const essayTitleField=document.getElementById('essayTitle');
    if(essayTitleField)essayTitleField.value=d.title||title;
    lastAnalysis=null;layer.innerHTML='';updateLive();
    generateHint.classList.remove('bad');
    const p=d.plagiarism;
    if(p && p.checked){
      const pct=Number(p.score||0);
      const label=p.status==='high'?'⚠️ High similarity':p.status==='review'?'⚠️ Review similarity':'✓ No significant overlap found';
      generateHint.textContent=`Essay generated. Originality check: ${label} (${pct.toFixed(1)}%). ${p.message||''}`;
      generateHint.title='This is an offline similarity screen against the TSO Edu reference database; it is not an internet-wide plagiarism guarantee.';
    }else{
      generateHint.textContent='Essay generated and loaded into the editor below — click Analyze to get feedback on it.';
    }
    if(typeof d.tsoCoins==='number')coinBalanceHint.textContent=`Balance: ${d.tsoCoins} TSO`;
    // Auto-build the idea map from the freshly generated essay too, same as Analyze does.
    // It scrolls itself into view once rendered, so no need to scroll to the editor first.
    try{ await Promise.resolve(generateIdeaMap({silent:true,autoScroll:true})); }catch(_){}
  }catch(err){
    generateHint.classList.add('bad');
    generateHint.textContent=err?.name==='AbortError'?'Essay generation timed out. Please try again.':'Essay generation request failed. Please try again.';
    console.error('TSO Edu generate-essay error:',err);
  }finally{btn.disabled=false;btn.textContent=oldText}
};

const CEFR_ORDER=['A1','A2','B1','B2','C1','C2'];
function updateRuler(level){
  const idx=CEFR_ORDER.indexOf(level);
  const pct=idx<0?0:(idx/(CEFR_ORDER.length-1))*100;
  const marker=document.getElementById('heroMarker'),label=document.getElementById('heroMarkerLabel');
  if(marker){marker.style.left=pct+'%'}
  if(label){label.textContent=level||'—'}
}
function render(d){
const debateOld=document.getElementById('debateAnalysisPanel'); if(debateOld) debateOld.remove();
if(d.mode==='debate' && d.strengths){const panel=document.createElement('section'); panel.id='debateAnalysisPanel'; panel.className='editor-card'; panel.innerHTML=`<div style="display:grid;gap:14px"><div><b>အဆိုအချေ ခွဲခြမ်းစိတ်ဖြာမှု</b><p style="margin:6px 0">အဆိုအမျိုးအစား — ${esc(d.proposition_type_label||'')} · ရပ်တည်ချက် — ${esc(d.stance_label||'')}</p></div><div><b>အားသာချက်များ</b><ul>${d.strengths.map(x=>`<li>${esc(x)}</li>`).join('')}</ul></div><div><b>အားနည်းချက်များ / ပြင်ဆင်ရန်</b><ul>${d.weaknesses.length?d.weaknesses.map(x=>`<li>${esc(x)}</li>`).join(''):'<li>အဓိကအားနည်းချက် မတွေ့ပါ။</li>'}</ul></div><div><b>အကြံပြု ၄ ပိုဒ်ဖွဲ့စည်းပုံ</b><ol>${d.recommended_structure.map(x=>`<li>${esc(x)}</li>`).join('')}</ol></div></div>`; document.querySelector('main')?.appendChild(panel)}
document.getElementById('overall').textContent=d.scores.overall;document.getElementById('levelChip').textContent=d.level;document.getElementById('targetLevel').textContent=d.target_label;
const CIRC=326.7,off=CIRC-(Math.max(0,Math.min(100,d.scores.overall))/100)*CIRC;
const dialFill=document.getElementById('dialFill');if(dialFill)dialFill.style.strokeDashoffset=off;
updateRuler(d.level);
document.getElementById('levelText').textContent=`Estimated ${d.level} writing. Weighted score: ${d.scores.overall}/100. Raw profile: ${d.raw_level}; core-skill ceiling: ${d.weakest_core_level}. Next target: ${d.target_level}.`;document.getElementById('targetText').textContent=`Suggestions are calibrated above ${d.level}: aim for ${d.target_label} precision, linking and vocabulary.`;document.getElementById('scores').innerHTML=Object.entries(SCORE_LABELS[eduLanguage]).map(([k,v])=>`<div class="score"><div class="score-head"><label>${v}</label><strong>${d.scores[k]}</strong></div><div class="bar"><i style="width:${d.scores[k]}%"></i></div></div>`).join('');
const typeHint=document.getElementById('detectedTypeHint');if(typeHint)typeHint.textContent=d.detected_essay_type?`Detected essay type: ${d.detected_essay_type}`:'Essay type is detected automatically from your writing.';
const rb=d.rubric;const rubricBox=document.getElementById('rubricScore');
if(rubricBox){
  if(rb&&rb.predicted_score){
    const crit=rb.criteria?Object.entries(rb.criteria).map(([k,v])=>`<span class="rubric-crit"><b>${esc(String(v))}</b>${esc(k)}</span>`).join(''):'';
    rubricBox.className='rubric-score';
    rubricBox.innerHTML=`<div class="rubric-head"><span class="rubric-label">${esc(rb.label)}</span><span class="rubric-predicted">${esc(rb.predicted_score)}</span></div>${crit?`<div class="rubric-crits">${crit}</div>`:''}<p class="rubric-note">${esc(rb.note||'')}</p>`;
  }else{
    rubricBox.className='rubric-score empty';
    rubricBox.textContent=rb?.note||'Choose a grading standard above and analyze to see a calibrated score prediction.';
  }
}
const statusIcon={strong:'✅',developing:'🟡',weak:'🔴','n/a':'⚪'};
const auditBox=document.getElementById('auditPipeline');
if(auditBox){
  const steps=d.audit_pipeline||[];
  auditBox.className='audit-pipeline';
  auditBox.innerHTML=steps.length?steps.map(s=>`<div class="audit-step ${esc(s.status)}"><div class="audit-step-head"><b>${statusIcon[s.status]||'•'} ${esc(s.name)}</b>${s.score!=null?`<span class="audit-score">${s.score}/100</span>`:''}</div><p>${esc(s.detail||'')}</p></div>`).join(''):'<div class="empty">Enter an essay title/topic and analyze your writing.</div>';
}
const issueClass=x=>x.type==='grammar'?'grammar':x.type==='vocabulary'?'vocabulary':x.type==='accuracy'?'accuracy':'coherence';
document.getElementById('issues').className='list';
document.getElementById('issues').innerHTML=d.issues.length?d.issues.map((x,i)=>{
  const hasFix=x.replacement!=null && x.replacement!==x.text && x.start!=null && x.end!=null;
  const original=x.text?`<span class="orig">“${esc(x.text)}”</span>`:'';
  const arrow=hasFix?` <span class="fix-arrow">→</span> <span class="fix">“${esc(x.replacement)}”</span>`:'';
  const tag=hasFix?'button':'div';
  const extraAttrs=hasFix?`data-issue-index="${i}" type="button"`:'';
  return `<${tag} class="issue ${issueClass(x)} ${hasFix?'clickable':''}" ${extraAttrs}><div><b>${esc(x.type)}</b>${original||arrow?`<small>${original}${arrow}</small>`:''}</div><p>${esc(x.message)}${x.detail?`<br><span class="detail">${esc(x.detail)}</span>`:''}${hasFix?' <em>Click to apply this correction.</em>':''}</p></${tag}>`;
}).join(''):'<div class="empty">✓ No obvious rule-based issues found.</div>';
document.querySelectorAll('#issues .clickable').forEach(btn=>btn.addEventListener('click',()=>applyIssueFix(Number(btn.dataset.issueIndex))));
document.getElementById('suggestions').className='list';document.getElementById('suggestions').innerHTML=d.suggestions.length?d.suggestions.map((x,i)=>{
  const alts=Array.isArray(x.alternatives)?x.alternatives:[];
  const choices=alts.length?`<div class="alt-row">${alts.map((a,j)=>`<button class="alt-btn" type="button" data-suggestion-index="${i}" data-alt-index="${j}" title="${esc(a.why)}">${esc(a.word)}</button>`).join('')}</div>`:'';
  const clickClass=!alts.length&&x.replacement!=null?'clickable':'';
  return `<div class="suggestion ${esc(x.kind)} ${clickClass}" ${clickClass?`data-suggestion-index="${i}"`:''}><span class="emoji">${esc(x.emoji)}</span><div><b>${esc(x.category==='repetition'?'REPEATED WORD · WAYS TO VARY':x.kind.toUpperCase())}</b><p>${esc(x.text)}</p>${x.detail?`<small class="suggestion-detail">${esc(x.detail)}</small>`:''}${choices}</div></div>`;
}).join(''):'<div class="empty">No additional suggestions.</div>';
document.querySelectorAll('#suggestions .alt-btn').forEach(btn=>btn.addEventListener('click',(ev)=>{ev.stopPropagation();applySuggestion(Number(btn.dataset.suggestionIndex),Number(btn.dataset.altIndex))}));
document.querySelectorAll('#suggestions .clickable').forEach(btn=>btn.addEventListener('click',()=>applySuggestion(Number(btn.dataset.suggestionIndex))));
document.getElementById('paragraphFeedback').className='feedback';document.getElementById('paragraphFeedback').innerHTML=`<span class="feedback-icon">✦</span><p>${esc(d.paragraph_feedback)}</p>`;
document.getElementById('linkLevel').textContent=`${d.target_level} examples`;document.getElementById('linkingWords').className='links';document.getElementById('linkingWords').innerHTML=d.linking_words.map(x=>`<span>${esc(x)}</span>`).join('');document.getElementById('stats').innerHTML=Object.entries({'Words':d.stats.words,'Sentences':d.stats.sentences,'Characters':d.stats.characters,'Unique words':d.stats.unique_words,'Type-token ratio':d.stats.type_token_ratio,'Academic word ratio':d.stats.academic_word_ratio,'Avg. sentence words':d.stats.avg_sentence_words}).map(([k,v])=>`<div class="stat"><b>${v}</b><small>${k}</small></div>`).join('')}
function applyIssueFix(index){
  const x=lastAnalysis?.issues?.[index];
  if(!x || x.start==null || x.end==null || x.replacement==null) return;
  const before=e.value.slice(0,x.start), after=e.value.slice(x.end);
  e.focus();
  e.value=before+x.replacement+after;
  const cursor=x.start+x.replacement.length;
  e.setSelectionRange(cursor,cursor);
  lastAnalysis=null; layer.innerHTML=''; updateLive();
  status.innerHTML='<span class="dot"></span> Correction applied — analyze again to refresh feedback';
}
function applySuggestion(index, altIndex=null){
  const x=lastAnalysis?.suggestions?.[index];
  const chosen=(altIndex!=null && Array.isArray(x?.alternatives))?x.alternatives[altIndex]?.word:x?.replacement;
  if(!x || x.start==null || x.end==null || chosen==null) return;
  const before=e.value.slice(0,x.start), after=e.value.slice(x.end);
  e.focus();
  e.value=before+chosen+after;
  const cursor=x.start+chosen.length;
  e.setSelectionRange(cursor,cursor);
  lastAnalysis=null; layer.innerHTML=''; updateLive();
  status.innerHTML='<span class="dot"></span> Suggestion applied — analyze again to refresh feedback';
}
function openRepeatPopover(item, anchor){
  const pop=document.getElementById('repeatPopover'), info=document.getElementById('repeatWordInfo'), choices=document.getElementById('repeatChoices');
  if(!pop||!choices)return;
  info.innerHTML=`<b>“${esc(item.word||e.value.slice(item.start,item.end))}”</b> is repeated ${item.count||2} times.`;
  choices.innerHTML='';
  (item.alternatives||[]).forEach((a,idx)=>{
    const b=document.createElement('button'); b.className='repeat-choice'; b.type='button'; b.textContent=a.word; b.title=a.why||'';
    b.onclick=()=>{applySuggestionItem(item,a.word); pop.classList.add('hidden')}; choices.appendChild(b);
  });
  const r=anchor.getBoundingClientRect();
  pop.classList.remove('hidden');
  const maxLeft=window.innerWidth-pop.offsetWidth-12;
  pop.style.left=Math.max(12,Math.min(r.left,maxLeft))+'px';
  pop.style.top=Math.min(window.innerHeight-pop.offsetHeight-12,r.bottom+8)+'px';
}
function applySuggestionItem(item, chosen){
  if(!item || item.start==null || item.end==null || !chosen)return;
  e.focus();
  e.value=e.value.slice(0,item.start)+chosen+e.value.slice(item.end);
  const cursor=item.start+chosen.length; e.setSelectionRange(cursor,cursor);
  lastAnalysis=null; layer.innerHTML=''; updateLive();
  status.innerHTML='<span class="dot"></span> Repeated word replaced — analyze again to refresh feedback';
}
document.getElementById('repeatClose')?.addEventListener('click',()=>document.getElementById('repeatPopover')?.classList.add('hidden'));
document.addEventListener('click',ev=>{
  const pop=document.getElementById('repeatPopover');
  if(pop && !pop.contains(ev.target) && !ev.target.closest('.repeat-word')) pop.classList.add('hidden');
});
function renderHighlights(items){
  if(!items.length){layer.innerHTML=esc(e.value).replace(/\n/g,'<br>');syncScroll();return}
  let sorted=[...items].sort((a,b)=>a.start-b.start||a.end-b.end),html='',pos=0;
  for(const x of sorted){
    if(x.start<pos)continue;
    html+=esc(e.value.slice(pos,x.start));
    const hasFix=x.replacement!=null&&x.replacement!==x.text;
    const isRepeat=x.category==='repetition'&&Array.isArray(x.alternatives)&&x.alternatives.length;
    const tip=isRepeat?`${x.message} Click for alternatives`:hasFix?`${x.message} → Correct: "${x.replacement}"`:x.message;
    const cls=`hl ${x.type==='grammar'?'grammar':x.type==='vocabulary'?'vocabulary':x.type==='accuracy'?'accuracy':'coherence'} ${isRepeat?'repeat-word':''}`;
    html+=`<span class="${cls}" data-highlight-index="${items.indexOf(x)}" title="${esc(tip)}">${esc(e.value.slice(x.start,x.end))}</span>`;
    pos=x.end
  }
  html+=esc(e.value.slice(pos)); layer.innerHTML=html.replace(/\n/g,'<br>'); syncScroll();
  layer.querySelectorAll('.repeat-word').forEach(node=>{
    node.addEventListener('click',ev=>{ev.preventDefault();ev.stopPropagation();const item=items[Number(node.dataset.highlightIndex)];if(item)openRepeatPopover(item,node)});
  });
}
function resetUI(){document.getElementById('overall').textContent='0';document.getElementById('levelChip').textContent='A1';document.getElementById('targetLevel').textContent='B2';const df=document.getElementById('dialFill');if(df)df.style.strokeDashoffset='326.7';updateRuler('A1');document.getElementById('levelText').textContent='Analyze your writing to estimate your CEFR-style level.';const rb=document.getElementById('rubricScore');if(rb){rb.className='rubric-score empty';rb.textContent='Choose a grading standard above and analyze to see a calibrated score prediction.'}const ap=document.getElementById('auditPipeline');if(ap){ap.className='audit-pipeline empty';ap.textContent='Enter an essay title/topic and analyze your writing.'}document.getElementById('issues').className='list empty';document.getElementById('issues').textContent='No analysis yet.';document.getElementById('suggestions').className='list empty';document.getElementById('suggestions').textContent='Suggestions will appear here.';document.getElementById('paragraphFeedback').className='feedback empty';document.getElementById('paragraphFeedback').textContent='Write a paragraph and analyze it to receive feedback.';document.getElementById('linkingWords').className='links empty';document.getElementById('linkingWords').textContent='Examples will appear here.';document.getElementById('stats').innerHTML='';const th=document.getElementById('detectedTypeHint');if(th)th.textContent='Essay type is detected automatically from your writing.';resetIdeaMap()}

// --- Idea Map / Architecture Sketch ------------------------------------
let lastIdeaMapSvg=null;
const ideaMapCanvas=document.getElementById('ideaMapCanvas'),ideaMapBtn=document.getElementById('ideaMapBtn'),ideaMapDownloadSvg=document.getElementById('ideaMapDownloadSvg'),ideaMapDownloadJpg=document.getElementById('ideaMapDownloadJpg'),ideaMapHint=document.getElementById('ideaMapHint'),sketchToggle=document.getElementById('sketchToggle');
function resetIdeaMap(){lastIdeaMapSvg=null;if(ideaMapCanvas){ideaMapCanvas.className='idea-map-canvas empty';ideaMapCanvas.textContent="Write an essay, then analyze or generate an essay to see its structure visually."}if(ideaMapDownloadSvg)ideaMapDownloadSvg.disabled=true;if(ideaMapDownloadJpg)ideaMapDownloadJpg.disabled=true;if(ideaMapHint)ideaMapHint.textContent="Builds a thesis → main points → supporting ideas diagram directly from your text. No AI call, no coins. Generated automatically when you analyze or generate an essay."}
async function generateIdeaMap(opts={}){
  const silent=!!opts.silent;
  const autoScroll=opts.autoScroll!==false; // default true: auto-show the panel once the map renders
  if(!e.value.trim()){if(!silent)ideaMapHint.textContent='Write a paragraph first.';return}
  if(ideaMapBtn)ideaMapBtn.disabled=true;
  ideaMapHint.textContent='Generating idea map…';
  try{
    const r=await fetch('/edu/api/idea-map',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:e.value,title:document.getElementById('essayTitle')?.value||'',include_sketch:sketchToggle?sketchToggle.checked:true})});
    const d=await r.json();
    if(!r.ok||d.ok===false){ideaMapHint.textContent=esc(d.error||'Could not generate idea map.');return}
    lastIdeaMapSvg=d.combined_svg||d.diagram_svg;
    ideaMapCanvas.className='idea-map-canvas';
    ideaMapCanvas.innerHTML=lastIdeaMapSvg;
    ideaMapDownloadSvg.disabled=false;ideaMapDownloadJpg.disabled=false;
    const branchCount=(d.structure?.branches||[]).length;
    ideaMapHint.textContent=`Mapped ${branchCount} main point${branchCount===1?'':'s'} from your essay.`;
    if(autoScroll)showIdeaMapPanel();
  }catch(err){ideaMapHint.textContent='Idea map generation failed.'}
  finally{if(ideaMapBtn)ideaMapBtn.disabled=false}
}
function showIdeaMapPanel(){
  const panel=document.querySelector('.idea-map-panel');
  if(panel)panel.scrollIntoView({behavior:'smooth',block:'start'});
}
if(ideaMapBtn){ideaMapBtn.onclick=()=>generateIdeaMap()}
if(ideaMapDownloadSvg){
  ideaMapDownloadSvg.onclick=()=>{
    if(!lastIdeaMapSvg)return;
    const blob=new Blob([lastIdeaMapSvg],{type:'image/svg+xml'});
    const url=URL.createObjectURL(blob);
    const a=document.createElement('a');
    a.href=url;a.download='idea-map.svg';document.body.appendChild(a);a.click();document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };
}
function svgViewBoxSize(svgText){
  const m=svgText.match(/viewBox="0 0 (\d+(?:\.\d+)?) (\d+(?:\.\d+)?)"/);
  return m?{w:parseFloat(m[1]),h:parseFloat(m[2])}:{w:1100,h:700};
}
if(ideaMapDownloadJpg){
  ideaMapDownloadJpg.onclick=()=>{
    if(!lastIdeaMapSvg)return;
    ideaMapDownloadJpg.disabled=true;ideaMapHint.textContent='Preparing JPEG…';
    const{w,h}=svgViewBoxSize(lastIdeaMapSvg);
    const scale=2; // render at 2x for a crisp, print-quality JPEG
    const svgBlob=new Blob([lastIdeaMapSvg],{type:'image/svg+xml;charset=utf-8'});
    const url=URL.createObjectURL(svgBlob);
    const img=new Image();
    img.onload=()=>{
      const canvas=document.createElement('canvas');
      canvas.width=Math.round(w*scale);canvas.height=Math.round(h*scale);
      const ctx=canvas.getContext('2d');
      // JPEG has no transparency — paint a white backing so it isn't black
      ctx.fillStyle='#ffffff';ctx.fillRect(0,0,canvas.width,canvas.height);
      ctx.drawImage(img,0,0,canvas.width,canvas.height);
      URL.revokeObjectURL(url);
      canvas.toBlob(blob=>{
        if(!blob){ideaMapHint.textContent='JPEG export failed.';ideaMapDownloadJpg.disabled=false;return}
        const jurl=URL.createObjectURL(blob);
        const a=document.createElement('a');
        a.href=jurl;a.download='idea-map.jpg';document.body.appendChild(a);a.click();document.body.removeChild(a);
        URL.revokeObjectURL(jurl);
        ideaMapHint.textContent='Idea map saved as JPEG.';ideaMapDownloadJpg.disabled=false;
      },'image/jpeg',0.95);
    };
    img.onerror=()=>{ideaMapHint.textContent='JPEG export failed — try Download SVG instead.';ideaMapDownloadJpg.disabled=false;URL.revokeObjectURL(url)};
    img.src=url;
  };
}
if(sketchToggle){sketchToggle.addEventListener('change',()=>{if(lastIdeaMapSvg&&ideaMapBtn)ideaMapHint.textContent='Sketch layer setting changed — click Generate idea map to refresh.'})}
