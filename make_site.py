#!/usr/bin/env python3
"""Turn the published artifact HTML into a standalone index.html for kayle1v9.com.
usage: make_site.py <artifact-html> <out-dir>"""
import re, sys, os
src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
i = s.find('<!DOCTYPE html>')
if i > 0 and s[:i].lower().startswith('<!doctype html><html><head>'):
    s = s[i:]
s = re.sub(r'\s*</body></html>\s*$', '\n', s) if s.count('</html>') > 1 else s
site = 'https://kayle1v9.com/'
extra = ('<link rel="canonical" href="%s">\n<meta property="og:url" content="%s">\n'
         '<meta property="og:image" content="%sog-image.png">\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
         '<meta property="og:image:alt" content="Kayle 1v9: Kayle coaching, live builds and minigames">\n<meta name="twitter:image" content="%sog-image.png">\n'
         '<meta property="og:site_name" content="Kayle 1v9">\n<link rel="icon" href="favicon.png" type="image/png">\n<link rel="apple-touch-icon" href="apple-touch-icon.png">\n') % (site, site, site, site)
s = s.replace('<meta name="twitter:card" content="summary_large_image">', '<meta name="twitter:card" content="summary_large_image">\n' + extra, 1)
assert 'og-image.png' in s, 'meta anchor not found'

# --- Booked coaching slots -----------------------------------------------------------------------
# bookings.json (next to this script) lists booked sessions in Berlin time: [["YYYY-MM-DD", "HH:MM", minutes], ...].
# They are written into the booking form on every build, so the nightly sync from the artifact keeps them
# even when the artifact itself does not have them. The form greys out each booking and the hour before it.
import json
_bk_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bookings.json')
_bk = json.load(open(_bk_path)) if os.path.exists(_bk_path) else []
_bk_js = json.dumps(_bk, separators=(', ', ': '))
_av_plain = 'var AV = {tz:"Europe/Berlin", from:11, last:23, step:30, days:14, lead:12};'
if _av_plain in s:
    s = s.replace(_av_plain, 'var AV = {tz:"Europe/Berlin", from:11, last:23, step:30, days:14, lead:12,\n  booked:%s};  // booked sessions in Berlin time: [day, start, minutes]; their slots show greyed out as "booked"' % _bk_js, 1)
else:
    s, _n = re.subn(r'(var AV = \{[^\n]*lead:12,\n  booked:)\[.*?\](\};)', lambda m: m.group(1) + _bk_js + m.group(2), s, count=1)
    assert _n == 1, 'booking config not found'
if 'function isBooked(t)' not in s:
    _k = '  function key(ms){ var d = new Date(ms);'
    assert s.count(_k) == 1, 'booking anchor key() not found'
    s = s.replace(_k, (
        '  function isBooked(t){\n'
        '    return (AV.booked || []).some(function(b){\n'
        '      var d = b[0].split("-"), hm = b[1].split(":"), s = wall(+d[0], +d[1] - 1, +d[2], +hm[0], +hm[1]);\n'
        '      return t >= s - 60 * 60000 && t < s + (b[2] || 60) * 60000;  // also the hour before, so no new session runs into a booked one\n'
        '    });\n'
        '  }\n') + _k, 1)
    _f = '        g.forEach(function(t){ opt(ssel, String(t), timeLbl(t)); });'
    assert s.count(_f) == 1, 'booking anchor fillSlots not found'
    s = s.replace(_f, (
        '        g.forEach(function(t){\n'
        '          if(isBooked(t)){ var o = document.createElement("option"); o.value = ""; o.disabled = true; o.className = "booked"; o.textContent = timeLbl(t) + " \\u00b7 booked"; ssel.appendChild(o); }\n'
        '          else opt(ssel, String(t), timeLbl(t));\n'
        '        });'), 1)

import base64
# --- Support section switched off (18 Nov 2026) ----------------------------------------------------
# The artifact still has <section id="support"> (donation bar with PayPal/Wise). Lucas wants it off the site,
# so it is cut out on every build. Delete these lines to show it again.
s, _n = re.subn(r'\n<section id="support">.*?</section>\n', '\n', s, count=1, flags=re.S)
print('support section removed' if _n else 'support section not found (already gone)')
# the back-to-top section menu (#tnav) lists Support too: hide menu entries whose section is not on the page
s = s.replace('l.a.hidden = !!(te && te.hidden);', 'l.a.hidden = !!l.id && (!te || te.hidden);', 1)

# --- Newest videos -------------------------------------------------------------------------------
# videos.json (next to this script) lists new videos for the YouTube tab, newest first:
# [{"id": "...", "title": "...", "thumb": "thumbs/<id>.webp"}]. A video that the artifact already lists is
# skipped. Each added video goes to the top of the list and the oldest one drops off, so the tab keeps its size.
_vd_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'videos.json')
_vd = json.load(open(_vd_path)) if os.path.exists(_vd_path) else []
for _v in reversed(_vd):
    if ('id:"%s"' % _v['id']) in s:
        # already listed: keep its title in step with YouTube (videos get renamed after upload)
        s = re.sub(r'(\{id:"%s", thumb:"[^"]*", title:)"(?:[^"\\]|\\.)*"' % re.escape(_v['id']),
                   lambda m: m.group(1) + json.dumps(_v['title']), s)
        continue
    _key = 'v' + re.sub(r'[^A-Za-z0-9]', '', _v['id'])
    if _v['thumb'].startswith('http'):
        _src = _v['thumb']   # e.g. YouTube's own thumbnail URL
    else:
        _src = 'data:image/webp;base64,' + base64.b64encode(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), _v['thumb']), 'rb').read()).decode()
    assert s.count('THUMBS = {') == 1, 'THUMBS not found'
    s = s.replace('THUMBS = {', 'THUMBS = {"%s": "%s", ' % (_key, _src), 1)
    _vs = s.index('  videos: [\n') + len('  videos: [\n')
    _ve = s.index('\n  ]', _vs)
    _rows = s[_vs:_ve].split('\n')
    _new = '    {id:"%s", thumb:"%s", title:%s, note:"Watch on YouTube"},' % (_v['id'], _key, json.dumps(_v['title']))
    _rows = [_new] + _rows[:-1]
    _rows[-1] = _rows[-1].rstrip(',')
    s = s[:_vs] + '\n'.join(_rows) + s[_ve:]
os.makedirs(out, exist_ok=True)

# --- Redesign pass (coaching cards, mobile hero, spacing, backdrops, motion) --------------------
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redesign
s = redesign.apply(s)
import uxpass
_prev_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'index.html')
_prev = open(_prev_path, encoding='utf-8').read() if os.path.exists(_prev_path) else None
s = uxpass.apply(s, _prev)

# --- Polish pass (matchup banner, sparklines, spotlight, cards, micro-feedback) -------------------
import polish, subprocess
_repo = os.path.dirname(os.path.abspath(__file__))
_hist_path = os.path.join(_repo, 'data', 'rates_history.json')
try:
    subprocess.run([sys.executable, os.path.join(_repo, 'tools', 'rates_history.py'), _repo, _hist_path], check=True, timeout=300)
except Exception as _e:
    print('rates_history skipped:', _e)
_hist = json.load(open(_hist_path)) if os.path.exists(_hist_path) else None
s = polish.apply(s, _hist)

# --- Black Friday coaching offer (blackfriday.json: enabled, end date, free spots, payment links) ------
# Adds nothing while "enabled" is false. The page switches the offer off by itself at the end date.
import blackfriday
blackfriday.add_translations(_repo)
s = blackfriday.apply(s)
print('black friday:', 'on' if blackfriday.config().get('enabled') else 'off')

# --- Featured "Build of the week" card at the top of the builds section (botw.py: CARD, date window) -----
# Outside its date window the page shows the automatic "Build of the day" again.
import botw
botw.add_translations(_repo)
s = botw.apply(s)

# --- Advent calendar section, December 2026 (advent.py; pictures in advent/<day>.webp) ------------------
# Hides itself outside 1 Dec 2026 - 6 Jan 2027.
import advent
advent.add_translations(_repo)
s = advent.apply(s)

# --- Language switch (EN source + i18n/<code>.json, fetched per language) -----------------------------
import i18n
s = i18n.apply(s, i18n.load(_repo))

# --- Move big inline images (jpeg/webp/png data URIs) into files under a/ -------------------------
# The artifact keeps every image inline (one file). For the real site the big ones become separate,
# cacheable files with content-hash names, so the HTML is much smaller and parses faster.
# Audio (read with atob() by the page) and small icons stay inline.
import hashlib, base64
MIN_CHARS = 4000
adir = os.path.join(out, 'a')
os.makedirs(adir, exist_ok=True)
for old_f in os.listdir(adir):
    os.remove(os.path.join(adir, old_f))
files = {}  # name -> position of first use (so we can tell hero images from the rest)
def _extract(m):
    kind, b64 = m.group(1), m.group(2)
    if len(m.group(0)) < MIN_CHARS:
        return m.group(0)
    raw = base64.b64decode(b64)
    name = hashlib.sha1(raw).hexdigest()[:12] + ('.jpg' if kind == 'jpeg' else '.' + kind)
    path = os.path.join(adir, name)
    if not os.path.exists(path):
        open(path, 'wb').write(raw)
    files.setdefault(name, m.start())
    return 'a/' + name
s = re.sub(r'data:image/(jpeg|webp|png);base64,([A-Za-z0-9+/=]+)', _extract, s)
# Preload the images the first screen needs (hero background in the CSS and images inside <header class="hero">)
hero_end = s.find('</header>')
hero_start = s.find('<header class="hero"')
first = []
for m in re.finditer(r'<style[^>]*>(.*?)</style>', s, re.S):
    # the largest image referenced from CSS is the hero background
    refs = re.findall(r'url\((?:&quot;|["\']?)(a/[0-9a-f]{12}\.[a-z]+)', m.group(1))
    sizes = [(os.path.getsize(os.path.join(adir, r[2:])), r) for r in refs]
    if sizes:
        first.append(max(sizes)[1]); break
if hero_start >= 0 and hero_end > hero_start:
    for r in re.findall(r'src="(a/[0-9a-f]{12}\.[a-z]+)"', s[hero_start:hero_end]):
        if r not in first: first.append(r)
pre = ''.join('<link rel="preload" as="image" href="%s"%s>\n' % (r, ' fetchpriority="high"' if i == 0 else '') for i, r in enumerate(first[:4]))
s = s.replace('</head>', pre + '</head>', 1)
# After the page has loaded and the browser is idle, fetch the remaining images quietly so reels and panels never wait for them
rest = [('a/' + n) for n in files if ('a/' + n) not in first]
loader = ('<script>(function(){var u=%s;function go(){var i=0;(function n(){if(i>=u.length)return;var im=new Image();im.decoding="async";im.onload=im.onerror=function(){setTimeout(n,60)};im.src=u[i++]})()}'
          'function idle(){(window.requestIdleCallback||function(f){setTimeout(f,400)})(go,{timeout:4000})}'
          'if(document.readyState==="complete")setTimeout(idle,1200);else addEventListener("load",function(){setTimeout(idle,1200)})})();</script>\n') % __import__('json').dumps(rest)
i = s.rfind('</body>')
s = s[:i] + loader + s[i:] if i >= 0 else s + loader
print('images moved to a/:', len(files), 'preloaded:', first[:4])

open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(s)
print('index.html', len(s))
