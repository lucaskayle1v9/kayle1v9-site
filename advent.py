#!/usr/bin/env python3
"""Advent calendar section on kayle1v9.com (December 2026): one thumbnail test behind every door.

Doors 2 to 31 (no door 1, the series starts on 2 Dec) each show the picture Lucas is testing on YouTube that day.
A door opens on its own date (Europe/Berlin). Every visitor opens doors for themselves; which doors they
opened is kept in their browser (localStorage). The section shows from 1 Dec 2026 to 6 Jan 2027 and hides
itself outside that window, so nothing has to be switched off by hand.

Pictures live in advent/<day>.webp. To add one:   python3 advent.py add <day> <image file>
(resizes to 1280x720 webp), then rebuild or run   python3 advent.py index.html   to write the list of
pictures into the page. make_site.py calls add_translations() and apply() on every build, so the nightly
sync keeps the section even though the artifact itself does not have it.
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, 'advent')
START, END = '<!--ADVENT:start-->', '<!--ADVENT:end-->'
ANCHOR = '<section id="videos">'

CFG = {
    "from": "2026-12-01", "to": "2027-01-06",   # section visible on these days (Berlin time)
    "month": "2026-12", "first": 2, "last": 31,  # doors 2-31 (there is no door 1, the series starts on 2 Dec)
    # door positions on the calendar (shuffled like a real advent calendar, same for everyone)
    # door -> YouTube video of that day; its thumbnail is used when advent/<day>.webp does not exist,
    # and the big view links to the video
    "videos": {"2": "jZyeKkmd8N8", "3": "QGW2XBCZmds", "4": "XoxvfaVOk4o", "5": "fDKNu5nKVBw", "6": "Scw50ZqiNtw", "7": "fdJ-mkKUq4A", "8": "b9qz1HplblI", "9": "ND2ywQc-rBI", "10": "g3cpSb2SvFs", "12": "BFpHK3A0ceU", "13": "jfGc4iA_qBU"},
    "order": [17, 4, 25, 9, 30, 13, 22, 6, 28, 11, 19, 2, 26, 15, 8, 31, 20, 3, 24, 12, 29, 7, 16, 23, 10, 27, 5, 18, 14, 21],
}

HTML = r"""__START__
<section id="advent" hidden>
<style>
#advent{position:relative;overflow:hidden}
#advent .wrap{position:relative}
#advent .adhead{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:12px 24px}
#advent .adcount{color:var(--gold);font-weight:700;font-size:.95rem;white-space:nowrap}
#advent .adgrid{display:grid;grid-template-columns:repeat(10,minmax(0,1fr));gap:10px;margin-top:26px}
.adoor{position:relative;aspect-ratio:16/10;border:0;padding:0;border-radius:14px;background:#0E1730;cursor:pointer;perspective:700px;font:inherit;color:#F5F8FD}
.adoor .adimg{position:absolute;inset:0;border-radius:14px;overflow:hidden;background:radial-gradient(circle at 50% 40%,#1d2b55,#0B1226)}
.adoor .adimg img{width:100%;height:100%;object-fit:cover;display:block}
.adoor .adflap{position:absolute;inset:0;border-radius:14px;transform-origin:0 50%;transition:transform .9s cubic-bezier(.3,1.2,.4,1),opacity .4s .55s;display:grid;place-items:center;
  background:linear-gradient(145deg,#1A2A57,#101B3B 60%,#0C1530);border:1.5px solid rgba(240,185,75,.45);box-shadow:inset 0 0 0 4px rgba(240,185,75,.08)}
.adoor .adflap::before{content:"";position:absolute;inset:7px;border-radius:9px;border:1px dashed rgba(240,185,75,.28)}
.adoor .adflap::after{content:"";position:absolute;right:12%;top:50%;width:6px;height:6px;margin-top:-3px;border-radius:50%;background:#F0B94B;box-shadow:0 0 8px rgba(240,185,75,.8)}
.adoor .adn{position:relative;font-family:"Big Shoulders Display","Arial Narrow",Impact,sans-serif;font-size:clamp(1.4rem,2.6vw,2.2rem);font-weight:800;line-height:1;color:#F0B94B;text-shadow:0 2px 10px rgba(0,0,0,.5)}
.adoor.lock .adflap{filter:saturate(.5) brightness(.8)}
.adoor.lock .adn{color:#8C9BBD}
.adoor.ready .adflap{border-color:#F0B94B;animation:adglow 2.2s ease-in-out infinite}
.adoor.open .adflap{transform:rotateY(-105deg);opacity:0;pointer-events:none}
.adoor.empty .adimg{display:grid;place-items:center;color:#8C9BBD;font-size:.8rem;text-align:center;padding:6px}
.adoor.today::after{content:"";position:absolute;inset:-4px;border-radius:17px;border:2px solid #F0B94B;pointer-events:none}
.adoor.shake{animation:adshake .45s}
.adoor:focus-visible{outline:3px solid #F0B94B;outline-offset:3px}
.adoor.open:hover .adimg img{transform:scale(1.05)}
.adoor .adimg img{transition:transform .5s}
@keyframes adglow{50%{box-shadow:inset 0 0 0 4px rgba(240,185,75,.2),0 0 24px rgba(240,185,75,.45)}}
@keyframes adshake{20%,60%{transform:translateX(-5px)}40%,80%{transform:translateX(5px)}}
#advent .admsg{min-height:1.6em;margin:16px 0 0;color:var(--muted);font-size:.95rem}
#advent .adnote{margin-top:6px;color:var(--muted);font-size:.9rem}
#adbox{position:fixed;inset:0;z-index:200;display:grid;place-items:center;padding:20px;background:rgba(5,9,22,.86);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px)}
#adbox[hidden]{display:none}
#adbox figure{margin:0;max-width:min(1100px,100%);width:100%}
#adbox img{width:100%;aspect-ratio:16/9;object-fit:contain;border-radius:14px;background:#000;box-shadow:0 30px 80px rgba(0,0,0,.6)}
#adbox figcaption{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-top:12px;color:#F5F8FD;font-weight:600}
#adbox #adyt{display:inline-block;margin-left:12px;color:#F0B94B;font-weight:600;white-space:nowrap}
#adbox figcaption{flex-wrap:wrap}
@media (max-width:520px){#adbox #adyt{display:block;margin:4px 0 0}}
#adbox .adbtns{display:flex;gap:8px}
#adbox button{min-width:44px;min-height:44px;border-radius:99px;border:1.5px solid rgba(240,185,75,.6);background:rgba(15,26,51,.8);color:#F5F8FD;font:inherit;font-weight:600;padding:0 16px;cursor:pointer}
#adbox button:disabled{opacity:.35;cursor:default}
@media (max-width:900px){#advent .adgrid{grid-template-columns:repeat(6,minmax(0,1fr))}}
@media (max-width:520px){#advent .adgrid{grid-template-columns:repeat(5,minmax(0,1fr));gap:7px}.adoor,.adoor .adimg,.adoor .adflap{border-radius:10px}}
@media (prefers-reduced-motion:reduce){.adoor .adflap{transition:none}.adoor.ready .adflap,.adoor.shake{animation:none}}
</style>
  <div class="wrap">
    <div class="adhead">
      <div>
        <h2>Advent calendar</h2>
        <p class="lead">Behind every door is a thumbnail I'm testing on YouTube, from December 2 to 31. One new door every day.</p>
      </div>
      <span class="adcount" id="adcount"></span>
    </div>
    <div class="adgrid" id="adgrid"></div>
    <p class="admsg" id="admsg" aria-live="polite"></p>
    <p class="adnote">Which one would you click? Tell me under my latest video.</p>
  </div>
  <div id="adbox" hidden role="dialog" aria-modal="true" aria-label="Advent calendar">
    <figure><img id="adimg" alt=""><figcaption><span><span id="adcap"></span> <a id="adyt" target="_blank" rel="noopener" hidden>Watch on YouTube</a></span><span class="adbtns"><button type="button" id="adprev" aria-label="Previous">‹</button><button type="button" id="adnext" aria-label="Next">›</button><button type="button" id="adclose">Close</button></span></figcaption></figure>
  </div>
<script>
(function(){
  var A = __CFG__;
  var sec = document.getElementById("advent"); if(!sec) return;
  var today = ""; try{ today = new Date().toLocaleDateString("sv-SE", {timeZone: "Europe/Berlin"}); }catch(e){}
  if(!today || today < A.from || today > A.to) return;
  sec.hidden = false;
  var dayNow = today.slice(0, 7) === A.month ? +today.slice(8, 10) : (today > A.month ? 99 : 0);
  var KEY = "k1v9-advent-" + A.month, seen = {};
  try{ (JSON.parse(localStorage.getItem(KEY) || "[]") || []).forEach(function(d){ seen[d] = 1; }); }catch(e){}
  function save(){ try{ localStorage.setItem(KEY, JSON.stringify(Object.keys(seen).map(Number))); }catch(e){} }
  var grid = document.getElementById("adgrid"), msg = document.getElementById("admsg"), cnt = document.getElementById("adcount");
  var doors = {};
  function say(t){ msg.textContent = t; }
  function count(){ var n = 0; for(var d = A.first; d <= A.last; d++) if(seen[d] && A.pics[d] && d <= dayNow) n++; cnt.textContent = n + " / " + (A.last - A.first + 1) + " opened"; }
  function img(d){ var im = new Image(); im.alt = "Thumbnail test, December " + d; im.loading = "lazy"; im.decoding = "async"; im.src = A.pics[d]; return im; }
  A.order.forEach(function(d){
    var b = document.createElement("button"); b.type = "button"; b.className = "adoor"; b.dataset.d = d;
    var pic = document.createElement("div"); pic.className = "adimg";
    var flap = document.createElement("div"); flap.className = "adflap";
    var n = document.createElement("span"); n.className = "adn"; n.textContent = d; n.setAttribute("data-noi18n", ""); flap.appendChild(n);
    b.appendChild(pic); b.appendChild(flap); grid.appendChild(b); doors[d] = b;
    if(d === dayNow) b.classList.add("today");
    if(d < A.first){ b.classList.add("empty"); if(d <= dayNow){ b.classList.add("open"); pic.textContent = "Empty"; } }
    else if(d > dayNow) b.classList.add("lock");
    else if(seen[d] && A.pics[d]){ b.classList.add("open"); pic.appendChild(img(d)); }
    else b.classList.add("ready");
    b.setAttribute("aria-label", "Door " + d);
    b.addEventListener("click", function(){ tap(d); });
  });
  count();
  function tap(d){
    var b = doors[d];
    if(d > dayNow){
      b.classList.remove("shake"); void b.offsetWidth; b.classList.add("shake");
      var k = d - dayNow; say(k === 1 ? "Opens tomorrow" : "Opens in " + k + " days"); return;
    }
    if(d < A.first){ say("Door 1 is empty. The calendar starts on December 2."); return; }
    if(!A.pics[d]){ say("Today's picture is on its way. Check back later today."); return; }
    if(!b.classList.contains("open")){
      var pic = b.querySelector(".adimg"); if(!pic.firstChild) pic.appendChild(img(d));
      b.classList.remove("ready"); b.classList.add("open"); seen[d] = 1; save(); count(); say("");
      return;
    }
    show(d);
  }
  // big view of an opened door, with previous / next through the doors this visitor has opened
  // the section is its own stacking layer (z-index 1), so later sections would sit on top of the big view: move it to <body>
  var box = document.getElementById("adbox"); document.body.appendChild(box);
  var bim = document.getElementById("adimg"), cap = document.getElementById("adcap");
  var cur = 0;
  function list(){ var l = []; for(var d = A.first; d <= Math.min(A.last, dayNow); d++) if(seen[d] && A.pics[d]) l.push(d); return l; }
  function show(d){
    cur = d; var l = list(), i = l.indexOf(d);
    bim.src = A.pics[d]; bim.alt = "Thumbnail test, December " + d; cap.textContent = "December " + d;
    var yt = document.getElementById("adyt"), vid = (A.videos || {})[d]; yt.hidden = !vid; if(vid) yt.href = "https://www.youtube.com/watch?v=" + vid;
    document.getElementById("adprev").disabled = i <= 0; document.getElementById("adnext").disabled = i < 0 || i >= l.length - 1;
    if(box.hidden){ box.hidden = false; document.getElementById("adclose").focus(); }
  }
  function step(k){ var l = list(), i = l.indexOf(cur) + k; if(i >= 0 && i < l.length) show(l[i]); }
  function hide(){ box.hidden = true; if(doors[cur]) doors[cur].focus(); }
  document.getElementById("adprev").onclick = function(){ step(-1); };
  document.getElementById("adnext").onclick = function(){ step(1); };
  document.getElementById("adclose").onclick = hide;
  box.addEventListener("click", function(e){ if(e.target === box) hide(); });
  document.addEventListener("keydown", function(e){ if(box.hidden) return; if(e.key === "Escape") hide(); else if(e.key === "ArrowLeft") step(-1); else if(e.key === "ArrowRight") step(1); });
})();
</script>
</section>
__END__
"""

I18N = {
    "Advent calendar": {"de": "Adventskalender", "es": "Calendario de Adviento", "pt": "Calendário do Advento", "fr": "Calendrier de l'Avent",
        "tr": "Advent takvimi", "ko": "어드벤트 캘린더", "zh": "降临节日历", "ja": "アドベントカレンダー", "ru": "Адвент-календарь"},
    "Behind every door is a thumbnail I'm testing on YouTube, from December {n0} to {n1}. One new door every day.": {
        "de": "Hinter jedem Türchen steckt ein Thumbnail, das ich auf YouTube teste, vom {n0}. bis {n1}. Dezember. Jeden Tag ein neues Türchen.",
        "es": "Detrás de cada puerta hay una miniatura que estoy probando en YouTube, del {n0} al {n1} de diciembre. Una puerta nueva cada día.",
        "pt": "Atrás de cada porta há uma thumbnail que estou testando no YouTube, de {n0} a {n1} de dezembro. Uma porta nova por dia.",
        "fr": "Derrière chaque porte se cache une miniature que je teste sur YouTube, du {n0} au {n1} décembre. Une nouvelle porte chaque jour.",
        "tr": "Her kapının arkasında YouTube'da denediğim bir küçük resim var, {n0}-{n1} Aralık arası. Her gün yeni bir kapı.",
        "ko": "문마다 제가 YouTube에서 테스트 중인 썸네일이 숨어 있어요. 12월 {n0}일부터 {n1}일까지, 매일 새 문이 열립니다.",
        "zh": "每扇门后都是我在 YouTube 上测试的一张缩略图，12 月 {n0} 日至 {n1} 日，每天开一扇新门。",
        "ja": "扉の向こうには、私がYouTubeで試しているサムネイルが1枚ずつ。12月{n0}日から{n1}日まで、毎日新しい扉が開きます。",
        "ru": "За каждой дверцей — превью, которое я тестирую на YouTube, с {n0} по {n1} декабря. Каждый день новая дверца."},
    "Which one would you click? Tell me under my latest video.": {
        "de": "Welches würdest du anklicken? Schreib's mir unter mein neuestes Video.",
        "es": "¿Cuál pulsarías tú? Dímelo en mi último vídeo.", "pt": "Em qual você clicaria? Me conta no meu vídeo mais recente.",
        "fr": "Laquelle tu cliquerais ? Dis-le-moi sous ma dernière vidéo.", "tr": "Hangisine tıklardın? Son videomun altına yaz.",
        "ko": "어떤 걸 누르겠어요? 최신 영상 댓글로 알려 주세요.", "zh": "你会点哪一个？在我最新的视频下告诉我。",
        "ja": "どれをクリックしたくなる？最新動画のコメントで教えてね。", "ru": "На какое ты бы кликнул? Напиши под моим последним видео."},
    "{n0} / {n1} opened": {"de": "{n0} / {n1} geöffnet", "es": "{n0} / {n1} abiertas", "pt": "{n0} / {n1} abertas", "fr": "{n0} / {n1} ouvertes",
        "tr": "{n0} / {n1} açıldı", "ko": "{n0} / {n1} 열림", "zh": "已开 {n0} / {n1}", "ja": "{n0} / {n1} 開封", "ru": "Открыто {n0} / {n1}"},
    "Opens tomorrow": {"de": "Öffnet morgen", "es": "Se abre mañana", "pt": "Abre amanhã", "fr": "S'ouvre demain", "tr": "Yarın açılıyor",
        "ko": "내일 열려요", "zh": "明天开启", "ja": "明日オープン", "ru": "Откроется завтра"},
    "Opens in {n0} days": {"de": "Öffnet in {n0} Tagen", "es": "Se abre en {n0} días", "pt": "Abre em {n0} dias", "fr": "S'ouvre dans {n0} jours",
        "tr": "{n0} gün sonra açılıyor", "ko": "{n0}일 후에 열려요", "zh": "{n0} 天后开启", "ja": "あと{n0}日でオープン", "ru": "Откроется через {n0} дн."},
    "Door {n0} is empty. The calendar starts on December {n1}.": {
        "de": "Türchen {n0} ist leer. Der Kalender startet am {n1}. Dezember.", "es": "La puerta {n0} está vacía. El calendario empieza el {n1} de diciembre.",
        "pt": "A porta {n0} está vazia. O calendário começa em {n1} de dezembro.", "fr": "La porte {n0} est vide. Le calendrier commence le {n1} décembre.",
        "tr": "{n0}. kapı boş. Takvim {n1} Aralık'ta başlıyor.", "ko": "{n0}번 문은 비어 있어요. 캘린더는 12월 {n1}일에 시작해요.",
        "zh": "{n0} 号门是空的，日历从 12 月 {n1} 日开始。", "ja": "{n0}番の扉は空です。カレンダーは12月{n1}日から。", "ru": "Дверца {n0} пустая. Календарь начинается {n1} декабря."},
    "Today's picture is on its way. Check back later today.": {
        "de": "Das Bild von heute kommt gleich. Schau später nochmal vorbei.", "es": "La imagen de hoy está en camino. Vuelve más tarde.",
        "pt": "A imagem de hoje está a caminho. Volte mais tarde.", "fr": "L'image du jour arrive. Repasse plus tard.",
        "tr": "Bugünün görseli yolda. Daha sonra tekrar bak.", "ko": "오늘의 이미지는 곧 올라와요. 나중에 다시 와 주세요.",
        "zh": "今天的图片马上就来，稍后再来看看。", "ja": "今日の画像はもうすぐ。あとでまた見に来てね。", "ru": "Сегодняшняя картинка уже в пути. Загляни позже."},
    "December {n0}": {"de": "{n0}. Dezember", "es": "{n0} de diciembre", "pt": "{n0} de dezembro", "fr": "{n0} décembre", "tr": "{n0} Aralık",
        "ko": "12월 {n0}일", "zh": "12 月 {n0} 日", "ja": "12月{n0}日", "ru": "{n0} декабря"},
    "Empty": {"de": "Leer", "es": "Vacía", "pt": "Vazia", "fr": "Vide", "tr": "Boş", "ko": "비어 있음", "zh": "空", "ja": "空っぽ", "ru": "Пусто"},
}


def pictures():
    pics = {}
    if os.path.isdir(DIR):
        for f in sorted(os.listdir(DIR)):
            m = re.fullmatch(r'(\d{1,2})\.(webp|jpg|jpeg|png)', f)
            if m and CFG['first'] <= int(m.group(1)) <= CFG['last']:
                h = hashlib.sha1(open(os.path.join(DIR, f), 'rb').read()).hexdigest()[:8]
                pics[int(m.group(1))] = 'advent/%s?v=%s' % (f, h)
    for d, vid in CFG.get('videos', {}).items():
        pics.setdefault(int(d), 'https://i.ytimg.com/vi/%s/maxresdefault.jpg' % vid)
    return pics


def strip(html):
    return re.sub(r'\n?' + re.escape(START) + r'.*?' + re.escape(END) + r'\n?', '\n', html, flags=re.S) if START in html else html


def apply(html):
    html = strip(html)
    if html.count(ANCHOR) != 1:
        print('advent: no anchor found, section skipped')
        return html
    cfg = dict(CFG, pics={str(k): v for k, v in pictures().items()})
    block = (HTML.replace('__CFG__', json.dumps(cfg, separators=(',', ':')))
                 .replace('__START__', START).replace('__END__', END))
    return html.replace(ANCHOR, block + ANCHOR, 1)


def add_translations(repo=HERE):
    changed = False
    for code in sorted({c for v in I18N.values() for c in v}):
        p = os.path.join(repo, 'i18n', code + '.json')
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding='utf-8'))
        new = {k: v[code] for k, v in I18N.items() if code in v and d.get(k) != v[code]}
        if new:
            d.update(new)
            open(p, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=0) + '\n')
            changed = True
    return changed


def add_picture(day, src):
    from PIL import Image
    os.makedirs(DIR, exist_ok=True)
    im = Image.open(src).convert('RGB')
    w, h = im.size                     # crop to 16:9 from the centre, then 1280x720
    if w * 9 > h * 16:
        nw = h * 16 // 9; im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    elif w * 9 < h * 16:
        nh = w * 9 // 16; im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    im = im.resize((1280, 720), Image.LANCZOS)
    for f in os.listdir(DIR):
        if re.fullmatch(r'%d\.(webp|jpg|jpeg|png)' % day, f):
            os.remove(os.path.join(DIR, f))
    out = os.path.join(DIR, '%d.webp' % day)
    im.save(out, 'WEBP', quality=84, method=6)
    print('advent: door', day, '->', out, os.path.getsize(out) // 1024, 'KB')


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == 'add':
        add_picture(int(sys.argv[2]), sys.argv[3])
        sys.exit(0)
    sys.path.insert(0, HERE)
    import i18n
    path = sys.argv[1]
    s = open(path, encoding='utf-8').read()
    add_translations()
    new = hashlib.sha1(json.dumps(i18n.load(HERE), sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]
    for old in sorted(set(re.findall(r'\.json\?v=([0-9a-f]{10})', s))):
        if old != new:
            print('i18n version', old, '->', new, 'replaced', s.count(old))
            s = s.replace(old, new)
    s = apply(s)
    open(path, 'w', encoding='utf-8').write(s)
    print('advent: %d pictures' % len(pictures()))
