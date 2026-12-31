"""RAG Phase 2: how often search finds the right page (RAG_PLAN.md §8). Needs no answer model.

    python3 -I rag/evaluate.py --check      do the expected pages still fit the page-notes? (run after text changes)
    python3 -I rag/evaluate.py              scores every list and the fused result; prints Markdown
    python3 -I rag/evaluate.py --tune       looks for better fusion weights; add --write to save them in config.json
        [--data rag/data] [--misses] [--json FILE] [--rerank]

Test sets in rag/eval/ (rag/eval/README.md). Right answers are volume + printed page, never passage ids: ids change
whenever text is corrected or cut differently, pages do not.

    stories    stories and parables of the index, reworded in Urdu, English and Roman Urdu. Scored WITHOUT list C,
               because the index would only find its own entry (RAG_PLAN.md §8.1).
    names      people and topics in other words; right pages come from the index (topics: its heading/main pages)
    ayat       references in three spellings; right pages come from the index's ayat section
    questions  readers' questions with the pages that answer them; `none` = the books do not answer it

hit@5: share of queries with a right page among the first 5 passages (the plan's "Recall@5", for queries where any
one of the pages will do). MRR: mean of 1/rank of the first right passage. P@10 (topics): share of right passages
among the first 10.
"""
import os, sys, csv, json, itertools, hashlib
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'tools')]
import retrieve
from retrieve import Retriever, SURAH_EN

EVAL = os.path.join(HERE, 'eval')
LANGS = ('ur', 'en', 'roman')
AYAT_N = 60
GATE = {'stories': 0.9, 'ayat': 0.9, 'questions': 0.8}      # RAG_PLAN.md §8.3


def tsv(name):
    with open(os.path.join(EVAL, name + '.tsv'), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, restval=''))


def pages(s):
    return set() if s.strip() == 'none' else {tuple(map(int, x.split(':'))) for x in s.split()}


def head_rows(heads):
    return {(h['section'], h['head']): h for h in heads if not h['sub']}


def refs(h, strong=False):
    r = [x for x in h['refs'] if x['depth'] != 'mention'] if strong else []
    return {(x['vol'], x['page']) for x in (r or h['refs'])}


def cases(heads):
    """[{'set', 'lang', 'id', 'q', 'pages', 'use'}]; `use`: the lists that may be fused for it."""
    H, out = head_rows(heads), []
    def add(set_, lang, id_, q, pg, use='ABC'):
        out.append({'set': set_, 'lang': lang, 'id': id_, 'q': q, 'pages': pg, 'use': use})
    for r in tsv('stories'):
        h = H.get((r['section'], r['head']))
        for l in LANGS: add('stories', l, r['id'], r[l], pages(r['pages']) | (refs(h) if h else set()), 'AB')
    for r in tsv('names'):
        h = H.get((r['section'], r['head']))
        if not h: continue
        for l in LANGS: add(r['section'], l, r['id'], r[l], refs(h, strong=r['section'] == 'topics'))
    # ayat: single-ayah index heads, a fixed sample spread by hash
    from build_site import ayah_refs
    from khutbat_data import ud
    from arabic import SURAHS
    A = defaultdict(set)
    for (sec, head), h in H.items():
        rs = ayah_refs(head) if sec == 'ayat' else []
        if len(rs) == 1 and len(rs[0][1]) == 1: A[rs[0][0], min(rs[0][1])] |= refs(h)
    pick = sorted(A, key=lambda k: hashlib.md5(f'{k}'.encode()).hexdigest())[:AYAT_N]
    for s, a in pick:
        for l, q in (('digits', f'{s}:{a}'), ('ur', f'{SURAHS[s - 1].replace("_", " ")} {ud(a)}'),
                     ('en', f'Surah {SURAH_EN[s - 1].title()} verse {a}')):
            add('ayat', l, f'{s}:{a}', q, A[s, a])
    for r in tsv('questions'):
        add('questions', r['lang'], r['id'], r['question'], pages(r['pages']))
        if r['urdu']: add('questions', 'roman, by hand', r['id'], r['urdu'], pages(r['pages']))
    return out


def check(heads, passages):
    """Problems a text correction can cause: a head reworded or moved, an expected page without text."""
    H, bad = head_rows(heads), []
    have = {(p['vol'], pg) for p in passages for pg in p['pages']}
    for f in ('stories', 'names'):
        for r in tsv(f):
            h = H.get((r['section'], r['head']))
            if not h: bad.append(f'{f} {r["id"]}: index entry not found any more: {r["head"]}')
            elif f == 'stories' and refs(h) != pages(r['pages']):
                bad.append(f'{f} {r["id"]}: index pages are now {sorted(refs(h))}, the file has {r["pages"]}')
    for f in ('stories', 'questions'):
        for r in tsv(f):
            for pg in sorted(pages(r['pages']) - have): bad.append(f'{f} {r["id"]}: page {pg[0]}:{pg[1]} has no text')
    return bad


def rank_of(R, ranked, pg):
    for r, i in enumerate(ranked):
        if any((R.passages[i]['vol'], p) in pg for p in R.passages[i]['pages']): return r + 1
    return 0


def measure(ranks):
    n = len(ranks)
    return {'n': n, 'hit5': sum(0 < r <= 5 for r in ranks) / n, 'mrr': sum(1 / r for r in ranks if r) / n}


def collect(R, cs, rerank=False):
    """Lists of every case once; scoring and tuning reuse them."""
    for c in cs:
        c['route'], c['routed'] = R.route(c['q'])
        c['lists'], c['depth'], c['cat'], c['words'] = ({}, {}, None, []) if c['route'] else R.lists(c['q'])
        if rerank and not c['route']:
            c['reranked'] = R.search(c['q'], use=c['use'], rerank=True).ranked
    return cs


def fused(R, c, cfg=None, use=None):
    if c['route']: return c['routed']
    if 'reranked' in c and use is None and cfg is None: return c['reranked']
    use = use or c['use']
    ls = {k: v for k, v in c['lists'].items() if k in use}
    return R.fuse(ls, c['depth'] if 'C' in use else None, c['cat'], cfg)


def report(R, cs, misses=False):
    groups = defaultdict(list)
    for c in cs:
        if c['pages']: groups[c['set'], c['lang']].append(c)
    names = ['A', 'B', 'C'] if R.vec else ['A', 'C']
    rows, out = [], []
    out.append('| Set | Language | Queries | ' + ' | '.join(f'{n} hit@5' for n in names) +
               ' | Fused hit@5 | Fused MRR | P@10 |')
    out.append('|---|---|--:|' + '--:|' * (len(names) + 3))
    for (s, l), g in groups.items():
        m = measure([rank_of(R, fused(R, c), c['pages']) for c in g])
        single = {n: (measure([rank_of(R, c['lists'].get(n, []), c['pages']) for c in g])['hit5']
                      if n in g[0]['use'] and not all(c['route'] for c in g) else None) for n in names}
        p10 = None
        if s == 'topics':
            p10 = sum(rank_of(R, [i], c['pages']) > 0 for c in g for i in fused(R, c)[:10]) / (10 * len(g))
        rows.append({'set': s, 'lang': l, **m, 'lists': single, 'p10': p10})
        f = lambda x: '–' if x is None else f'{x:.2f}'
        out.append(f'| {s} | {l} | {m["n"]} | ' + ' | '.join(f(single[n]) for n in names) +
                   f' | {m["hit5"]:.2f} | {m["mrr"]:.2f} | {f(p10)} |')
    out.append('')
    for s, need in GATE.items():        # over all languages; hand transliterations are a comparison, not readers' input
        g = [c for c in cs if c['set'] == s and c['pages'] and c['lang'] != 'roman, by hand']
        v = measure([rank_of(R, fused(R, c), c['pages']) for c in g])['hit5']
        out.append(f'- Launch gate, {s}: hit@5 {v:.2f}, needed {need:.2f}: {"met" if v >= need else "NOT met"}')
    if misses:
        out += ['', 'Not in the first 5:', '']
        for c in cs:
            r = rank_of(R, fused(R, c), c['pages']) if c['pages'] else 1
            if not 0 < r <= 5:
                out.append(f'- {c["set"]} {c["id"]} {c["lang"]} (rank {r or "–"}): {c["q"]} → {" ".join(c["words"])}')
    return out, rows


def in_dev(c):
    """Half of the items, all languages of one item on the same side."""
    return int(hashlib.md5((c['set'] + c['id']).encode()).hexdigest(), 16) % 2 == 0


def objective(R, cs, cfg):
    """Mean MRR over (set, language) groups, so a large set does not outweigh a small one."""
    g = defaultdict(list)
    for c in cs: g[c['set'], c['lang']].append(rank_of(R, fused(R, c, cfg)[:50], c['pages']))
    return sum(measure(r)['mrr'] for r in g.values()) / len(g)


def tune(R, cs):
    cs = [c for c in cs if c['pages'] and not c['route'] and c['lang'] != 'roman, by hand']
    dev, test = [c for c in cs if in_dev(c)], [c for c in cs if not in_dev(c)]
    W = (0.5, 1.0, 2.0)
    grid = [dict(wA=1.0, wB=b, wC=c, rrf_k=k, depth_bonus=d, type_bonus=t)
            for b, c, k, d, t in itertools.product(W if R.vec else (1.0,), (0.25,) + W, (20, 60), (0, 0.0002, 0.001),
                                                   (0, 0.002))]
    best = max(grid, key=lambda g: objective(R, dev, g))
    base = dict(retrieve.DEFAULTS)
    print(f'{len(grid)} settings tried on {len(dev)} queries; checked on {len(test)} others')
    for name, g in (('starting values', base), ('best on the first half', best)):
        print(f'{name}: MRR {objective(R, dev, g):.3f} on the first half, {objective(R, test, g):.3f} on the other   {g}')
    return best, objective(R, test, best) > objective(R, test, base)


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=os.path.join(HERE, 'data')); ap.add_argument('--json')
    for f in ('check', 'tune', 'write', 'misses', 'rerank'): ap.add_argument('--' + f, action='store_true')
    a = ap.parse_args(argv)
    if a.check:
        P, H = (retrieve.load_jsonl(os.path.join(a.data, f + '.jsonl')) for f in ('passages', 'heads'))
        bad = check(H, P)
        print('\n'.join(bad) or 'All expected pages fit the current data.')
        return 1 if bad else 0
    R = Retriever(a.data)
    cs = collect(R, cases(R.heads), a.rerank)
    if a.tune:
        cfg, better = tune(R, cs)
        if a.write and not R.vec: print('Not saved: tune again once there are vectors (list B is missing).')
        elif a.write and not better: print('Not saved: no better than the starting values on the other half.')
        elif a.write:
            json.dump(cfg, open(retrieve.CONFIG, 'w'), indent=1); print('Saved in', retrieve.CONFIG)
        return 0
    if not R.vec: print('No vectors: list B and the meaning half of list C are missing.\n')
    out, rows = report(R, cs, a.misses)
    print('\n'.join(out))
    if a.json: json.dump(rows, open(a.json, 'w'), indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
