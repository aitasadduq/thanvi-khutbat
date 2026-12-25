"""RAG Phase 1: the browser search index for the site's search page (RAG_PLAN.md §9 Phase 1, lists A and C).

Reads rag/data/passages.jsonl and heads.jsonl (run rag/build.py first) and writes static files that
site/search.html loads on demand, so a search fetches only the parts it needs:

    search/meta.json      passage table (volume, pages, sermon, sub-heading, length, highlight locator), BM25
                          constants, head lengths, the words left out of the index, surah names for ayah
                          references, shard and block sizes
    search/p/NNN.json     list A: inverted index over passage words, sharded by a hash of the word;
                          {word: [passage delta, tf, passage delta, tf, …]}
    search/h/NN.json      list C: inverted index over index heads + sub-entries; {word: [head delta, …]}
    search/hd/NNN.json    head rows in blocks of HEAD_BLOCK: [section, head, sub, word count, [passage*3+depth …]]
    search/ay.json        {"2:183": [passage, …]} for ayah-reference queries
    search/t/NNN.json     passages in blocks of TEXT_BLOCK: [text, [[type, head, sub, depth], …]] for results

Words are normalised with khutbat_data.normalise(); the page's JavaScript does the same with the constants that
tools/build_site.py writes from the same module (`search_js_constants`). The shard hash is FNV-1a over UTF-16
code units, as in the page.

Usage:
    python3 -I rag/build_search.py [--data rag/data] [--out site/search]
"""
import os, re, sys, json, shutil
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from khutbat_data import normalise
sys.path.insert(0, HERE)
from build import STOP
# Function words only: names of Allah, honorifics and salutations stay searchable («اللہ سے محبت»).
STOP = STOP - set(normalise('اللہ تعالی حضرت مولانا علیہ صلی وسلم رضی عنہ').split())

P_SHARDS, H_SHARDS, HEAD_BLOCK = 256, 64, 1000
DROP_DF = 0.6           # besides the function words (build.STOP), a word in more than this share of passages
                        # is left out of list A and of queries
TEXT_BLOCK = 100        # passages per text file
DEPTH = {'heading': 0, 'main': 1, 'mention': 2}
SECTION_ORDER = ['topics', 'ayat', 'hadith', 'people', 'stories', 'parables', 'places', 'books', 'poetry', 'sayings']


def shard(word, n):
    """FNV-1a (32-bit) over the UTF-16 code units of the word, mod n. The page computes the same."""
    h = 0x811C9DC5
    b = word.encode('utf-16-le')
    for i in range(0, len(b), 2):
        h ^= b[i] | (b[i + 1] << 8)
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h % n


def ayah_expand(ref):
    """'2:183-184' -> ['2:183', '2:184']."""
    s, _, a = ref.partition(':')
    nums = [int(x) for x in re.findall(r'\d+', a)]
    if not nums: return []
    lo, hi = nums[0], nums[-1]
    if hi < lo or hi - lo > 300: hi = lo
    return [f'{int(s)}:{n}' for n in range(lo, hi + 1)]


def dump(path, obj):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))


def main(argv):
    data = argv[argv.index('--data') + 1] if '--data' in argv else os.path.join(HERE, 'data')
    out = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join(ROOT, 'site', 'search')
    passages = [json.loads(l) for l in open(os.path.join(data, 'passages.jsonl'), encoding='utf-8')]
    heads = [json.loads(l) for l in open(os.path.join(data, 'heads.jsonl'), encoding='utf-8')]
    if os.path.isdir(out): shutil.rmtree(out)
    for d in ('p', 'h', 'hd', 't'): os.makedirs(os.path.join(out, d))

    # ---- passages: table and list A
    vols, sermons, subs = {}, [], []
    s_ix, sub_ix = {}, {}
    table = {k: [] for k in ('vol', 'p0', 'p1', 'sermon', 'sub', 'len', 'loc')}
    tf_docs = []
    df = Counter()
    for i, r in enumerate(passages):
        vols.setdefault(r['vol'], {'title': r['vol_title'], 'first': i, 'count': 0})['count'] += 1
        key = (r['vol'], r['sermon'])
        if key not in s_ix: s_ix[key] = len(sermons); sermons.append(r['sermon'])
        sub = ' / '.join(r['subheadings'])
        if sub not in sub_ix: sub_ix[sub] = len(subs); subs.append(sub)
        words = normalise(r['sermon'] + ' ' + sub + ' ' + r['text']).split()
        tf = Counter(words)
        tf_docs.append(tf)
        df.update(tf.keys())
        loc = r['link'].split('#', 1)[1]          # p<page>~<locator>
        table['vol'].append(r['vol']); table['p0'].append(r['pages'][0]); table['p1'].append(r['pages'][-1])
        table['sermon'].append(s_ix[key]); table['sub'].append(sub_ix[sub]); table['len'].append(len(words))
        table['loc'].append(loc)
    n = len(passages)
    dropped = sorted(w for w, c in df.items() if c > DROP_DF * n or w in STOP)
    drop = set(dropped)
    post = [defaultdict(list) for _ in range(P_SHARDS)]
    last = {}
    for i, tf in enumerate(tf_docs):
        for w, c in tf.items():
            if w in drop: continue
            lst = post[shard(w, P_SHARDS)][w]
            lst += [i - last.get(w, 0), c]; last[w] = i
    for k, d in enumerate(post): dump(os.path.join(out, 'p', f'{k:03d}.json'), d)

    # ---- passages per page, to turn head references into passages
    by_page = defaultdict(list)
    for i, r in enumerate(passages):
        for p in r['pages']: by_page[(r['vol'], p)].append(i)

    # ---- heads: list C and head table
    heads.sort(key=lambda h: (SECTION_ORDER.index(h['section']) if h['section'] in SECTION_ORDER else 99,
                              h['head'], h['sub']))
    hpost = [defaultdict(list) for _ in range(H_SHARDS)]
    hlast, hlens, rows = {}, [], []
    for j, h in enumerate(heads):
        words = h['norm'].split()
        hlens.append(len(words))
        for w in dict.fromkeys(words):
            hpost[shard(w, H_SHARDS)][w].append(j - hlast.get(w, 0)); hlast[w] = j
        docs = {}
        for ref in h['refs']:
            for i in by_page.get((ref['vol'], ref['page']), ()):
                d = DEPTH[ref['depth']]
                if i not in docs or d < docs[i]: docs[i] = d
        rows.append([h['section'], h['head'], h['sub'], len(words),
                     [i * 3 + d for i, d in sorted(docs.items(), key=lambda x: (x[1], x[0]))]])
    for k, d in enumerate(hpost): dump(os.path.join(out, 'h', f'{k:02d}.json'), d)
    for b in range(0, len(rows), HEAD_BLOCK):
        dump(os.path.join(out, 'hd', f'{b // HEAD_BLOCK:03d}.json'), rows[b:b + HEAD_BLOCK])

    # ---- ayat
    ay = defaultdict(list)
    for i, r in enumerate(passages):
        for ref in r['ayat']:
            for a in ayah_expand(ref):
                if not ay[a] or ay[a][-1] != i: ay[a].append(i)
    dump(os.path.join(out, 'ay.json'), ay)

    # ---- texts, in blocks of TEXT_BLOCK passages
    for b in range(0, n, TEXT_BLOCK):
        dump(os.path.join(out, 't', f'{b // TEXT_BLOCK:03d}.json'),
             [[r['text'], [[t['type'], t['head'], t['sub'], DEPTH[t['depth']]] for t in r['terms']]]
              for r in passages[b:b + TEXT_BLOCK]])

    # ---- surah names (for "البقرہ ۱۸۳")
    from arabic import SURAH_NO
    surahs = {}
    for name, no in SURAH_NO.items():
        k = normalise(name)
        if k: surahs[k] = no
        if k.startswith('ال') and len(k) > 3: surahs.setdefault(k[2:], no)

    meta = {
        'n': n, 'avgdl': sum(table['len']) / n, 'h_n': len(heads), 'h_avgdl': sum(hlens) / len(hlens),
        'p_shards': P_SHARDS, 'h_shards': H_SHARDS, 'head_block': HEAD_BLOCK, 'text_block': TEXT_BLOCK,
        'hlen': [ln * 2 + (1 if h['sub'] else 0) for ln, h in zip(hlens, heads)],   # words*2 + has sub-entry
        'vols': {str(v): {'title': i['title'], 'first': i['first'], 'count': i['count']} for v, i in sorted(vols.items())},
        'sermons': sermons, 'subs': subs, 'docs': table, 'dropped': dropped, 'surahs': surahs,
    }
    dump(os.path.join(out, 'meta.json'), meta)
    total = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(out) for f in fs)
    print(f'{n} passages, {len(heads)} heads, {len(df) - len(drop)} words indexed ({len(drop)} left out), '
          f'{total / 1e6:.1f} MB in {out}')


if __name__ == '__main__':
    main(sys.argv[1:])
