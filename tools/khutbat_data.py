"""Shared reader for the transcribed volumes: page-notes, index terms, toc.tsv and text normalisation.

One parser for every consumer (RAG_PLAN.md §2.4, Phase 0): `build_index.py`, `build_site.py` and the RAG build
read page-notes only through this module, so they never disagree about what a page contains.

Page-note format (HANDOFF.md §3, PLAN.md rule 6):

    === <pdf page> | <printed page>
    # sermon title
    ## sub-heading
    text lines …
    [حاشیہ: footnote]
    ## terms
    <type>: <head> > <sub> | heading|main          (no label = mention)
    <type>: <head> > <sub> | <sub-heading>         (Vol 17 on: the sub-heading the term belongs to)

Rules of the reader:
- Lines before the first `===` line of a file are ignored.
- `## terms` starts the terms of the page. Any other line starting with `#` ends them: it is a heading of the
  page, and the lines after it are page text again (one page, Vol 29 p. 31, has text after its terms).
- Every other line of the block is a page line, kept as written (without the newline), blank lines included.

Usage as a library:

    from khutbat_data import VOLUMES, vol_dir, read_pages, parse_terms, read_toc, normalise
    for pg in read_pages(vol_dir(VOLUMES[1])):
        for t in parse_terms(pg.terms): ...

Usage as a script (a quick check of what the reader sees):

    python3 -I tools/khutbat_data.py [--vol N] [--json]
"""
import os, re, sys, json
from dataclasses import dataclass, field, asdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Finished volumes, in order. Add a volume here when it is done (PLAN.md §3 step 7).
VOLUMES = [
    {'no': 1, 'title': 'دنیا و آخرت', 'dir': 'Index pilot - 01 dunya o akhiret'},
    {'no': 2, 'title': 'علم و عمل', 'dir': 'Vol 02 ilm o amal'},
    {'no': 3, 'title': 'دین و دنیا', 'dir': 'Vol 03 deen o dunya'},
    {'no': 4, 'title': 'حقوق و فرائض', 'dir': 'Vol 04 huqooq o faraiz'},
    {'no': 5, 'title': 'میلاد النبی', 'dir': 'Vol 05 milad un nabi'},
    {'no': 6, 'title': 'نظام شریعت', 'dir': 'Vol 06 nizam e shariat'},
    {'no': 7, 'title': 'حقیقت عبادت', 'dir': 'Vol 07 haqiqat e ibadat'},
    {'no': 8, 'title': 'حقیقت مال و جاہ', 'dir': 'Vol 08 haqiqat e mal o jah'},
    {'no': 9, 'title': 'فضائل صبر و شکر', 'dir': 'Vol 09 fazail e sabr o shukr'},
    {'no': 10, 'title': 'فضائل صوم و صلوٰۃ', 'dir': 'Vol 10 fazail e saum o salat'},
    {'no': 11, 'title': 'حقیقت تصوف و تقویٰ', 'dir': 'Vol 11 haqiqat e tasawwuf o taqwa'},
    {'no': 12, 'title': 'محاسن اسلام', 'dir': 'Vol 12 mahasin e islam'},
    {'no': 13, 'title': 'دعوت و تبلیغ', 'dir': 'Vol 13 dawat o tabligh'},
    {'no': 14, 'title': 'جزا و سزا', 'dir': 'Vol 14 jaza o saza'},
    {'no': 15, 'title': 'تسلیم و رضا', 'dir': 'Vol 15 tasleem o raza'},
    {'no': 16, 'title': 'برکات رمضان', 'dir': 'Vol 16 barakat e ramazan'},
    {'no': 17, 'title': 'سنت ابراہیم', 'dir': 'Vol 17 sunnat e ibrahim'},
    {'no': 18, 'title': 'مفاسد گناہ', 'dir': 'Vol 18 mafasid e gunah'},
    {'no': 19, 'title': 'آداب انسانیت', 'dir': 'Vol 19 adab e insaniyat'},
    {'no': 20, 'title': 'حقوق الزوجین', 'dir': 'Vol 20 huqooq uz zaujain'},
    {'no': 21, 'title': 'تدبیر و توکل', 'dir': 'Vol 21 tadbeer o tawakkul'},
    {'no': 22, 'title': 'ذکر و فکر', 'dir': 'Vol 22 zikr o fikr'},
    {'no': 23, 'title': 'راہ نجات', 'dir': 'Vol 23 rah e najat'},
    {'no': 24, 'title': 'موت و حیات', 'dir': 'Vol 24 maut o hayat'},
    {'no': 25, 'title': 'حدود و قیود', 'dir': 'Vol 25 hudood o quyood'},
    {'no': 26, 'title': 'اصلاح اعمال', 'dir': 'Vol 26 islah e aamal'},
    {'no': 27, 'title': 'فضائل علم', 'dir': 'Vol 27 fazail e ilm'},
    {'no': 28, 'title': 'اصلاح ظاہر', 'dir': 'Vol 28 islah e zahir'},
    {'no': 29, 'title': 'تصوف', 'dir': 'Vol 29 tasawwuf'},
    {'no': 30, 'title': 'خیر الاعمال', 'dir': 'Vol 30 khair ul aamal'},
    {'no': 31, 'title': 'رحمت دو عالم', 'dir': 'Vol 31 rahmat e do alam'},
]


def vol_dir(v):
    """Absolute folder of a volume (an entry of VOLUMES, or its number)."""
    if isinstance(v, int): v = next(x for x in VOLUMES if x['no'] == v)
    return os.path.join(ROOT, v['dir'])


# ---- Page-notes --------------------------------------------------------------------------------------------

HEADER = re.compile(r'^=== (\d+) \| (\d+)')


@dataclass
class Page:
    file: str            # page-notes file name, e.g. '0018.txt'
    pdf: int             # PDF page number
    printed: int         # printed page number (the number every reference uses)
    lines: list = field(default_factory=list)   # page lines in order: headings, text, footnotes, خلاصہ:, blanks
    terms: list = field(default_factory=list)   # raw lines of the page's `## terms` section(s)

    @property
    def text_lines(self):
        """Non-blank lines that are not headings."""
        return [l for l in self.lines if l.strip() and not l.startswith('#')]

    @property
    def headings(self):
        """[(level, title)] in order; `#` is level 1, `##` and deeper level 2; ' / ' separates two headings."""
        out = []
        for l in self.lines:
            if l.startswith('#'):
                level = 1 if l.startswith('# ') else 2
                out += [(level, h.strip()) for h in l.lstrip('#').split(' / ')]
        return out


def notes_dir(path):
    """The page-notes folder of a volume folder, or the path itself if it is already one."""
    sub = os.path.join(path, 'page-notes')
    return sub if os.path.isdir(sub) else path


def read_pages(path):
    """Pages of a volume, in file order then block order. path: the volume folder or its page-notes folder."""
    ndir = notes_dir(path)
    pages = []
    for fn in sorted(os.listdir(ndir)):
        if not fn.endswith('.txt'): continue
        cur, in_terms = None, False
        for line in open(os.path.join(ndir, fn), encoding='utf-8'):
            line = line.rstrip('\n')
            m = HEADER.match(line)
            if m:
                cur = Page(fn, int(m.group(1)), int(m.group(2)))
                pages.append(cur); in_terms = False
                continue
            if cur is None: continue
            if line.startswith('## terms'): in_terms = True; continue
            if line.startswith('#'): in_terms = False
            (cur.terms if in_terms else cur.lines).append(line)
    return pages


# ---- Index terms ------------------------------------------------------------------------------------------

TYPE_MAP = {
    'موضوع': 'topics', 'قاعدہ': 'sayings', 'قاعدہ فقہیہ': 'sayings', 'قول': 'sayings',
    'آیت': 'ayat', 'حدیث': 'hadith', 'شخصیت': 'people', 'حکایت': 'stories',
    'مثال': 'parables', 'مقام': 'places', 'کتاب': 'books', 'شعر': 'poetry', 'دعا': 'hadith',
}
SECTIONS = [
    ('topics', 'اشاریۂ موضوعات'), ('ayat', 'اشاریۂ آیات قرآنی'), ('hadith', 'اشاریۂ احادیث و ادعیہ'),
    ('people', 'اشاریۂ شخصیات'), ('stories', 'اشاریۂ حکایات و واقعات'), ('parables', 'اشاریۂ تمثیلات'),
    ('places', 'اشاریۂ مقامات'), ('books', 'اشاریۂ کتب'), ('poetry', 'اشاریۂ اشعار'),
    ('sayings', 'اشاریۂ اقوال و قواعد'),
]

# Heads that are spelling/wording variants of one heading.
MERGE = {
    'ارادۂ آخرت': 'ارادہ', 'ارادۂ دنیا': 'ارادہ', 'قصد و ارادہ': 'ارادہ',
    'شیخ کامل': 'شیخ کامل', 'شیوخ کاملین': 'شیوخ', 'شیخ محقق': 'شیوخ', 'مشائخ': 'شیوخ',
    'پیران باطل': 'شیوخ', 'پیران دنیا دار': 'شیوخ',
    'صحبت اہل اللہ': 'صحبت', 'صحبت علماء': 'صحبت', 'صحبت بد': 'صحبت', 'صحبت صادقین': 'صحبت',
    'صحبت عشاق': 'صحبت',
    'مراقبۂ موت': 'مراقبہ', 'مراقبۂ آخرت': 'مراقبہ',
    'موت کی یاد': 'موت', 'موت کی تمنا': 'موت', 'موت کا اشتیاق': 'موت',
    'طالب آخرت': 'طلب آخرت', 'طالب دنیا': 'طلب دنیا',
    'ترجیح دنیا': 'ترجیح دنیا علی الآخرۃ',
    'ریاء و عجب': 'ریاء', 'عجب': 'عجب',
    'نعمائے جنت': 'جنت', 'نعمائے آخرت': 'آخرت',
    'رضا بالقضاء': 'رضا', 'رضائے الٰہی': 'رضا',
    'محبت الٰہی': 'محبت الٰہی', 'حب اللہ': 'محبت الٰہی', 'عشق الٰہی': 'محبت الٰہی',
    'محبت طبعیہ و عقلیہ': 'محبت',
    'علماء و طلبہ': 'علماء', 'علماء و دراویش': 'علماء', 'علماء پر اعتراض': 'علماء',
    'علماء سے سوال': 'علماء', 'علماء کی عزت': 'علماء', 'علماء کی خدمت': 'علماء',
    'قساوت قلب': 'قساوت قلب', 'منکر تقدیر': 'تقدیر',
    'کسب دنیا و حب دنیا': 'کسب دنیا', 'تعلق مع اللہ': 'نسبت مع اللہ',
    'طریق وصول الی اللہ': 'وصول الی اللہ', 'خدا تک پہنچنے کا راستہ': 'وصول الی اللہ',
    'زاہد خشک': 'زہد', 'قیامت': 'قیامت', 'حشر': 'قیامت',
    'اولاد کی موت': 'اولاد', 'تعلیم اولاد': 'اولاد', 'تعلیم اطفال': 'اولاد',
    'اطمینان بالدنیا': 'اطمینان بالدنیا', 'رضا بالدنیا': 'رضا بالدنیا',
    'عورتیں': 'عورتیں', 'مستورات': 'عورتیں',
    'حکیم الامتؒ کے احوال': 'حکیم الامتؒ (ذاتی احوال)',
    'وعظ کی تاریخ': 'مواعظ (تاریخ و مقام)',
    'اہل سنت': 'اہل سنت والجماعت', 'امر بالمعروف': 'امر بالمعروف و نہی عن المنکر',
    'انفاق': 'انفاق فی سبیل اللہ', 'بدعات': 'بدعت', 'بدعت و جہالت': 'بدعت',
    'تجدید ایمان': 'تجدید ایمان و نکاح', 'تکلفات': 'تکلف', 'جزا': 'جزا و سزا',
    'دین دار': 'دیندار', 'دین داری': 'دیندار', 'رجا': 'رجاء', 'ذکر و شغل': 'ذکر',
    'سوال کرنا': 'سوال', 'حال و مقام': 'حال', 'حال و اعمال': 'حال', 'حال کے حصول کا طریقہ': 'حال',
    'جہنم': 'دوزخ', 'دوزخ میں تعذیب و تہذیب': 'دوزخ', 'دنیا کو آخرت پر ترجیح': 'ترجیح دنیا علی الآخرۃ',
    'مردے': 'مردہ', 'معجزہ': 'معجزات', 'ملازمت، زمینداری، تجارت': 'ملازمت', 'ملازمت و زراعت': 'ملازمت',
    'کبر': 'تکبر', 'رخصت': 'عزیمت و رخصت', 'عزیمت': 'عزیمت و رخصت', 'ہدایا': 'ہدیہ',
    'وظائف و نوافل': 'وظائف', 'معرفت الٰہی': 'معرفت', 'کشف و خواب': 'کشف', 'کشف و کرامات': 'کشف',
    'حزن': 'غم', 'فقر و فاقہ': 'فاقہ', 'عذاب قبر و دوزخ': 'عذاب قبر',
    'صغائر': 'گناہ صغیرہ و کبیرہ', 'صغیرہ گناہ': 'گناہ صغیرہ و کبیرہ', 'کبیرہ و صغیرہ': 'گناہ صغیرہ و کبیرہ',
    'شکوہ الٰہی': 'شکایت الٰہی', 'متکلمین و حکماء': 'متکلمین', 'نیکیاں': 'نیکی', 'نیک عمل': 'نیکی',
    'اعمال صالحہ': 'عمل صالح', 'لذات دنیوی': 'لذات دنیا', 'توجہ': 'توجہ شیخ', 'توجہ متعارف': 'توجہ شیخ',
    'سالکین کا دھوکہ': 'سالکین', 'زمیندار': 'زمینداری', 'اتباع': 'اتباع سنت', 'سنت': 'اتباع سنت',
    'رجاء': 'خوف و رجاء', 'خوف و خشیت': 'خوف',
}
PEOPLE_MERGE = {
    'حافظ ضامن شہیدؒ': 'حافظ محمد ضامن شہیدؒ', 'حضرت عباسؓ': 'حضرت عباس بن عبدالمطلبؓ',
    'مولانا فضل الرحمٰن گنج مرادآبادیؒ': 'مولانا شاہ فضل الرحمٰن گنج مرادآبادیؒ',
    'مولوی سعید احمد': 'مولوی سعید احمد تھانوی', 'سعید احمد تھانوی': 'مولوی سعید احمد تھانوی',
    'شیخ فرید الدین (گنج شکر یا عطار)ؒ': 'شیخ فریدؒ', 'ظفر احمد عثمانیؒ': 'مولانا ظفر احمد عثمانیؒ',
}


@dataclass
class Term:
    type: str            # the Urdu type as written: موضوع، آیت، حدیث، دعا …
    section: str         # index section: topics, ayat, hadith, people, …
    head: str            # head as written (see canonical_head for the merged form)
    sub: str             # sub-entry, '' if none
    depth: str           # 'heading', 'main' or 'mention'
    subheading: str      # from Vol 17 on: the page sub-heading the term belongs to ('' if none)

    @property
    def strong(self):
        return self.depth in ('heading', 'main')


_LABEL = re.compile(r'\s*\|\s*(heading|main|mention)\s*$')
_TAG = re.compile(r'\s*\|([^|>]*)$')


def parse_term(line):
    """A Term from one `## terms` line, or None if it is not a term of a known type."""
    if ':' not in line: return None
    typ, rest = line.split(':', 1)
    typ = typ.strip()
    sec = TYPE_MAP.get(typ)
    if not sec: return None
    lab = _LABEL.search(rest)
    if lab: rest = rest[:lab.start()]
    tag = ''
    # From Vol 17 on, terms carry the sub-heading they belong to (`| تمہید`) instead of a label;
    # it is not part of the head (the term counts as a mention).
    if '|' in rest:
        m = _TAG.search(rest)
        if m: tag, rest = m.group(1).strip(), rest[:m.start()]
    head, _, sub = rest.partition('>')
    return Term(typ, sec, head.strip(), sub.strip(), lab.group(1) if lab else 'mention', tag)


def parse_terms(lines):
    """Terms of a page's `## terms` lines (lines that are not terms are skipped)."""
    return [t for t in (parse_term(l) for l in lines) if t]


def canonical_head(section, head):
    """The head as the index lists it: wording variants merged (topics, people)."""
    if section == 'topics': return MERGE.get(head, head)
    if section == 'people': return PEOPLE_MERGE.get(head, re.sub(r'\s*\(.*?\)\s*$', '', head))
    return head


# ---- Contents (toc.tsv) -----------------------------------------------------------------------------------

def read_toc(path):
    """Rows of `<vol dir>/toc.tsv` (خطبہ / عنوان / صفحہ) with a page: [{'n', 'khutba', 'title', 'page'}].
    n is the row number counted over all rows (the site's #h<n> anchors)."""
    rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(path, 'toc.tsv'), encoding='utf-8')][1:]
    return [{'n': i + 1, 'khutba': k, 'title': t, 'page': int(p)} for i, (k, t, p) in enumerate(rows) if p]


# ---- Normalisation ----------------------------------------------------------------------------------------
# Two historical variants are kept exactly as the builders used them, so their output does not change:
#   FOLD / STRIP            index sorting and letter groups (آ stays آ, so it sorts on its own)
#   FOLD_SITE / STRIP_SITE  site text matching (آ → ا; no ﷺ in STRIP_SITE)
# normalise() is the form for search (RAG): site folding, plus the extras of RAG_PLAN.md §6.1.

FOLD = str.maketrans({'ك': 'ک', 'ي': 'ی', 'ى': 'ی', 'ه': 'ہ', 'ة': 'ہ', 'ۃ': 'ہ', 'ۂ': 'ہ', 'أ': 'ا',
                      'إ': 'ا', 'ٱ': 'ا', 'ؤ': 'و', 'ئ': 'ی', 'ۓ': 'ے', 'ھ': 'ھ'})
STRIP = re.compile(r'''[\u064B-\u065F\u0670\u06D6-\u06ED\u0610-\u061A\uFDFA«»"'()\[\]،,.:؛!؟?\-]''')

FOLD_SITE = str.maketrans({'ك': 'ک', 'ي': 'ی', 'ى': 'ی', 'ه': 'ہ', 'ة': 'ہ', 'ۃ': 'ہ', 'ۂ': 'ہ', 'أ': 'ا',
                           'إ': 'ا', 'ٱ': 'ا', 'ؤ': 'و', 'ئ': 'ی', 'ۓ': 'ے', 'آ': 'ا'})
STRIP_SITE = re.compile(r'''[\u064B-\u065F\u0670\u06D6-\u06ED\u0610-\u061A«»"'()\[\]،,.:؛!؟?\-]''')


def norm(s):
    """Site matching form (headings against toc, index terms against page words)."""
    return re.sub(r'\s+', ' ', STRIP_SITE.sub('', s.translate(FOLD_SITE))).strip()


URDU_DIG = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')
ASCII_DIG = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
def ud(n): return str(n).translate(URDU_DIG)

# Joined or variant spellings written apart in the standard form (RAG_PLAN.md §6.1). Applied to whole words.
SPELLING = {'کیلئے': 'کے لیے', 'کیلیے': 'کے لیے', 'کے لئے': 'کے لیے', 'اسلئے': 'اس لیے', 'اس لئے': 'اس لیے',
            'لئے': 'لیے', 'چاہئے': 'چاہیے', 'چاہئیں': 'چاہییں', 'دیجئے': 'دیجیے', 'کیجئے': 'کیجیے'}
_SPELLING = re.compile(r'(?<!\S)(' + '|'.join(sorted(map(re.escape, SPELLING), key=len, reverse=True)) + r')(?!\S)')
_INVISIBLE = re.compile('[\u200B-\u200F\u202A-\u202E\u2066-\u2069\uFEFF\u0640]')   # ZW chars, bidi marks, tatweel
_MARKS = re.compile('[\u064B-\u065F\u0670\u06D6-\u06ED\u0610-\u061A]')     # harakat, Qur'anic signs: dropped
_PUNCT = re.compile(r'''[\uFDFA«»"'“”‘’()\[\]{}﴿﴾،,.:;؛!؟?۔\-–—/|☆*]''')          # punctuation: a word break
_SEARCH_FOLD = str.maketrans({'ك': 'ک', 'ڪ': 'ک', 'ي': 'ی', 'ى': 'ی', 'ئ': 'ی', 'ه': 'ہ', 'ة': 'ہ', 'ۃ': 'ہ',
                              'ۂ': 'ہ', 'أ': 'ا', 'إ': 'ا', 'ٱ': 'ا', 'آ': 'ا', 'ؤ': 'و', 'ۓ': 'ے'})


def normalise(s):
    """Search form of a text or query: letter forms folded, harakat and punctuation dropped, digits in ASCII,
    zero-width characters and tatweel removed, common spelling variants unified, spaces collapsed.
    Words stay apart, so the result can be split on spaces for a lexical index."""
    s = _MARKS.sub('', _INVISIBLE.sub('', s)).translate(ASCII_DIG).translate(_SEARCH_FOLD)
    s = _PUNCT.sub(' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return _SPELLING.sub(lambda m: SPELLING[m.group(1)], s)


# ---- Command line -----------------------------------------------------------------------------------------

def main(argv):
    only = int(argv[argv.index('--vol') + 1]) if '--vol' in argv else None
    as_json = '--json' in argv
    for v in VOLUMES:
        if only and v['no'] != only: continue
        pages = read_pages(vol_dir(v))
        if as_json:
            for pg in pages:
                d = asdict(pg); d['vol'] = v['no']; d['terms'] = [asdict(t) for t in parse_terms(pg.terms)]
                print(json.dumps(d, ensure_ascii=False))
            continue
        terms = [t for pg in pages for t in parse_terms(pg.terms)]
        stray = sum(1 for pg in pages for l in pg.terms if l.strip() and not parse_term(l))
        words = sum(len(l.split()) for pg in pages for l in pg.text_lines)
        print(f'vol {v["no"]:2d}  pages {len(pages):4d}  words {words:7d}  terms {len(terms):5d}'
              f'  (heading/main {sum(t.strong for t in terms):5d})  non-term lines in terms {stray}')


if __name__ == '__main__':
    main(sys.argv[1:])
