"""RAG Phase 2: routing and hybrid retrieval over the Phase 1 data (RAG_PLAN.md §6).

Three ranked lists over passages, fused by weighted reciprocal rank:
    A  lexical   BM25 over the passage words
    B  dense     bge-m3 cosine over the passage vectors (rag/embed.py; left out while there are no vectors)
    C  heads     index heads that match by words and, with vectors, by meaning; a head's rank goes to every
                 passage on the pages it points to
Before that, a query that is an ayah reference, a volume + page or a sermon title is answered by look-up, and
Roman Urdu is written in Urdu letters (rag/roman.py) for the word lists.

Word lists follow the site's search page (tools/build_site.py SEARCH_JS): same normalisation, constants and stop
words.

Usage:
    python3 -I rag/retrieve.py "query" [--data rag/data] [--vol N] [--top 6] [--lists ABC] [--rerank]

As a library: `R = Retriever(data_dir)`; `R.search(q)` returns Result(route, ranked, lists, words).
"""
import os, re, sys, json, math, difflib
from collections import Counter, defaultdict, namedtuple

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'tools')]
from khutbat_data import normalise, ASCII_DIG
from build_search import STOP, DROP_DF, ayah_expand
from roman import Roman, is_latin, is_roman_urdu, may_be_roman_urdu

K1, B = 1.2, 0.75
DEPTH = {'heading': 0, 'main': 1, 'mention': 2}
CONFIG = os.path.join(HERE, 'config.json')
# Starting values of RAG_PLAN.md §6.4. rag/evaluate.py --tune writes better ones to rag/config.json.
DEFAULTS = {'wA': 1.0, 'wB': 1.0, 'wC': 1.0, 'rrf_k': 60, 'depth_bonus': 0.0002, 'type_bonus': 0.002}
LIST_LEN = 300          # passages kept per list
HEADS_USED = 40         # heads used per kind of match in list C
PER_SERMON = 2          # passages of one sermon among the sources given to a reader (RAG_PLAN.md §6.4 step 5)

# Words that name an index category: passages carrying a term of that type get `type_bonus`.
CATEGORY = {'حکایت': 'حکایت', 'واقعہ': 'حکایت', 'قصہ': 'حکایت', 'story': 'حکایت', 'anecdote': 'حکایت',
            'مثال': 'مثال', 'تمثیل': 'مثال', 'parable': 'مثال', 'analogy': 'مثال',
            'شعر': 'شعر', 'couplet': 'شعر', 'verse of poetry': 'شعر', 'حدیث': 'حدیث', 'hadith': 'حدیث'}

# Common English/Roman names of the surahs, in order.
SURAH_EN = ('fatiha baqarah imran nisa maidah anam araf anfal tawbah yunus hud yusuf rad ibrahim hijr nahl '
            'isra kahf maryam taha anbiya hajj muminun nur furqan shuara naml qasas ankabut rum luqman sajdah '
            'ahzab saba fatir yasin saffat sad zumar ghafir fussilat shura zukhruf dukhan jathiyah ahqaf '
            'muhammad fath hujurat qaf dhariyat tur najm qamar rahman waqiah hadid mujadilah hashr mumtahanah '
            'saff jumuah munafiqun taghabun talaq tahrim mulk qalam haqqah maarij nuh jinn muzzammil muddaththir '
            'qiyamah insan mursalat naba naziat abasa takwir infitar mutaffifin inshiqaq buruj tariq ala '
            'ghashiyah fajr balad shams layl duha sharh tin alaq qadr bayyinah zalzalah adiyat qariah takathur '
            'asr humazah fil quraysh maun kawthar kafirun nasr masad ikhlas falaq nas').split()
SURAH_ALIAS = {'tauba': 9, 'toba': 9, 'bani israil': 17, 'momin': 40, 'mumin': 40, 'dahr': 76, 'inshirah': 94,
               'lahab': 111, 'hamim sajdah': 41, 'noor': 24, 'room': 30, 'qiyama': 75, 'jumma': 62, 'juma': 62,
               'lail': 92, 'asar': 103, 'zariyat': 51, 'ale imran': 3, 'aal imran': 3, 'al e imran': 3}

Result = namedtuple('Result', 'route ranked lists words')


def _latin_key(s):
    s = re.sub(r"[^a-z ]", '', re.sub(r"[-_]", ' ', s.lower()))
    s = re.sub(r'\b(?:al|an|ar|as|at|az|ad|ash|adh)\s+', '', s + ' ').strip()
    return re.sub(r'(.)\1', r'\1', s).rstrip('h')


_SURAH_KEYS = {_latin_key(n): i + 1 for i, n in enumerate(SURAH_EN)}
_SURAH_KEYS.update({_latin_key(n): i for n, i in SURAH_ALIAS.items()})


def surah_from_latin(name, loose=False):
    """Number of a surah from its name in Latin letters, or None. loose: also a near spelling."""
    k = _latin_key(name)
    if k in _SURAH_KEYS: return _SURAH_KEYS[k]
    m = difflib.get_close_matches(k, _SURAH_KEYS, 1, 0.8) if loose and len(k) > 3 else []
    return _SURAH_KEYS[m[0]] if m else None


def _surahs_urdu():
    from arabic import SURAH_NO
    out = {}
    for name, no in SURAH_NO.items():
        k = normalise(name)
        if not k: continue
        out[k] = no
        if k.startswith('ال') and len(k) > 3: out.setdefault(k[2:], no)
    return out


_SURAH_UR = _surahs_urdu()
_FILL = {'سورہ', 'سورت', 'ایت', 'ایات', 'نمبر', 'کی', 'ایہ'}


def ayah_query(q):
    """'s:a' if the query is an ayah reference in one of the usual forms, else None."""
    d = q.translate(ASCII_DIG).strip()
    m = re.fullmatch(r'\D{0,20}?(\d{1,3})\s*[:：]\s*(\d{1,3})\s*[.?؟]?', d)
    if m and not re.search(r'جلد|vol', d, re.I): s, a = map(int, m.groups())
    else:
        lat = re.fullmatch(r"\s*((?:surah?|surat|sura)\s+)?([a-z' \-]+?)[\s,:]*(?:(?:verse|ayah?|ayat|aayat)\s*)?"
                           r"(?:no\.?|number)?\s*(\d{1,3})\s*[.?]?", d, re.I)
        if lat:
            s, a = surah_from_latin(lat.group(2), loose=bool(lat.group(1))), int(lat.group(3))
        else:
            t = [w for w in normalise(q).split() if w not in _FILL]
            if len(t) < 2 or not t[-1].isdigit(): return None
            name = ' '.join(t[:-1])
            s, a = _SURAH_UR.get(name) or _SURAH_UR.get('ال' + name), int(t[-1])
    return f'{s}:{a}' if s and 1 <= s <= 114 and 1 <= a <= 286 else None


def page_query(q):
    """(volume, page) if the query names both: «جلد ۲ صفحہ ۱۶», 'vol 2 p 16'."""
    m = re.fullmatch(r'\s*(?:جلد|vol(?:ume)?\.?|jild)\s*(\d{1,2})[\s،,:]*(?:صفحہ|ص|page|pg?\.?|safha)\s*\.?\s*(\d{1,3})\s*',
                     q.translate(ASCII_DIG), re.I)
    return (int(m.group(1)), int(m.group(2))) if m else None


class BM25:
    """BM25 with the site's formula over lists of words."""
    def __init__(self, docs, drop=()):
        self.n = len(docs)
        self.len = np.array([len(d) for d in docs], dtype=np.float32)
        self.norm = K1 * (1 - B + B * self.len / max(self.len.mean() if self.n else 1, 1e-9))
        post = defaultdict(lambda: ([], []))
        for i, d in enumerate(docs):
            for w, c in Counter(d).items():
                if w in drop: continue
                p = post[w]; p[0].append(i); p[1].append(c)
        self.post = {w: (np.array(i, dtype=np.int32), np.array(c, dtype=np.float32)) for w, (i, c) in post.items()}

    def score(self, words):
        """(scores, number of query words found) per document."""
        sc, hit = np.zeros(self.n, np.float32), np.zeros(self.n, np.int16)
        for w in words:
            p = self.post.get(w)
            if p is None: continue
            i, tf = p
            idf = math.log(1 + (self.n - len(i) + .5) / (len(i) + .5))
            sc[i] += idf * tf * (K1 + 1) / (tf + self.norm[i]); hit[i] += 1
        return sc, hit


def best(scores, k, floor=0.0):
    """Indices of the k highest scores above floor, best first, ties in document order."""
    ok = np.flatnonzero(scores > floor)
    return ok[np.lexsort((ok, -scores[ok]))][:k]


def load_jsonl(path):
    with open(path, encoding='utf-8') as f: return [json.loads(l) for l in f]


class Retriever:
    def __init__(self, data=None, config=None, encoder=None, reranker=None, vectors=True):
        """encoder: function(list of texts) -> unit vectors, for queries; made from the vectors' manifest when
        needed. vectors=False leaves list B and the meaning half of list C out."""
        data = data or os.path.join(HERE, 'data')
        self.cfg = dict(DEFAULTS)
        if config is None and os.path.exists(CONFIG): config = json.load(open(CONFIG, encoding='utf-8'))
        self.cfg.update(config or {})
        self.passages = load_jsonl(os.path.join(data, 'passages.jsonl'))
        self.heads = load_jsonl(os.path.join(data, 'heads.jsonl'))
        P = self.passages
        docs = [normalise(' '.join([p['sermon'], ' / '.join(p['subheadings']), p['text']])).split() for p in P]
        df = Counter(w for d in docs for w in set(d))
        self.drop = {w for w, c in df.items() if c > DROP_DF * len(P)} | STOP
        self.lex = BM25(docs, self.drop)
        self.head_lex = BM25([h['norm'].split() for h in self.heads])
        self.head_sub = np.array([1.1 if h['sub'] else 1.0 for h in self.heads], np.float32)
        self.vol = np.array([p['vol'] for p in P])
        self.by_page, self.ayat, self.titles = defaultdict(list), defaultdict(list), defaultdict(list)
        for i, p in enumerate(P):
            for pg in p['pages']: self.by_page[p['vol'], pg].append(i)
            for a in dict.fromkeys(a for r in p['ayat'] for a in ayah_expand(r)): self.ayat[a].append(i)
            self.titles[normalise(p['sermon'])].append(i)
        self.types = [{t['type'] for t in p['terms']} for p in P]
        self.head_docs = {}
        self.roman = Roman(df)
        self.reranker = reranker
        self.vec = self.encoder = None
        if vectors:
            import embed
            self.vec = embed.load(data, P, self.heads)      # None when not embedded; refuses vectors of other text
            if self.vec: self.encoder = encoder or embed.query_encoder(self.vec['manifest'])

    # ---- lists
    def docs_of_head(self, j):
        """[(passage, depth)] of a head, heading pages first."""
        if j not in self.head_docs:
            d = {}
            for r in self.heads[j]['refs']:
                for i in self.by_page.get((r['vol'], r['page']), ()):
                    d[i] = min(d.get(i, 2), DEPTH[r['depth']])
            self.head_docs[j] = sorted(d.items(), key=lambda x: (x[1], x[0]))
        return self.head_docs[j]

    def list_a(self, words, mask):
        return [int(i) for i in best(self.lex.score(words)[0] * mask, LIST_LEN)]

    def list_b(self, qv, mask):
        sc = self.vec['passages'](qv)
        return [int(i) for i in best(np.where(mask > 0, sc, -1), LIST_LEN, -1)]

    def list_c(self, words, qv, mask):
        """(passages, {passage: best depth}). Word matches and meaning matches of heads are fused by rank."""
        orders = []
        sc, hit = self.head_lex.score(words)
        if len(hit) and hit.max() > 0:     # heads holding as many query words as any head does
            orders.append(best(np.where(hit == hit.max(), sc * self.head_sub, 0), HEADS_USED))
        if qv is not None: orders.append(best(self.vec['heads'](qv), HEADS_USED))
        rank = defaultdict(float)
        for o in orders:
            for r, j in enumerate(o): rank[int(j)] += 1 / (self.cfg['rrf_k'] + r + 1)
        docs, depth = [], {}
        for j in sorted(rank, key=lambda j: (-rank[j], j)):
            for i, d in self.docs_of_head(j):
                if not mask[i]: continue
                if i not in depth: docs.append(i)
                depth[i] = min(depth.get(i, 2), d)
        return docs[:LIST_LEN], depth

    def fuse(self, lists, depth=None, category=None, cfg=None):
        """Weighted reciprocal-rank fusion; depth and category are small bonuses, never a penalty."""
        c = {**self.cfg, **(cfg or {})}
        s = defaultdict(float)
        for name, docs in lists.items():
            w = c['w' + name]
            if not w: continue
            for r, i in enumerate(docs): s[i] += w / (c['rrf_k'] + r + 1)
        for i in s:
            if depth and i in depth: s[i] += (2 - depth[i]) * c['depth_bonus']
            if category and category in self.types[i]: s[i] += c['type_bonus']
        return sorted(s, key=lambda i: (-s[i], i))

    # ---- query
    def prepare(self, q):
        """(words for the word lists, text for the encoder, category)."""
        text, words, low = q, normalise(q).split(), q.lower()
        if is_latin(q) and (is_roman_urdu(q) or may_be_roman_urdu(q)):
            ur = self.roman.urdu(q)
            words = normalise(ur).split()
            if is_roman_urdu(q): text = ur       # a bare name or term goes to the encoder as typed
        cat = next((t for w, t in CATEGORY.items() if (w in words or re.search(rf'\b{w}\b', low))), None)
        return [w for w in dict.fromkeys(words) if w not in self.drop], text, cat

    def lists(self, q, vol=None, use='ABC'):
        """The separate lists for a query (rag/evaluate.py scores and tunes on these)."""
        words, text, cat = self.prepare(q)
        mask = (self.vol == vol).astype(np.float32) if vol else np.ones(len(self.passages), np.float32)
        qv = self.encoder([text])[0] if self.vec and ('B' in use or 'C' in use) else None
        out, depth = {}, {}
        if 'A' in use: out['A'] = self.list_a(words, mask)
        if 'B' in use and qv is not None: out['B'] = self.list_b(qv, mask)
        if 'C' in use: out['C'], depth = self.list_c(words, qv, mask)
        return out, depth, cat, words

    def route(self, q):
        """(name, passages) for a query answered by look-up, else (None, [])."""
        a = ayah_query(q)
        if a: return 'ayah', self.ayat.get(a, [])
        p = page_query(q)
        if p: return 'page', self.by_page.get(p, [])
        t = self.titles.get(normalise(q))
        if t: return 'sermon', t
        return None, []

    def search(self, q, vol=None, use='ABC', rerank=False):
        route, docs = self.route(q)
        if route: return Result(route, [i for i in docs if not vol or self.vol[i] == vol], {}, [])
        lists, depth, cat, words = self.lists(q, vol, use)
        ranked = self.fuse(lists, depth, cat)
        if rerank:
            top = ranked[:30]
            fn = self.reranker or bge_reranker()
            sc = fn(q, [self.passages[i]['text'] for i in top])
            ranked = [i for _, i in sorted(zip(sc, top), key=lambda x: -x[0])] + ranked[30:]
        return Result(None, ranked, lists, words)

    def sources(self, ranked, top=6):
        """The first `top` passages with at most PER_SERMON from one sermon (for the answer layer)."""
        out, n = [], Counter()
        for i in ranked:
            k = (self.passages[i]['vol'], self.passages[i]['sermon'])
            if n[k] >= PER_SERMON: continue
            n[k] += 1; out.append(i)
            if len(out) == top: break
        return out


def bge_reranker(name='BAAI/bge-reranker-v2-m3'):
    """function(query, texts) -> scores. Downloads the model at first use; optional (RAG_PLAN.md §6.4 step 4)."""
    from sentence_transformers import CrossEncoder
    m = CrossEncoder(name, max_length=1024)
    return lambda q, texts: [float(x) for x in m.predict([(q, t) for t in texts])]


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('query'); ap.add_argument('--data'); ap.add_argument('--vol', type=int)
    ap.add_argument('--top', type=int, default=6); ap.add_argument('--lists', default='ABC')
    ap.add_argument('--rerank', action='store_true')
    a = ap.parse_args(argv)
    R = Retriever(a.data)
    r = R.search(a.query, a.vol, a.lists, a.rerank)
    print(f'route: {r.route or "search"}   words: {" ".join(r.words)}   lists: '
          f'{", ".join(f"{k} {len(v)}" for k, v in r.lists.items())}' + ('' if R.vec else '   (no vectors)'))
    for i in (r.ranked[:a.top] if r.route else R.sources(r.ranked, a.top)):
        p = R.passages[i]
        print(f'\n[{p["id"]}] {p["link"]}  {p["sermon"]} > {p["subheading"]}\n{" ".join(p["text"].split()[:45])} …')


if __name__ == '__main__':
    main(sys.argv[1:])
