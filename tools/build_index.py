"""Build an Urdu back-of-book index from per-page transcripts.

Input: directory of *.txt files with blocks
    === <pdf_page> | <printed_page>
    ...text...
    ## terms
    <Type>: <Head> > <Sub> [| heading|main|mention]
Output: index.json (structured) and index.html (printable, RTL).
"""
import sys, os, re, json, html
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from khutbat_data import (TYPE_MAP, SECTIONS, MERGE, PEOPLE_MERGE, FOLD, STRIP, URDU_DIG, ASCII_DIG, ud,
                          read_pages, parse_terms, canonical_head)

SRC, OUT = sys.argv[1], sys.argv[2]
TOC = sys.argv[3] if len(sys.argv) > 3 else None

HONORIFIC_EXEMPT = {'شاہ ایران', 'شاہ جہان', 'حکیم سنائیؒ'}
_HON = re.compile(r'^((حضرت|حضرات|مولانا|مولوی|شیخ|امام|حاجی|شاہ|حافظ|خواجہ|قاضی|علامہ|سید|نواب|حکیم|راجہ)\s+)+')
class _H:
    def sub(self, r, h): return h if h in HONORIFIC_EXEMPT else _HON.sub(r, h)
HONORIFIC = _H()

URDU_ORDER = 'ا آ ب پ ت ٹ ث ج چ ح خ د ڈ ذ ر ڑ ز ژ س ش ص ض ط ظ ع غ ف ق ک گ ل م ن ں و ہ ھ ء ی ے'.split()
RANK = {c: i for i, c in enumerate(URDU_ORDER)}

def sort_key(s):
    s = STRIP.sub('', s.translate(FOLD))
    s = re.sub(r'^(ال|حضرت |مولانا |شیخ |امام |حاجی |شاہ |حافظ |خواجہ |قاضی |علامہ |سید )', '', s) if False else s
    return [RANK.get(c, 200 + ord(c) % 1000) if c != ' ' else -1 for c in s]


def ranges(pages):
    ps = sorted(set(pages)); out = []; i = 0
    while i < len(ps):
        j = i
        while j + 1 < len(ps) and ps[j + 1] == ps[j] + 1: j += 1
        out.append(ud(ps[i]) if i == j else f'{ud(ps[i])}–{ud(ps[j])}')
        i = j + 1
    return '، '.join(out)

SURAHS = ('الفاتحة البقرة آل_عمران النساء المائدة الانعام الاعراف الانفال التوبة یونس ہود یوسف الرعد ابراہیم الحجر '
          'النحل بنی_اسرائیل الکہف مریم طہ الانبیاء الحج المؤمنون النور الفرقان الشعراء النمل القصص العنکبوت الروم '
          'لقمان السجدة الاحزاب سبا فاطر یٰس الصافات ص الزمر غافر حم_السجدة الشوریٰ الزخرف الدخان الجاثیة الاحقاف '
          'محمد الفتح الحجرات ق الذاریات الطور النجم القمر الرحمٰن الواقعة الحدید المجادلة الحشر الممتحنة الصف '
          'الجمعة المنافقون التغابن الطلاق التحریم الملک القلم الحاقة المعارج نوح الجن المزمل المدثر القیامة الدہر '
          'المرسلات النبا النازعات عبس التکویر الانفطار المطففین الانشقاق البروج الطارق الاعلیٰ '
          'الغاشیة الفجر البلد الشمس اللیل الضحیٰ الانشراح التین العلق القدر البینة الزلزال العادیات القارعة '
          'التکاثر العصر الہمزة الفیل قریش الماعون الکوثر الکافرون النصر اللہب الاخلاص الفلق الناس').split()
def surah_key(name):
    # fold letter forms, drop harakat/superscript alif/maddah, _ = space
    return re.sub(r'[\u064B-\u065F\u0670\u06D6-\u06ED]', '', name.replace('_', ' ').translate(FOLD))
SURAH_NO = {surah_key(s): i + 1 for i, s in enumerate(SURAHS)}
SURAH_NO.update({surah_key(k): v for k, v in {'فصلت': 41, 'یس': 36, 'یٰسین': 36, 'الشوری': 42, 'الاعلی': 87,
                 'الاسراء': 17, 'المؤمن': 40, 'المومن': 40, 'الشرح': 94, 'لہب': 111, 'حم السجدة': 41}.items()})

def parse_ayah(head):
    m = re.match(r'(.+?)\s+([۰-۹0-9][۰-۹0-9–\-،, ]*)', head)
    name = (m.group(1) if m else head).split('/')[0].strip()
    nums = m.group(2).strip() if m else ''
    first = re.findall(r'\d+', nums.translate(ASCII_DIG))
    no = SURAH_NO.get(surah_key(name), 999)
    return name, nums, no, int(first[0]) if first else 0

import difflib
from arabic import norm as ar_norm

from mark_arabic import urdu_word

def arabic_part(head):
    """Longest run of Arabic words in an index head (heads may add an Urdu description)."""
    best, run = [], []
    for w in re.sub(r'\(.*?\)', ' ', head).replace(':', ' ').split():
        if urdu_word(w) or w in ('حضور', 'ﷺ', 'حدیث', 'قدسی'): run = []
        else:
            run.append(w)
            if len(run) > len(best): best = list(run)
    return ' '.join(best) if len(best) >= 3 else ''

def quoted_on(head, text):
    """False only when the head carries an Arabic text that is not quoted in the page text."""
    h, t = ar_norm(arabic_part(head)).replace(' ', ''), ar_norm(text).replace(' ', '')
    if not h: return True
    if h in t: return True
    n = len(h)
    return any(difflib.SequenceMatcher(None, h, t[i:i + n], autojunk=False).ratio() >= 0.8
               for i in range(0, max(1, len(t) - n + 1)))

MEANING = 'ترجمہ یا مفہوم (عربی متن اس صفحے پر نہیں)'
page_text = defaultdict(str)
entries = defaultdict(lambda: defaultdict(lambda: defaultdict(set)))  # sec -> head -> sub -> pages
summaries = {}
strong = defaultdict(lambda: defaultdict(lambda: defaultdict(set)))  # heading/main references
pages = read_pages(SRC)
for pg in pages:
    for line in pg.lines:
        if line.startswith('خلاصہ:') and pg.printed: summaries[pg.printed] = line[6:].strip()
        if not line.startswith('#'): page_text[pg.printed] += ' ' + line
for pg in pages:
    for t in parse_terms(pg.terms):
        head, sub = canonical_head(t.section, t.head), t.sub
        if t.type in ('حدیث', 'دعا') and not sub and not quoted_on(head, page_text[pg.printed]):
            sub = MEANING
        entries[t.section][head][sub].add(pg.printed)
        if t.strong: strong[t.section][head][sub].add(pg.printed)

def esc(s): return html.escape(s)

out_json = {}
body = []
counts = {}
for sec, title in SECTIONS:
    heads = entries.get(sec, {})
    if not heads: continue
    if sec == 'ayat':
        order = sorted(heads, key=lambda h: (parse_ayah(h)[2], parse_ayah(h)[3], h))
    else:
        order = sorted(heads, key=(lambda h: sort_key(HONORIFIC.sub('', h))) if sec == 'people' else sort_key)
    counts[sec] = len(order)
    out_json[sec] = []
    body.append(f'<section id="{sec}"><h2>{title} <span class="n">({ud(len(order))})</span></h2>')
    letter = None
    body.append('<div class="cols">')
    for h in order:
        subs = heads[h]
        allp = set().union(*subs.values())
        if sec == 'ayat':
            name, nums, no, _ = parse_ayah(h)
            grp = f'سورۃ {name}' if no != 999 else name
        else:
            k = STRIP.sub('', (HONORIFIC.sub('', h) if sec == 'people' else h).translate(FOLD))
            grp = k[:1] if k else ''
            if grp == 'آ': grp = 'ا'
        if grp != letter:
            letter = grp
            body.append(f'<h3 class="letter">{esc(grp)}</h3>')
        named = {s: p for s, p in subs.items() if s}
        st = strong[sec][h]
        out_json[sec].append({'head': h, 'pages': sorted(allp), 'strong': sorted(set().union(set(), *st.values())),
                              'subs': [{'sub': s, 'pages': sorted(p), 'strong': sorted(st.get(s, ()))}
                                       for s, p in named.items()]})
        if sec == 'ayat':
            label = f'{esc(name)} {esc(nums)}' if nums else esc(name)
            texts = sorted(named, key=lambda s: min(named[s]))
            body.append(f'<div class="e"><span class="h">{label}</span> <span class="p">{ranges(allp)}</span>')
            for s in texts:
                body.append(f'<div class="s ar">{esc(s)} <span class="p">{ranges(named[s])}</span></div>')
            body.append('</div>')
            continue
        if len(named) <= 1 and len(allp) <= 3 and sec != 'topics':
            extra = f' — {esc(next(iter(named)))}' if named else ''
            body.append(f'<div class="e"><span class="h">{esc(h)}</span>{extra} <span class="p">{ranges(allp)}</span></div>')
            continue
        body.append(f'<div class="e"><span class="h">{esc(h)}</span> <span class="p">{ranges(allp)}</span>')
        for s in sorted(named, key=sort_key):
            body.append(f'<div class="s">{esc(s)} <span class="p">{ranges(named[s])}</span></div>')
        body.append('</div>')
    body.append('</div></section>')

toc_rows = []
if TOC:
    rows = [l.rstrip('\n').split('\t') for l in open(TOC, encoding='utf-8')][1:]
    seen = []
    for k, t, p in rows:
        if k not in [x[0] for x in seen]: seen.append((k, int(p)))
    for k, p in seen:
        toc_rows.append(f'<li><span>{esc(k)}</span><span class="p">{ud(p)}</span></li>')

total_loc = sum(len(p) for sec in entries.values() for h in sec.values() for p in h.values())
n_pages = len(summaries)
json.dump(out_json, open(os.path.join(OUT, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print({k: v for k, v in counts.items()}, 'entries total', sum(counts.values()),
      'locators', sum(len(p) for sec in entries.values() for h in sec.values() for p in h.values()))

nav = ''.join(f'<a href="#{s}">{t.replace("اشاریۂ ", "")}</a>' for s, t in SECTIONS if s in counts)
page = f'''<title>Thanvi Dunya o Akhirat Index</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu:wght@400;600&family=Amiri:wght@400;700&display=swap" rel="stylesheet">
<style>
/* Layout: a printed-book index — RTL, multi-column entries under alphabet letters, sticky section bar with search. */
:root{{--bg:#f6f8f5;--fg:#1a2420;--muted:#5d6b66;--rule:#d3dcd7;--accent:#1d5a52;--chip:#e6ede9;
--f-urdu:'Noto Nastaliq Urdu','Jameel Noori Nastaleeq','Urdu Typesetting',serif;--f-arabic:'Amiri','Traditional Arabic',serif}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#111715;--fg:#e2eae6;--muted:#97a6a0;--rule:#2c3733;--accent:#7cc3b6;--chip:#1c2522;color-scheme:dark}}}}
:root[data-theme="dark"]{{--bg:#111715;--fg:#e2eae6;--muted:#97a6a0;--rule:#2c3733;--accent:#7cc3b6;--chip:#1c2522;color-scheme:dark}}
*{{box-sizing:border-box}}
body{{background:var(--bg);color:var(--fg);font-family:var(--f-urdu);font-size:15px;line-height:2.3;
padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
body::before{{content:"";position:fixed;inset:0 0 auto;height:env(safe-area-inset-top,0px);z-index:10;background:var(--bg)}}
.wrap{{max-width:1180px;margin:0 auto;padding-block:24px 80px}}
header h1{{font-size:clamp(22px,4vw,30px);margin:0;color:var(--accent);font-weight:600;text-wrap:balance;line-height:2}}
header p{{color:var(--muted);margin:4px 0 0;font-size:14px}}
.stats{{display:flex;flex-wrap:wrap;gap:8px 18px;margin-top:10px;font-size:13px;color:var(--muted)}}
.stats b{{color:var(--fg);font-weight:600}}
nav{{position:sticky;top:env(safe-area-inset-top,0px);background:var(--bg);border-bottom:1px solid var(--rule);padding:8px 0;display:flex;flex-wrap:wrap;gap:6px;z-index:2;align-items:center}}
nav a{{text-decoration:none;color:var(--fg);background:var(--chip);border-radius:6px;padding:0 10px;font-size:13px}}
nav a:focus-visible,nav input:focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}
nav input{{margin-inline-start:auto;font:inherit;font-size:13px;padding:0 10px;border:1px solid var(--rule);border-radius:6px;background:var(--bg);color:var(--fg);min-width:0;width:200px;max-width:100%}}
h2{{font-size:22px;color:var(--accent);border-bottom:2px solid var(--accent);padding-bottom:4px;margin:40px 0 8px;font-weight:600}}
h2 .n{{font-size:14px;color:var(--muted)}}
.cols{{column-width:330px;column-gap:36px;column-rule:1px solid var(--rule)}}
h3.letter{{font-size:19px;margin:14px 0 2px;color:var(--accent);break-after:avoid}}
.e{{break-inside:avoid;margin:0 0 4px}}
.e .h{{font-weight:600}}
.s{{padding-inline-start:18px;font-size:14px;line-height:2.1}}
.s::before{{content:'— ';color:var(--muted)}}
.ar{{font-family:var(--f-arabic);font-size:16px;line-height:1.9}}
.p{{color:var(--muted);font-size:13px;font-variant-numeric:tabular-nums}}
.toc{{columns:2 260px;list-style:none;padding:0;margin:8px 0 0}}
.toc li{{display:flex;justify-content:space-between;gap:12px;border-bottom:1px dotted var(--rule);break-inside:avoid}}
.note{{background:var(--chip);border-radius:8px;padding:10px 14px;font-size:13px;color:var(--muted);margin-top:14px;line-height:2.2}}
</style>
<div class="wrap" dir="rtl" lang="ur">
<header><h1>اشاریہ — خطبات حکیم الامت، جلد اول: دنیا و آخرت</h1>
<p>تمام حوالے کتاب کے مطبوعہ صفحات کے ہیں (پی ڈی ایف صفحہ = مطبوعہ صفحہ + ۱)۔ تجرباتی نسخہ برائے جائزہ۔</p>
<div class="stats"><span><b>{ud(sum(counts.values()))}</b> اندراجات</span><span><b>{ud(total_loc)}</b> صفحاتی حوالے</span><span><b>{ud(len(toc_rows))}</b> مواعظ</span><span><b>{ud(n_pages)}</b> صفحات</span></div></header>
<nav aria-label="اقسام اشاریہ">{nav}<input id="q" type="search" placeholder="تلاش کریں…" aria-label="اشاریہ میں تلاش"></nav>
<section><h2>فہرست مواعظ</h2><ul class="toc">{''.join(toc_rows)}</ul>
<div class="note">طریق کار: ہر صفحہ کو پڑھ کر اس کے موضوعات، آیات، احادیث، شخصیات، حکایات، تمثیلات، مقامات، کتب اور اشعار الگ الگ درج کیے گئے، پھر ہم معنی عنوانات کو یکجا کر کے اردو حروف تہجی کی ترتیب سے مرتب کیا گیا۔ آیات سورتوں کی ترتیب سے ہیں۔ صفحات کا تسلسل ہو تو «۲۵–۲۸» کی صورت میں لکھا گیا ہے۔</div></section>
{''.join(body)}
</div>
<script>
const q=document.getElementById('q');
q.addEventListener('input',()=>{{const v=q.value.trim();
document.querySelectorAll('.e').forEach(e=>{{e.hidden=!!v&&!e.textContent.includes(v)}});
document.querySelectorAll('h3.letter').forEach(h=>{{h.hidden=!!v}});}});
</script>'''
open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(page)
