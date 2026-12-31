"""RAG Phase 2: bge-m3 vectors for passages and index heads (RAG_PLAN.md §5.3, §9 Phase 2).

    python3 -I rag/embed.py                 shows what a run would embed; loads no model, writes nothing
    python3 -I rag/embed.py --run           embeds what is missing and writes the vectors
        [--data rag/data] [--minutes N]     --minutes: stop cleanly after N minutes; the next --run goes on

Embedding never starts without --run. Files in <data>/vectors/ (not committed):
    cache/<model>/NNNNN.npz   finished vectors with the hash of the text each was made from. Only texts whose hash
                              is not there are embedded, so an interrupted run or a changed page costs little.
    passages.npy, heads.npy   int8 vectors in the order of passages.jsonl / the distinct head texts
    manifest.json             model, text versions (hash over all inputs), counts

A passage is embedded as `sermon | sub-heading | text`, a head as `head > sub`. Each int8 vector is scaled by its
own largest value; cosine does not depend on that scale. bge-m3 needs no instruction before a query (model card:
https://huggingface.co/BAAI/bge-m3).
"""
import os, sys, json, glob, time, hashlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL, DIM = 'BAAI/bge-m3', 1024
MAX_TOKENS = 1024       # a passage has at most about 480 words; longer input would be cut
BATCH, PART = 16, 512   # texts per model call; texts per cache file


def passage_input(p):
    return ' | '.join(x for x in (p['sermon'], p['subheading'], p['text']) if x)


def head_input(h):
    return h['head'] + (' > ' + h['sub'] if h['sub'] else '')


def text_hash(s):
    return hashlib.md5(s.encode('utf-8')).hexdigest()


def version(texts):
    """One hash over all inputs in order: the text version a set of vectors belongs to."""
    return hashlib.md5('\n'.join(map(text_hash, texts)).encode()).hexdigest()


def inputs(passages, heads):
    """(passage texts, distinct head texts, for each head the number of its text)."""
    ix, texts, of = {}, [], []
    for h in heads:
        t = head_input(h)
        if t not in ix: ix[t] = len(texts); texts.append(t)
        of.append(ix[t])
    return [passage_input(p) for p in passages], texts, np.array(of, dtype=np.int64)


def quantise(v):
    v = np.asarray(v, np.float32)
    return np.rint(v / np.maximum(np.abs(v).max(1, keepdims=True), 1e-12) * 127).astype(np.int8)


def scorer(q8):
    """function(query vector) -> cosine with every row of an int8 matrix."""
    norms = np.empty(len(q8), np.float32)
    for s in range(0, len(q8), 8192): norms[s:s + 8192] = np.linalg.norm(q8[s:s + 8192].astype(np.float32), axis=1)
    norms = np.maximum(norms, 1e-9)

    def score(qv):
        qv = np.asarray(qv, np.float32); qv = qv / max(float(np.linalg.norm(qv)), 1e-9)
        out = np.empty(len(q8), np.float32)
        for s in range(0, len(q8), 8192): out[s:s + 8192] = q8[s:s + 8192].astype(np.float32) @ qv
        return out / norms
    return score


def bge_encoder(model=MODEL, batch=BATCH):
    """function(texts) -> unit vectors. Downloads the model at first use."""
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(model)
    m.max_seq_length = MAX_TOKENS
    return lambda texts: m.encode(list(texts), batch_size=batch, normalize_embeddings=True, show_progress_bar=False)


def query_encoder(manifest):
    enc = None
    def f(texts):
        nonlocal enc
        if enc is None: enc = bge_encoder(manifest['model'])
        return enc(texts)
    return f


class Cache:
    def __init__(self, vdir, model):
        self.dir = os.path.join(vdir, 'cache', model.replace('/', '--'))
        self.vec = {}
        for f in sorted(glob.glob(os.path.join(self.dir, '*.npz'))):
            z = np.load(f)
            self.vec.update(zip(z['hash'].tolist(), z['vec']))

    def add(self, hashes, vecs):
        os.makedirs(self.dir, exist_ok=True)
        n = len(glob.glob(os.path.join(self.dir, '*.npz')))
        path = os.path.join(self.dir, f'{n:05d}.npz')
        with open(path + '.tmp', 'wb') as f: np.savez(f, hash=np.array(hashes), vec=vecs)
        os.replace(path + '.tmp', path)            # a stopped run never leaves half a file
        self.vec.update(zip(hashes, vecs))


def run(data, passages, heads, encode, model=MODEL, minutes=None, log=print):
    """Embed the missing texts and, when none is missing, write the matrices. Returns True when complete."""
    vdir = os.path.join(data, 'vectors')
    ptexts, htexts, _ = inputs(passages, heads)
    cache = Cache(vdir, model)
    todo = {h: t for t in ptexts + htexts if (h := text_hash(t)) not in cache.vec}
    items, t0 = list(todo.items()), time.time()
    for s in range(0, len(items), PART):
        if minutes and s and (time.time() - t0) / 60 >= minutes:
            log(f'stopped after {minutes} minutes: {len(items) - s} texts left; run again to go on')
            return False
        part = sorted(items[s:s + PART], key=lambda x: len(x[1]))       # similar lengths together: less padding
        cache.add([h for h, _ in part], quantise(encode([t for _, t in part])))
        log(f'{min(s + PART, len(items))}/{len(items)} texts, {time.time() - t0:.0f}s')
    for name, texts in (('passages', ptexts), ('heads', htexts)):
        np.save(os.path.join(vdir, name + '.npy'), np.stack([cache.vec[text_hash(t)] for t in texts]))
    manifest = {'model': model, 'dim': int(next(iter(cache.vec.values())).shape[0]), 'max_tokens': MAX_TOKENS,
                'passages': len(ptexts), 'heads': len(htexts), 'passages_version': version(ptexts),
                'heads_version': version(htexts)}
    with open(os.path.join(vdir, 'manifest.json'), 'w') as f: json.dump(manifest, f, indent=1)
    return True


def load(data, passages, heads):
    """{'passages': scorer, 'heads': scorer, 'manifest'} or None without vectors. Vectors made from another
    version of the text are refused: their rows would point at the wrong passages."""
    vdir = os.path.join(data, 'vectors')
    mf = os.path.join(vdir, 'manifest.json')
    if not os.path.exists(mf): return None
    with open(mf) as f: m = json.load(f)
    ptexts, htexts, of = inputs(passages, heads)
    if (m['passages_version'], m['heads_version']) != (version(ptexts), version(htexts)):
        raise SystemExit('rag/data/vectors were made from another version of the text: run `rag/embed.py --run`, '
                         'or move the vectors folder away to search without them.')
    hs = scorer(np.load(os.path.join(vdir, 'heads.npy')))
    return {'manifest': m, 'passages': scorer(np.load(os.path.join(vdir, 'passages.npy'))),
            'heads': lambda qv: hs(qv)[of]}


def main(argv):
    import argparse
    from retrieve import load_jsonl
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=os.path.join(HERE, 'data')); ap.add_argument('--run', action='store_true')
    ap.add_argument('--minutes', type=float)
    a = ap.parse_args(argv)
    P, H = (load_jsonl(os.path.join(a.data, f + '.jsonl')) for f in ('passages', 'heads'))
    ptexts, htexts, _ = inputs(P, H)
    have = Cache(os.path.join(a.data, 'vectors'), MODEL).vec
    texts = ptexts + htexts
    miss = {text_hash(t): t for t in texts if text_hash(t) not in have}
    print(f'{len(ptexts)} passages, {len(htexts)} distinct index entries; {len(miss)} distinct texts to embed '
          f'({sum(len(t.split()) for t in miss.values())} words); '
          f'vectors will take {len(texts) * DIM / 1e6:.0f} MB')
    if not a.run:
        print('Nothing was embedded. Add --run to start.')
        return 0
    return 0 if run(a.data, P, H, bge_encoder(), minutes=a.minutes) else 3


if __name__ == '__main__':
    sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'tools')]
    sys.exit(main(sys.argv[1:]))
