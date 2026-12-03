# -*- coding: utf-8 -*-
"""Оформление книг: CSS, JavaScript и шаблон однофайловой HTML-книги."""
from __future__ import annotations

from .model import esc

# ---------------------------------------------------------------- вспомогательное
def roman(n: int) -> str:
    vals = ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"),
            (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"),
            (5, "V"), (4, "IV"), (1, "I"))
    out = []
    for v, s in vals:
        while n >= v:
            out.append(s)
            n -= v
    return "".join(out)


def cover_title_lines(title: str) -> str:
    """Делит заголовок на 1–2 строки для обложки (последняя — курсивом)."""
    words = title.split()
    if len(words) == 1:
        return "<span>%s</span>" % esc(title)
    if len(words) == 2:
        a, b = words
    else:
        best = None
        for k in range(1, len(words)):
            a_, b_ = " ".join(words[:k]), " ".join(words[k:])
            score = max(len(a_), len(b_))
            if best is None or score < best[0]:
                best = (score, k)
        a, b = " ".join(words[:best[1]]), " ".join(words[best[1]:])
    return "<span>%s</span><span>%s</span>" % (esc(a), esc(b))


# ---------------------------------------------------------------- CSS
CSS = r"""
:root{
  color-scheme: dark;
  --bg:#0c0b09;
  --bg-soft:#100e0b;
  --panel:#14120e;
  --panel-2:#1a1712;
  --ink:#d5cdbd;
  --ink-strong:#f1eadb;
  --muted:#978d7a;
  --faint:#736a59;
  --gold:#c9a86a;
  --gold-soft:#9a7c4b;
  --line:rgba(201,168,106,.18);
  --line-soft:rgba(255,255,255,.06);
  --serif:"Palatino Linotype","Book Antiqua",Palatino,"Iowan Old Style",Georgia,"Times New Roman",serif;
  --sans:"Segoe UI Variable Text","Segoe UI",system-ui,-apple-system,"Helvetica Neue",Arial,sans-serif;
  --measure:34rem;
}
html[data-theme="day"]{
  color-scheme: light;
  --bg:#f4efe4;
  --bg-soft:#efe8da;
  --panel:#fbf7ee;
  --panel-2:#fffdf7;
  --ink:#332d24;
  --ink-strong:#1d1812;
  --muted:#6b6152;
  --faint:#8d8272;
  --gold:#8a682e;
  --gold-soft:#a8874b;
  --line:rgba(120,92,44,.22);
  --line-soft:rgba(0,0,0,.07);
}
*,*::before,*::after{box-sizing:border-box}
html{
  font-size:18px;
  scroll-behavior:smooth;
  -webkit-text-size-adjust:100%;
}
@media (max-width:640px){html{font-size:17px}}
body{
  margin:0;
  background:
    radial-gradient(900px 620px at 50% -12%, rgba(201,168,106,.07), transparent 72%),
    var(--bg);
  color:var(--ink);
  font-family:var(--serif);
  font-size:1rem;
  line-height:1.72;
  -webkit-font-smoothing:antialiased;
  text-rendering:optimizeLegibility;
  overflow-x:hidden;
}
body::after{ /* fine film grain */
  content:"";
  position:fixed; inset:0;
  pointer-events:none; z-index:100;
  opacity:.035;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='140'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2'/%3E%3C/filter%3E%3Crect width='140' height='140' filter='url(%23n)' opacity='.6'/%3E%3C/svg%3E");
}
html[data-theme="day"] body::after{opacity:.02}
::selection{background:rgba(201,168,106,.28); color:var(--ink-strong)}
a{color:var(--gold); text-decoration:none}
a:hover{text-decoration:underline; text-underline-offset:.18em; text-decoration-thickness:.5px}
.skip{position:absolute; left:-9999px; top:0}
.skip:focus{left:1rem; top:1rem; z-index:120; background:var(--panel-2); padding:.5rem 1rem; border:1px solid var(--line)}

/* ---------- chrome ---------- */
#progress{position:fixed; inset:0 0 auto 0; height:2px; z-index:90; background:transparent}
#progress i{display:block; height:100%; width:0; background:linear-gradient(90deg,var(--gold-soft),var(--gold)); transition:width .1s linear}
.topbar{
  position:fixed; inset:2px 0 auto 0; z-index:80;
  height:56px;
  display:grid; grid-template-columns:auto 1fr auto; align-items:center;
  gap:.5rem;
  padding:0 clamp(10px,3.4vw,26px);
  background:transparent;
  border-bottom:1px solid transparent;
  transition:background .25s ease, border-color .25s ease, backdrop-filter .25s ease;
}
.topbar.scrolled{
  background:rgba(12,11,9,.82);
  background:color-mix(in srgb, var(--bg) 78%, transparent);
  -webkit-backdrop-filter:blur(12px) saturate(120%);
  backdrop-filter:blur(12px) saturate(120%);
  border-bottom-color:var(--line-soft);
}
.topbar-title{
  justify-self:center;
  font-family:var(--sans);
  font-size:.66rem;
  letter-spacing:.26em;
  text-transform:uppercase;
  color:var(--muted);
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis;
  max-width:42vw;
  opacity:0; transform:translateY(-2px);
  transition:opacity .3s ease, transform .3s ease;
}
.topbar.scrolled .topbar-title{opacity:1; transform:none}
.actions{display:flex; align-items:center; gap:.15rem}
.icon{
  appearance:none; border:1px solid transparent; background:transparent;
  color:var(--muted); cursor:pointer;
  width:38px; height:38px; border-radius:9px;
  display:inline-flex; align-items:center; justify-content:center;
  font-family:var(--sans); font-size:.82rem; letter-spacing:.02em;
  transition:color .2s, background .2s, border-color .2s;
  -webkit-tap-highlight-color:transparent;
}
.icon:hover{color:var(--ink-strong); background:rgba(201,168,106,.07); border-color:var(--line)}
.icon:focus-visible{outline:1px solid var(--gold); outline-offset:2px}
.icon svg{width:17px; height:17px; stroke:currentColor; fill:none; stroke-width:1.5; stroke-linecap:round}
#btnToc{font-size:1rem}
.fs-btn[disabled]{opacity:.3; cursor:default}
.fs-btn[disabled]:hover{background:transparent; border-color:transparent; color:var(--muted)}

/* ---------- cover ---------- */
.cover{
  min-height:100svh;
  display:flex; flex-direction:column; align-items:center; justify-content:center;
  position:relative;
  padding:clamp(5rem,12vh,8rem) 1.4rem 5rem;
  text-align:center;
  overflow:hidden;
}
.cover::before{
  content:""; position:absolute; inset:clamp(14px,2.4vw,26px);
  border:1px solid var(--line);
  pointer-events:none;
}
.cover::after{
  content:""; position:absolute; left:50%; bottom:0; width:min(52rem,90vw); height:1px;
  transform:translateX(-50%);
  background:linear-gradient(90deg,transparent,var(--line),transparent);
  opacity:.5;
}
.cover-inner{max-width:44rem; position:relative; z-index:1}
.cover-author{
  font-family:var(--sans); font-size:.72rem; letter-spacing:.42em;
  text-transform:uppercase; color:var(--gold); margin:0 0 2.2rem;
  padding-left:.42em;
}
.cover-author:empty{display:none}
.cover h1{
  margin:0;
  font-weight:400;
  font-size:clamp(2.5rem,8.2vw,5.1rem);
  line-height:1.03;
  letter-spacing:-.012em;
  color:var(--ink-strong);
}
.cover h1 span{display:block}
.cover h1 span:last-child{font-style:italic; font-size:.92em; color:var(--ink); margin-top:.06em}
.cover-mark{display:flex; align-items:center; justify-content:center; gap:.9rem; margin:2.4rem auto 1.6rem; max-width:16rem}
.cover-mark .line{height:1px; flex:1; background:linear-gradient(90deg,transparent,var(--gold-soft))}
.cover-mark .line:last-child{background:linear-gradient(270deg,transparent,var(--gold-soft))}
.cover-sub{
  font-family:var(--sans); font-size:.7rem; letter-spacing:.3em; text-transform:uppercase;
  color:var(--muted); margin:0;
}
.cover-sub:empty{display:none}
.cover-scroll{
  position:absolute; bottom:clamp(1.4rem,4vh,2.6rem); left:50%; transform:translateX(-50%);
  font-family:var(--sans); font-size:.62rem; letter-spacing:.3em; text-transform:uppercase;
  color:var(--faint); display:flex; flex-direction:column; align-items:center; gap:.55rem;
}
.cover-scroll:hover{color:var(--gold); text-decoration:none}
.cover-scroll .arrow{display:block; width:1px; height:34px; background:linear-gradient(var(--gold-soft),transparent); animation:drip 2.6s ease-in-out infinite}
@keyframes drip{0%,100%{opacity:.35; transform:scaleY(.7)}50%{opacity:1; transform:scaleY(1)}}
.diamond{
  width:6px; height:6px; flex:none;
  transform:rotate(45deg);
  background:var(--gold-soft);
  box-shadow:0 0 0 1px rgba(201,168,106,.12);
}

/* ---------- story ---------- */
.story{padding:clamp(4rem,11vh,8rem) 0 clamp(2.5rem,6vh,4rem)}
.story-head{max-width:var(--measure); margin:0 auto clamp(2.4rem,6vh,3.6rem); padding:0 clamp(18px,6vw,40px); text-align:center}
.story-mark{display:flex; align-items:center; justify-content:center; gap:.8rem; margin:0 auto 1.5rem; max-width:13rem}
.story-mark .line{height:1px; flex:1; background:linear-gradient(90deg,transparent,var(--line))}
.story-mark .line:last-child{background:linear-gradient(270deg,transparent,var(--line))}
.story-head h2{
  margin:0; font-weight:400;
  font-size:clamp(1.55rem,4.3vw,2.35rem);
  line-height:1.2; letter-spacing:.005em;
  color:var(--ink-strong);
}
.prose{max-width:var(--measure); margin:0 auto; padding:0 clamp(18px,6vw,40px)}
.prose p{
  margin:0;
  text-align:left;
  text-wrap:pretty;
  text-indent:1.45em;
  hyphens:auto;
  -webkit-hyphens:auto;
  hanging-punctuation:first;
}
.prose p.first{text-indent:0}
.prose p.dialog{text-indent:0}
.prose p.dialog + p.dialog{margin-top:.15em}
.prose p.opening{
  text-indent:0;
}
.prose p.opening::first-letter{
  float:left;
  font-size:3.5em;
  line-height:.78;
  padding:.06em .13em 0 0;
  color:var(--gold);
  font-weight:400;
}
.prose em{font-style:italic}
.prose p + p{margin-top:0}
.prose .sep{
  display:flex; justify-content:center; align-items:center;
  margin:2.6rem 0;
  text-indent:0;
  gap:1rem;
}
.prose .sep::before,.prose .sep::after{
  content:""; width:2.6rem; height:1px;
  background:linear-gradient(90deg,transparent,var(--line));
}
.prose .sep::after{background:linear-gradient(270deg,transparent,var(--line))}
.datelines{margin:3rem 0 0; text-align:center}
.datelines p{
  margin:0; text-indent:0; text-align:center;
  font-family:var(--sans); font-size:.66rem; letter-spacing:.24em;
  text-transform:uppercase; color:var(--faint);
  line-height:2;
}
h3.part{
  display:flex; align-items:center; gap:1.1rem;
  max-width:var(--measure); margin:clamp(3rem,7vh,4.4rem) auto 1.8rem;
  padding:0 clamp(18px,6vw,40px);
  font-weight:400; font-size:.78rem; letter-spacing:.16em;
  color:var(--gold-soft);
}
h3.part::before,h3.part::after{
  content:""; flex:1; height:1px;
  background:linear-gradient(90deg,transparent,var(--line));
}
h3.part::after{background:linear-gradient(270deg,transparent,var(--line))}
h3.part span{font-family:var(--sans)}
sup.fn{font-size:.6em; line-height:0; vertical-align:super}
sup.fn a{color:var(--gold); padding:0 .1em; text-decoration:none; border-bottom:1px dotted transparent}
sup.fn a:hover{border-bottom-color:var(--gold-soft); text-decoration:none}

/* ---------- notes ---------- */
.notes{padding:clamp(3rem,8vh,6rem) 0 4rem; border-top:1px solid var(--line-soft); margin-top:3rem}
.notes-list{
  list-style:none; max-width:var(--measure); margin:0 auto;
  padding:0 clamp(18px,6vw,40px);
}
.notes-list li{
  position:relative;
  padding-left:2.9rem;
  margin:0 0 1.15rem;
  font-size:.92em;
  line-height:1.62;
  color:var(--muted);
}
.note-n{
  position:absolute; left:0; top:.05em;
  font-family:var(--sans); font-size:.68rem; letter-spacing:.06em;
  color:var(--gold-soft);
}
.note-text em{color:var(--ink)}
.note-back{
  font-size:.9em; color:var(--gold-soft); white-space:nowrap;
  opacity:.7;
}
.note-back:hover{opacity:1}

/* ---------- footer ---------- */
.book-end{
  max-width:var(--measure); margin:0 auto;
  padding:3rem clamp(18px,6vw,40px) 6rem;
  text-align:center;
  border-top:1px solid var(--line-soft);
}
.book-end .mark{display:flex; align-items:center; justify-content:center; gap:.8rem; margin:0 auto 1.6rem; max-width:11rem}
.book-end .mark .line{height:1px; flex:1; background:linear-gradient(90deg,transparent,var(--line))}
.book-end .mark .line:last-child{background:linear-gradient(270deg,transparent,var(--line))}
.book-end p{margin:.35rem 0; font-family:var(--sans); font-size:.64rem; letter-spacing:.26em; text-transform:uppercase; color:var(--faint)}
.book-end a{color:var(--muted)}
.book-end a:hover{color:var(--gold)}

/* ---------- drawer ---------- */
.backdrop{
  position:fixed; inset:0; z-index:95;
  background:rgba(4,4,3,.55);
  -webkit-backdrop-filter:blur(2px); backdrop-filter:blur(2px);
  opacity:0; pointer-events:none; transition:opacity .3s ease;
}
.backdrop.show{opacity:1; pointer-events:auto}
.drawer{
  position:fixed; top:0; bottom:0; left:0; z-index:96;
  width:min(22rem,88vw);
  background:var(--panel);
  border-right:1px solid var(--line);
  transform:translateX(-102%);
  transition:transform .34s cubic-bezier(.22,.61,.36,1);
  display:flex; flex-direction:column;
  box-shadow:30px 0 60px rgba(0,0,0,.35);
}
.drawer.open{transform:none}
.drawer-head{
  padding:1.5rem 1.4rem 1.2rem;
  border-bottom:1px solid var(--line-soft);
  display:flex; align-items:center; justify-content:space-between; gap:1rem;
}
.drawer-head .kicker{font-family:var(--sans); font-size:.6rem; letter-spacing:.3em; text-transform:uppercase; color:var(--gold-soft); display:block; margin-bottom:.4rem}
.drawer-head .name{font-size:1.02rem; color:var(--ink-strong); line-height:1.3}
.drawer-body{overflow-y:auto; padding:1.2rem .8rem 1.6rem; flex:1; overscroll-behavior:contain}
.toc{list-style:none; margin:0; padding:0; counter-reset:none}
.toc-story{margin:0 0 1.4rem}
.toc-link{
  display:flex; gap:.85rem; align-items:baseline;
  padding:.55rem .7rem;
  border-radius:8px;
  color:var(--ink);
  font-size:.95rem; line-height:1.35;
  border-left:2px solid transparent;
  transition:background .2s, color .2s, border-color .2s;
}
.toc-link:hover{background:rgba(201,168,106,.07); text-decoration:none; color:var(--ink-strong)}
.toc-index{
  font-family:var(--sans); font-size:.62rem; letter-spacing:.1em;
  color:var(--gold-soft); min-width:1.1rem;
}
.toc-link.active{background:rgba(201,168,106,.09); border-left-color:var(--gold); color:var(--ink-strong)}
.toc-parts{display:flex; flex-wrap:wrap; gap:.3rem; padding:.55rem .7rem .1rem 2.65rem}
.chip{
  font-family:var(--sans); font-size:.68rem;
  min-width:1.85rem; height:1.85rem; padding:0 .3rem;
  display:inline-flex; align-items:center; justify-content:center;
  border:1px solid var(--line-soft); border-radius:6px;
  color:var(--muted);
  transition:color .2s, border-color .2s, background .2s;
}
.chip:hover{color:var(--ink-strong); border-color:var(--line); text-decoration:none}
.chip.active{color:#1a1408; background:var(--gold); border-color:var(--gold); font-weight:600}
html[data-theme="day"] .chip.active{color:#fffdf7}
.drawer-foot{padding:.9rem 1.4rem 1.4rem; border-top:1px solid var(--line-soft); display:flex; justify-content:space-between; align-items:center; gap:1rem}
.drawer-foot a{font-family:var(--sans); font-size:.64rem; letter-spacing:.2em; text-transform:uppercase; color:var(--muted)}
.drawer-foot a:hover{color:var(--gold)}

/* ---------- note sheet ---------- */
.sheet{
  position:fixed; left:50%; bottom:0; z-index:97;
  width:min(38rem, calc(100% - 1.6rem));
  transform:translate(-50%, calc(100% + 2rem));
  background:var(--panel-2);
  border:1px solid var(--line);
  border-bottom:none;
  border-radius:14px 14px 0 0;
  box-shadow:0 -18px 50px rgba(0,0,0,.45);
  padding:1.1rem 1.35rem 1.15rem;
  transition:transform .32s cubic-bezier(.22,.61,.36,1);
  max-height:min(60vh, 30rem);
  display:flex; flex-direction:column;
}
.sheet.open{transform:translate(-50%,0)}
.sheet-head{display:flex; align-items:center; justify-content:space-between; gap:1rem; margin-bottom:.6rem}
.sheet-head .label{
  font-family:var(--sans); font-size:.62rem; letter-spacing:.24em;
  text-transform:uppercase; color:var(--gold-soft);
}
.sheet-close{
  appearance:none; border:0; background:transparent; color:var(--muted);
  font-size:1.15rem; line-height:1; cursor:pointer; padding:.2rem .35rem; border-radius:6px;
}
.sheet-close:hover{color:var(--ink-strong); background:rgba(201,168,106,.08)}
.sheet-body{overflow-y:auto; font-size:.95rem; line-height:1.65; color:var(--ink); overscroll-behavior:contain}
.sheet-body .note-text{color:var(--ink)}
.sheet-foot{margin-top:.75rem; padding-top:.7rem; border-top:1px solid var(--line-soft)}
.sheet-foot a{font-family:var(--sans); font-size:.62rem; letter-spacing:.2em; text-transform:uppercase; color:var(--muted)}
.sheet-foot a:hover{color:var(--gold)}
.sheet-foot:empty{display:none}

/* ---------- floating ---------- */
#toTop{
  position:fixed; right:clamp(12px,3vw,26px); bottom:clamp(14px,3vh,26px); z-index:85;
  width:40px; height:40px; border-radius:50%;
  border:1px solid var(--line); background:rgba(20,18,14,.9);
  background:color-mix(in srgb, var(--panel) 88%, transparent);
  -webkit-backdrop-filter:blur(8px); backdrop-filter:blur(8px);
  color:var(--muted); cursor:pointer;
  display:flex; align-items:center; justify-content:center;
  opacity:0; pointer-events:none; transform:translateY(8px);
  transition:opacity .25s, transform .25s, color .2s;
}
#toTop.show{opacity:1; pointer-events:auto; transform:none}
#toTop:hover{color:var(--gold)}
.toast{
  position:fixed; left:50%; bottom:1.2rem; z-index:86;
  transform:translate(-50%, 1.6rem);
  background:var(--panel-2); border:1px solid var(--line);
  border-radius:999px; padding:.55rem 1rem;
  font-family:var(--sans); font-size:.72rem; letter-spacing:.04em; color:var(--muted);
  box-shadow:0 12px 30px rgba(0,0,0,.35);
  display:flex; align-items:center; gap:.9rem;
  opacity:0; pointer-events:none; transition:opacity .3s, transform .3s;
}
.toast.show{opacity:1; transform:translate(-50%,0); pointer-events:auto}
.toast button{
  appearance:none; border:0; background:transparent; padding:0;
  font:inherit; color:var(--gold); cursor:pointer; letter-spacing:.06em;
}
.toast button:hover{text-decoration:underline}
body.lock{overflow:hidden}
:target{scroll-margin-top:86px}
[id]{scroll-margin-top:86px}

@media (max-width:520px){
  .topbar{height:52px}
  .topbar-title{display:none}
  .icon{width:36px; height:36px}
  .cover h1{font-size:clamp(2.15rem,10.5vw,3.1rem)}
  .cover-author{font-size:.64rem; letter-spacing:.34em}
  .prose p{text-indent:1.3em}
  .sheet{width:100%; border-radius:12px 12px 0 0}
}
@media (prefers-reduced-motion: reduce){
  html{scroll-behavior:auto}
  *,*::before,*::after{animation:none!important; transition:none!important}
}
@media print{
  html{font-size:11pt}
  body{background:#fff; color:#111}
  .topbar,#progress,.drawer,.backdrop,.sheet,#toTop,.toast,.cover-scroll,body::after{display:none!important}
  .cover{min-height:auto; page-break-after:always}
  .story{page-break-before:always}
  .prose p{text-indent:1.5em}
  .datelines p{color:#555}
}
"""

# ---------------------------------------------------------------- JavaScript
# Вместо ключей вида 'sv:fs' используется общий префикс __KEY__, который
# подставляет render_document() — у каждой книги свой «хранилище».
JS = r"""
(function(){
  "use strict";
  var P='__KEY__';
  var root=document.documentElement;
  var bar=document.getElementById('progressBar');
  var topbar=document.querySelector('.topbar');
  var drawer=document.getElementById('drawer');
  var backdrop=document.getElementById('backdrop');
  var btnToc=document.getElementById('btnToc');
  var sheet=document.getElementById('sheet');
  var sheetBody=document.getElementById('sheetBody');
  var sheetLabel=document.getElementById('sheetLabel');
  var toTop=document.getElementById('toTop');
  var toast=document.getElementById('toast');
  var toastText=document.getElementById('toastText');
  var fs=parseFloat(localStorage.getItem(P+':fs')||'')||18;
  var lastFocus=null;

  function store(k,v){try{localStorage.setItem(k,v)}catch(e){}}
  function load(k){try{return localStorage.getItem(k)}catch(e){return null}}

  /* font size */
  function applyFs(){
    fs=Math.min(22,Math.max(16,fs));
    root.style.fontSize=fs+'px';
    document.getElementById('fsDown').disabled=fs<=16;
    document.getElementById('fsUp').disabled=fs>=22;
    store(P+':fs',String(fs));
  }
  document.getElementById('fsDown').addEventListener('click',function(){fs-=1;applyFs()});
  document.getElementById('fsUp').addEventListener('click',function(){fs+=1;applyFs()});
  applyFs();

  /* theme */
  var themeBtn=document.getElementById('btnTheme');
  function paintTheme(){
    var night=root.getAttribute('data-theme')!=='day';
    themeBtn.textContent=night?'☾':'☀';
    themeBtn.setAttribute('aria-label',night?'Дневная тема':'Ночная тема');
    themeBtn.setAttribute('title',night?'Дневная тема':'Ночная тема');
  }
  themeBtn.addEventListener('click',function(){
    var night=root.getAttribute('data-theme')!=='day';
    root.setAttribute('data-theme',night?'day':'night');
    store(P+':theme',night?'day':'night');
    paintTheme();
  });
  paintTheme();

  /* drawer */
  function openDrawer(){
    lastFocus=document.activeElement;
    drawer.classList.add('open');
    backdrop.classList.add('show');
    btnToc.setAttribute('aria-expanded','true');
    document.body.classList.add('lock');
    var first=drawer.querySelector('a,button');
    if(first) first.focus({preventScroll:true});
  }
  function closeDrawer(){
    drawer.classList.remove('open');
    backdrop.classList.remove('show');
    btnToc.setAttribute('aria-expanded','false');
    document.body.classList.remove('lock');
    if(lastFocus) lastFocus.focus({preventScroll:true});
  }
  btnToc.addEventListener('click',function(){
    drawer.classList.contains('open')?closeDrawer():openDrawer();
  });
  document.getElementById('drawerClose').addEventListener('click',closeDrawer);
  backdrop.addEventListener('click',closeDrawer);
  drawer.addEventListener('click',function(e){
    if(e.target.closest('a')) closeDrawer();
  });

  /* note sheet */
  function closeSheet(){
    sheet.classList.remove('open');
    if(lastFocus) lastFocus.focus({preventScroll:true});
  }
  document.getElementById('sheetClose').addEventListener('click',closeSheet);
  document.addEventListener('click',function(e){
    var a=e.target.closest('sup.fn a');
    if(!a) return;
    e.preventDefault();
    var n=a.textContent.trim();
    var li=document.getElementById('fn-'+n);
    sheetLabel.textContent='Примечание '+n;
    if(li){
      var clone=li.querySelector('.note-text').cloneNode(true);
      var back=clone.querySelector('.note-back');
      if(back) back.remove();
      sheetBody.innerHTML=clone.innerHTML;
    } else {
      sheetBody.textContent='Примечание не найдено.';
    }
    lastFocus=a;
    sheet.classList.add('open');
  });

  document.addEventListener('keydown',function(e){
    if(e.key==='Escape'){
      if(sheet.classList.contains('open')) closeSheet();
      else if(drawer.classList.contains('open')) closeDrawer();
    }
  });

  /* progress + chrome + spy + restore */
  var heads=Array.prototype.slice.call(document.querySelectorAll('main [data-spy]'));
  var links={};
  Array.prototype.forEach.call(document.querySelectorAll('.toc a[data-spy]'),function(a){
    links[a.getAttribute('data-spy')]=a;
  });
  var current=null;
  function spy(){
    var best=null;
    for(var i=0;i<heads.length;i++){
      var el=heads[i];
      if(el.getBoundingClientRect().top<=150) best=el; else break;
    }
    var id=best?best.id:null;
    if(id===current) return;
    current=id;
    Object.keys(links).forEach(function(k){
      links[k].classList.remove('active');
      links[k].removeAttribute('aria-current');
    });
    if(!id) return;
    var active=links[id];
    if(!active) return;
    active.classList.add('active');
    active.setAttribute('aria-current','location');
    var story=active.closest('.toc-story');
    if(story){
      var storyLink=story.querySelector('.toc-link');
      if(storyLink && storyLink!==active){
        storyLink.classList.add('active');
        storyLink.setAttribute('aria-current','location');
      }
    }
  }
  var ticking=false;
  function onScroll(){
    if(ticking) return;
    ticking=true;
    requestAnimationFrame(function(){
      ticking=false;
      var h=document.documentElement.scrollHeight-window.innerHeight;
      var y=window.scrollY||document.documentElement.scrollTop;
      bar.style.width=(h>0?Math.min(100,Math.max(0,y/h*100)):0)+'%';
      topbar.classList.toggle('scrolled',y>40);
      toTop.classList.toggle('show',y>window.innerHeight*1.2);
      spy();
      store(P+':pos',String(Math.round(y)));
    });
  }
  window.addEventListener('scroll',onScroll,{passive:true});
  window.addEventListener('resize',onScroll,{passive:true});
  window.addEventListener('load',onScroll);

  toTop.addEventListener('click',function(){
    window.scrollTo({top:0,behavior:'smooth'});
  });

  /* restore position */
  var saved=parseInt(load(P+':pos')||'0',10);
  if(saved>400){
    window.addEventListener('load',function(){
      window.scrollTo(0,saved);
      toastText.textContent='Продолжаем с того места, где вы остановились';
      toast.classList.add('show');
      setTimeout(function(){toast.classList.remove('show')},5200);
    });
  }
  document.getElementById('toStart').addEventListener('click',function(){
    toast.classList.remove('show');
    window.scrollTo({top:0,behavior:'smooth'});
  });

  /* smooth anchor offset for note backlinks */
  document.addEventListener('click',function(e){
    var a=e.target.closest('a[href^="#fnref-"]');
    if(!a) return;
    var t=document.getElementById(a.getAttribute('href').slice(1));
    if(!t) return;
    e.preventDefault();
    var sup=t.closest('sup')||t;
    sup.scrollIntoView({block:'center'});
    sup.style.transition='background .5s';
    var old=sup.style.background;
    sup.style.background='rgba(201,168,106,.35)';
    setTimeout(function(){sup.style.background=old},900);
  });
})();
"""

# ---------------------------------------------------------------- шаблон
HTML = """<!doctype html>
<html lang="%(lang)s" data-theme="%(theme)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>%(title)s — %(author)s</title>
<meta name="author" content="%(author)s">
<meta name="description" content="%(desc)s">
<meta name="color-scheme" content="dark light">
<script>
try{
  var P='%(key)s';
  var t=localStorage.getItem(P+':theme');
  if(t==='day')document.documentElement.setAttribute('data-theme','day');
  var f=parseFloat(localStorage.getItem(P+':fs')||'');
  if(f>=16&&f<=22)document.documentElement.style.fontSize=f+'px';
}catch(e){}
</script>
<style>%(css)s</style>
</head>
<body>
<a class="skip" href="#book">Перейти к книге</a>
<div id="progress" aria-hidden="true"><i id="progressBar"></i></div>

<header class="topbar">
  <button class="icon" id="btnToc" aria-label="Содержание" aria-controls="drawer" aria-expanded="false">
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
  </button>
  <div class="topbar-title">%(title)s</div>
  <div class="actions">
    <button class="icon fs-btn" id="fsDown" aria-label="Уменьшить шрифт" title="Меньше">A−</button>
    <button class="icon fs-btn" id="fsUp" aria-label="Увеличить шрифт" title="Больше">A+</button>
    <button class="icon" id="btnTheme" aria-label="Дневная тема" title="Дневная тема">☾</button>
  </div>
</header>

<div class="backdrop" id="backdrop"></div>
<nav class="drawer" id="drawer" aria-label="Содержание">
  <div class="drawer-head">
    <div>
      <span class="kicker">%(author)s</span>
      <span class="name">%(title)s</span>
    </div>
    <button class="icon" id="drawerClose" aria-label="Закрыть содержание">✕</button>
  </div>
  <div class="drawer-body">
    <ol class="toc">
%(toc)s
    </ol>
  </div>
  <div class="drawer-foot">
    %(notes_link)s
    <a href="#top">Наверх ↑</a>
  </div>
</nav>

<main id="book">
<section class="cover" id="top" aria-label="Обложка">
  <div class="cover-inner">
    <p class="cover-author">%(author)s</p>
    <h1>%(cover_lines)s</h1>
    <div class="cover-mark" aria-hidden="true"><span class="line"></span><span class="diamond"></span><span class="line"></span></div>
    <p class="cover-sub">%(subtitle)s</p>
  </div>
  <a class="cover-scroll" href="#%(first_anchor)s">читать<span class="arrow" aria-hidden="true"></span></a>
</section>

%(stories)s

%(notes_section)s

<footer class="book-end">
  <div class="mark" aria-hidden="true"><span class="line"></span><span class="diamond"></span><span class="line"></span></div>
  <p>%(author)s</p>
  <p>%(title)s</p>
  <p><a href="#top">К началу ↑</a></p>
</footer>
</main>

<div class="sheet" id="sheet" role="dialog" aria-labelledby="sheetLabel" aria-modal="false">
  <div class="sheet-head">
    <span class="label" id="sheetLabel">Примечание</span>
    <button class="sheet-close" id="sheetClose" aria-label="Закрыть примечание">✕</button>
  </div>
  <div class="sheet-body" id="sheetBody"></div>
  <div class="sheet-foot"><a href="#notes" id="sheetAll">Все примечания →</a></div>
</div>

<button id="toTop" aria-label="Наверх">↑</button>
<div class="toast" id="toast" role="status">
  <span id="toastText">Продолжаем с того места</span>
  <button id="toStart">в начало</button>
</div>

<script>%(js)s</script>
</body>
</html>
"""


def render_document(parts: dict) -> str:
    """Подставляет данные в шаблон (JS — с заменой ключа хранилища)."""
    parts = dict(parts)
    parts["js"] = JS.replace("__KEY__", parts.get("key", "eb"))
    return HTML % parts
