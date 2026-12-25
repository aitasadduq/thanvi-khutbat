"""RAG Phase 1 data: passages and index heads for every finished volume (RAG_PLAN.md §5, §9 Phase 1).

Reads page-notes and toc.tsv only through tools/khutbat_data.py (the shared parser), and makes the site's
highlight links with tools/build_site.py, so passages, the site and the index never disagree.

Writes to rag/data/ (not committed; RAG_PLAN.md §10):
    passages.jsonl   chunks of about 250–400 words, never across two sermons, preferably split at sub-headings,
                     allowed to cross a page break (then `pages` lists every page). Schema in RAG_PLAN.md §5.1,
                     plus `subheadings` (all sub-headings the chunk covers), `link` (site page with the passage
                     start highlighted) and `words`.
    heads.jsonl      one row per index head and per sub-entry over all volumes, heads merged as in the index
                     (MERGE, PEOPLE_MERGE), with every (vol, page, depth) reference. RAG_PLAN.md §5.2.
    stats.json       counts per volume, for checking a rebuild.

Usage:
    python3 -I rag/build.py [--vol N[,N...]] [--out DIR] [--no-links]

--no-links skips rendering the site pages (much faster; `link` then has no highlight locator).
Then `python3 -I rag/build_search.py` turns these files into the site's search data (site/search/).
"""
import os, re, sys, json, hashlib, string, time
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'tools'))
from khutbat_data import VOLUMES, vol_dir, read_pages, read_toc, parse_terms, canonical_head, normalise, norm

TARGET_MIN, TARGET_MAX = 250, 400     # words per passage (RAG_PLAN.md §5.1)
CARRY = 80          # a chunk shorter than this is carried over a sub-heading instead of closed there
TAIL = 60           # a last piece shorter than this joins the chunk before it (same sermon) if that stays ≤ MERGE_MAX
MERGE_MAX = 480

AYAH = re.compile(r'﴿(\d+:[\d:-]+)\|([^﴾]*)﴾')
MASURA = re.compile(r'^\[(خطبہ ماثورہ|خطبہ):')     # the fixed opening khutba: the same in every sermon, not indexed
FOOTNOTE = re.compile(r'^\[حاشیہ:')
HIJRI_MONTHS = ('محرم', 'صفر', 'ربیع', 'جمادی', 'جمادیٰ', 'رجب', 'شعبان', 'رمضان', 'شوال', 'ذیقعدہ', 'ذی قعدہ',
                'ذوالقعدہ', 'ذی القعدہ', 'ذی الحجہ', 'ذوالحجہ', 'ذیحجہ')
HIJRI = re.compile(r'[۰-۹0-9]{1,2}\s+(?:' + '|'.join(HIJRI_MONTHS) + r')[^\s]*(?:\s+\S+){0,2}?\s+[۰-۹0-9]{4}\s*ھ')
STOP = set(normalise('کا کی کے میں سے کو نے اور ہے ہیں ہو یہ وہ کہ جو بھی تو پر ایک نہ نہیں تھا تھی تھے کر '
                     'ہی اس ان جس جن کسی کچھ اپنے اپنی اپنا یا لیے بعد پھر اگر مگر جب تک ساتھ طرح والا والے والی '
                     'حضرت مولانا اللہ علیہ صلی وسلم رضی عنہ تعالی فی من علی الی ما لا').split())


# ---- Text pieces ------------------------------------------------------------------------------------------

def split_sentences(text):
    """Sentences of a line, split after ۔ ؟ ! (and . ? at a word end) outside ﴿…﴾ and «…»."""
    out, depth, start, i = [], 0, 0, 0
    while i < len(text):
        c = text[i]
        if c in '﴿«': depth += 1
        elif c in '﴾»': depth = max(0, depth - 1)
        elif depth == 0 and c in '۔؟!?.' and (i + 1 == len(text) or text[i + 1] == ' '):
            out.append(text[start:i + 1].strip()); start = i + 1
        i += 1
    if text[start:].strip(): out.append(text[start:].strip())
    return [s for s in out if s]


def strip_ayah(text):
    """(text with ﴿ref|ayah﴾ written ﴿ayah﴾, [refs])."""
    refs = [m.group(1) for m in AYAH.finditer(text)]
    return AYAH.sub(lambda m: '﴿' + m.group(2) + '﴾', text), refs


class Piece:
    """A sentence (or a heading-free unit such as a couplet line or footnote) with its page(s)."""
    __slots__ = ('text', 'pages', 'para_end', 'words', 'ayat')
    def __init__(self, text, pages, para_end):
        self.text, self.ayat = strip_ayah(text)
        self.pages, self.para_end, self.words = list(pages), para_end, len(self.text.split())


def sermon_of(toc):
    """printed page -> sermon (the site's running head: the last sermon starting on or before the page)."""
    starts = []
    for r in toc:
        if not starts or starts[-1][1] != r['khutba']: starts.append((r['page'], r['khutba']))
    def f(page):
        k = ''
        for p, name in starts:
            if p <= page: k = name
        return k
    return f


def segments(v):
    """Yield (sermon, subheading, [Piece], first page of the sermon) in reading order. A segment is the text
    under one sub-heading; a sentence cut by a page break is joined (its Piece lists both pages); footnotes are
    put after the sentence they interrupt."""
    d = vol_dir(v)
    pages = read_pages(d)
    sermon = sermon_of(read_toc(d))
    cur = None          # [sermon, subheading, pieces]
    buf, buf_pages, held = '', [], []     # open sentence (cut by a page break) and footnotes waiting for it

    def flush_buf(para_end=True):
        nonlocal buf, buf_pages
        if buf.strip():
            cur[2].append(Piece(buf.strip(), buf_pages, para_end))
        buf, buf_pages = '', []
        for f in held: cur[2].append(Piece(f[0], [f[1]], True))
        held.clear()

    for pg in pages:
        k = sermon(pg.printed)
        if cur is None or k != cur[0]:
            if cur is not None:
                flush_buf(); yield tuple(cur) + (cur_start,)
            cur, cur_start = [k, '', []], pg.printed
        text_idx = [i for i, l in enumerate(pg.lines) if l.strip() and not l.startswith('#')
                    and not l.startswith('خلاصہ:') and not FOOTNOTE.match(l.strip())]
        last_text = text_idx[-1] if text_idx else -1
        for i, line in enumerate(pg.lines):
            s = line.strip()
            if not s or s.startswith('خلاصہ:'): continue
            if s.startswith('#'):
                titles = [h.strip() for h in s.lstrip('#').split(' / ') if h.strip()]
                if s.startswith('# ') and norm(titles[0]) == norm(k): continue    # the sermon title itself
                if any(t == 'خطبہ ماثورہ' for t in titles): continue
                flush_buf()
                yield tuple(cur) + (cur_start,)
                cur = [k, ' / '.join(titles), []]
                continue
            if MASURA.match(s): continue
            if FOOTNOTE.match(s):
                if buf.strip(): held.append((s, pg.printed))
                else: cur[2].append(Piece(s, [pg.printed], True))
                continue
            sents = split_sentences(s)
            for j, sent in enumerate(sents):
                if buf:
                    buf += ' ' + sent
                    if pg.printed not in buf_pages: buf_pages.append(pg.printed)
                else:
                    buf, buf_pages = sent, [pg.printed]
                last = j == len(sents) - 1
                ends = sent[-1] in '۔؟!?.'
                if last and i == last_text and not ends:
                    continue            # the sentence goes on on the next page
                flush_buf(para_end=last)
    if cur is not None:
        flush_buf(); yield tuple(cur) + (cur_start,)


# ---- Chunking ---------------------------------------------------------------------------------------------

def split_long(p):
    """A Piece over TARGET_MAX words, cut into nearly equal parts on word boundaries."""
    w = p.text.split()
    n = -(-len(w) // 300)
    size = -(-len(w) // n)
    out = []
    for i in range(0, len(w), size):
        q = Piece(' '.join(w[i:i + size]), p.pages, p.para_end and i + size >= len(w))
        out.append(q)
    # ayah refs: a ﴿…﴾ never contains a sentence break, so give each part the refs whose text it holds
    if p.ayat:
        for q in out: q.ayat = list(p.ayat)
    return out


def chunk_volume(v):
    """[{sermon, subheadings, pieces, start}] for a volume."""
    chunks = []
    def new(sermon, sub, start):
        chunks.append({'sermon': sermon, 'subheadings': [sub] if sub else [], 'pieces': [], 'start': start})
        return chunks[-1]
    def words(c): return sum(p.words for p in c['pieces'])
    cur = None
    for sermon, sub, pieces, start in segments(v):
        if not pieces:
            if cur is not None and cur['sermon'] == sermon and sub and words(cur) < CARRY:
                cur['subheadings'].append(sub)
            continue
        if cur is not None and cur['sermon'] == sermon and words(cur) < CARRY:
            if sub: cur['subheadings'].append(sub)       # carried over the sub-heading
            if sub: cur['pieces'].append(Piece(sub, cur['pieces'][-1].pages[-1:] if cur['pieces'] else pieces[0].pages[:1], True))
        else:
            cur = new(sermon, sub, start)
        for p0 in pieces:
            for p in (split_long(p0) if p0.words > TARGET_MAX else [p0]):
                n = words(cur)
                if n and (n + p.words > TARGET_MAX or (n >= TARGET_MIN and cur['pieces'][-1].para_end)):
                    cur = new(sermon, sub, start)
                cur['pieces'].append(p)
        # a short tail joins the chunk before it, if both lie in this segment and the result stays small
        if len(chunks) >= 2:
            a, b = chunks[-2], chunks[-1]
            if (a['sermon'] == b['sermon'] and a['subheadings'][-1:] == b['subheadings'][:1] and words(b) < TAIL
                    and words(a) + words(b) <= MERGE_MAX and len(b['subheadings']) <= 1):
                a['pieces'] += b['pieces']; chunks.pop(); cur = a
    return [c for c in chunks if c['pieces']]


# ---- Terms and metadata -----------------------------------------------------------------------------------

def content_words(s):
    return {w for w in normalise(s).split() if w not in STOP and len(w) > 2}


def ayah_key(ref):
    """'2:183-184' -> (2, {183, 184})."""
    s, _, a = ref.partition(':')
    nums = [int(x) for x in re.findall(r'\d+', a)]
    return int(s), set(range(nums[0], nums[-1] + 1)) if nums else set()


def assign_terms(v, chunks, page_terms, ayah_refs):
    """Give every term of a page to the chunk on that page whose text fits it best."""
    on_page = defaultdict(list)       # page -> [(chunk index, words on that page, ayah refs there, text there)]
    for ci, c in enumerate(chunks):
        per = defaultdict(list)
        for p in c['pieces']:
            for page in p.pages: per[page].append(p)      # a sentence cut by a page break counts on both
        for page, ps in per.items():
            on_page[page].append((ci, set().union(*(content_words(p.text) for p in ps)),
                                  [ayah_key(r) for p in ps for r in p.ayat], sum(p.words for p in ps)))
        c['terms'] = []
    for page, terms in page_terms.items():
        cands = on_page.get(page)
        if not cands:
            # a page with only a sermon title: its terms go with the text that follows (next page or the one after)
            cands = next((on_page[q][:1] for q in (page + 1, page + 2) if on_page.get(q)), None)
            if not cands: continue
        for t in terms:
            best, best_score = None, -1
            want = content_words(t.sub + ' ' + t.head)
            refs = ayah_refs(t.head) if t.section == 'ayat' else []
            for ci, cw, ay, n in cands:
                score = len(want & cw)
                subs = [norm(s) for s in chunks[ci]['subheadings']]
                if t.subheading and norm(t.subheading) in subs: score += 5
                if t.depth == 'heading' and any(norm(t.head) in s or norm(t.sub) in s for s in subs if s): score += 3
                for surah, nums in refs:
                    if any(s == surah and (not nums or nums & a) for s, a in ay): score += 10
                score += n / 100000        # tie: the chunk with more text on the page
                if score > best_score: best, best_score = ci, score
            chunks[best]['terms'].append({'type': t.type, 'head': canonical_head(t.section, t.head), 'sub': t.sub,
                                          'depth': t.depth, 'page': page})


def sermon_meta(first_page_text, first_page_terms):
    meta = {}
    places = [t.head for t in first_page_terms if t.section == 'places']
    if places: meta['place'] = places[0]
    m = HIJRI.search(first_page_text)
    if m: meta['date_hijri'] = re.sub(r'\s+', ' ', m.group(0))
    return meta


# ---- Volume -----------------------------------------------------------------------------------------------

def letters():
    for c in string.ascii_lowercase: yield c
    for a in string.ascii_lowercase:
        for b in string.ascii_lowercase: yield a + b


def build_volume(v, with_links=True):
    d = vol_dir(v)
    pages = read_pages(d)
    page_terms = defaultdict(list)
    page_text = defaultdict(str)
    for pg in pages:
        page_terms[pg.printed] += parse_terms(pg.terms)
        page_text[pg.printed] += ' '.join(l for l in pg.lines if not l.startswith('#')) + ' '
    chunks = chunk_volume(v)

    import build_site
    assign_terms(v, chunks, page_terms, build_site.ayah_refs)
    toks = build_site.volume_page_tokens(v) if with_links else {}

    out, ids, metas = [], defaultdict(letters), {}
    for c in chunks:
        ps = c['pieces']
        pages_c = sorted({pg for p in ps for pg in p.pages})
        text, line = [], []
        for p in ps:
            line.append(p.text)
            if p.para_end: text.append(' '.join(line)); line = []
        if line: text.append(' '.join(line))
        text = '\n'.join(text)
        first = pages_c[0]
        if c['sermon'] not in metas:
            metas[c['sermon']] = sermon_meta(page_text[c['start']], page_terms[c['start']])
        link = f'v{v["no"]:02d}.html#p{ps[0].pages[0]}'
        if with_links and ps[0].pages[0] in toks:
            words = [w for w in ps[0].text.split()][:10]
            loc = build_site.locate(toks[ps[0].pages[0]], [' '.join(words)])
            if loc: link += '~' + loc
        ayat = list(dict.fromkeys(r for p in ps for r in p.ayat))
        rec = {
            'id': f'v{v["no"]:02d}-{ps[0].pages[0]:04d}-{next(ids[ps[0].pages[0]])}',
            'vol': v['no'], 'vol_title': v['title'], 'pages': pages_c,
            'sermon': c['sermon'], 'subheading': c['subheadings'][0] if c['subheadings'] else '',
            'subheadings': c['subheadings'], 'text': text, 'words': len(text.split()), 'ayat': ayat,
            'terms': c['terms'], 'sermon_meta': metas[c['sermon']], 'link': link,
            'hash': hashlib.md5(text.encode('utf-8')).hexdigest(),
        }
        out.append(rec)
    return out, pages, page_terms


DEPTH_RANK = {'heading': 0, 'main': 1, 'mention': 2}


def build_heads(all_terms):
    """all_terms: [(vol, page, Term)]. One row per (section, head) and per (section, head, sub)."""
    rows = {}
    types = defaultdict(Counter)
    for vol, page, t in all_terms:
        head = canonical_head(t.section, t.head)
        types[(t.section, head)][t.type] += 1
        for sub in ([''] + ([t.sub] if t.sub else [])):
            r = rows.setdefault((t.section, head, sub), {})
            k = (vol, page)
            if k not in r or DEPTH_RANK[t.depth] < DEPTH_RANK[r[k]]: r[k] = t.depth
    out = []
    for (sec, head, sub), refs in rows.items():
        out.append({'section': sec, 'type': types[(sec, head)].most_common(1)[0][0], 'head': head, 'sub': sub,
                    'refs': [{'vol': vol, 'page': page, 'depth': dep} for (vol, page), dep in sorted(refs.items())],
                    'norm': normalise(head + (' ' + sub if sub else ''))})
    out.sort(key=lambda r: (r['section'], r['head'], r['sub']))
    return out


def main(argv):
    only = None
    if '--vol' in argv: only = {int(x) for x in argv[argv.index('--vol') + 1].split(',')}
    out_dir = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join(HERE, 'data')
    with_links = '--no-links' not in argv
    os.makedirs(out_dir, exist_ok=True)
    all_terms, stats, n = [], {}, 0
    t0 = time.time()
    with open(os.path.join(out_dir, 'passages.jsonl'), 'w', encoding='utf-8') as f:
        for v in VOLUMES:
            if only and v['no'] not in only: continue
            recs, pages, page_terms = build_volume(v, with_links)
            for r in recs: f.write(json.dumps(r, ensure_ascii=False) + '\n')
            for page, ts in page_terms.items():
                all_terms += [(v['no'], page, t) for t in ts]
            ws = [r['words'] for r in recs]
            page_words = sum(len(l.split()) for pg in pages for l in pg.text_lines)
            stats[v['no']] = {
                'pages': len(pages), 'passages': len(recs), 'words': sum(ws), 'page_words': page_words,
                'min_words': min(ws), 'max_words': max(ws), 'under_100': sum(w < 100 for w in ws),
                'terms': sum(len(ts) for ts in page_terms.values()),
                'terms_assigned': sum(len(r['terms']) for r in recs),
                'with_locator': sum('~' in r['link'] for r in recs),
                'sermons': len({r['sermon'] for r in recs}),
            }
            n += len(recs)
            print(f'vol {v["no"]:2d}: {len(recs):5d} passages, {sum(ws):7d} words '
                  f'(pages {page_words}), {stats[v["no"]]["terms_assigned"]}/{stats[v["no"]]["terms"]} terms, '
                  f'{time.time() - t0:.0f}s', flush=True)
    heads = build_heads(all_terms)
    with open(os.path.join(out_dir, 'heads.jsonl'), 'w', encoding='utf-8') as f:
        for h in heads: f.write(json.dumps(h, ensure_ascii=False) + '\n')
    stats['total'] = {'passages': n, 'heads': len(heads), 'head_rows_sub': sum(1 for h in heads if h['sub'])}
    json.dump(stats, open(os.path.join(out_dir, 'stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{n} passages, {len(heads)} head rows -> {out_dir}')


if __name__ == '__main__':
    main(sys.argv[1:])
