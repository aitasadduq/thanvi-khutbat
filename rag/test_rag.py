"""Tests of the Phase 2 code on a few made-up passages, with a stand-in for the embedding model.

    python3 -I rag/test_rag.py        (no model, no download, no real passage)
"""
import os, sys, json, tempfile, unittest, zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'tools')]
import embed, evaluate
from khutbat_data import normalise
from retrieve import Retriever, ayah_query, page_query
from roman import Roman, is_roman_urdu, may_be_roman_urdu

MEANING = {'patience': 'صبر', 'camel': 'اونٹ'}      # lets the stand-in model "understand" two English words


def fake_encoder(calls=None):
    def f(texts):
        if calls is not None: calls.extend(texts)
        out = np.zeros((len(texts), 64), np.float32)
        for i, t in enumerate(texts):
            for w in normalise(t).split():
                w = MEANING.get(w, w)
                out[i] += np.random.default_rng(zlib.crc32(w.encode())).standard_normal(64)
        return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    return f


def passage(n, page, sermon, text, terms=(), ayat=()):
    return {'id': f'v01-{page:04d}-a', 'vol': 1, 'vol_title': 'ج', 'pages': [page], 'sermon': sermon, 'subheading': '',
            'subheadings': [], 'text': text, 'ayat': list(ayat), 'link': f'v01.html#p{page}',
            'terms': [{'type': t, 'head': h, 'sub': '', 'depth': 'main', 'page': page} for t, h in terms]}


P = [passage(0, 1, 'پہلا وعظ', 'صبر بڑی نعمت ہے اور صبر پر اجر ملتا ہے۔', [('موضوع', 'صبر')], ['2:153']),
     passage(1, 2, 'پہلا وعظ', 'ایک بدو کا اونٹ گم ہو گیا تھا۔', [('حکایت', 'بدو کا اونٹ')]),
     passage(2, 3, 'دوسرا وعظ', 'روزہ رکھنے کا حکم رمضان میں آیا۔', [], ['2:183-184']),
     passage(3, 4, 'دوسرا وعظ', 'زکوٰۃ مال کو پاک کرتی ہے۔')]
H = [{'section': s, 'type': t, 'head': h, 'sub': '', 'refs': [{'vol': 1, 'page': p, 'depth': 'main'}], 'norm': normalise(h)}
     for s, t, h, p in (('topics', 'موضوع', 'صبر', 1), ('stories', 'حکایت', 'بدو کا اونٹ', 2))]


def write(d, passages=P, heads=H):
    for n, rows in (('passages', passages), ('heads', heads)):
        with open(os.path.join(d, n + '.jsonl'), 'w', encoding='utf-8') as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)


class Data(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.d = t.name; write(self.d)

    def run_embed(self, passages=P, encode=None, **k):
        return embed.run(self.d, passages, H, encode or fake_encoder(), log=lambda *_: None, **k)


class Embedding(Data):
    def test_without_run_nothing_is_embedded(self):
        out, sys.stdout = sys.stdout, open(os.devnull, 'w')
        try: embed.main(['--data', self.d])
        finally: sys.stdout.close(); sys.stdout = out
        self.assertFalse(os.path.exists(os.path.join(self.d, 'vectors')))

    def test_only_changed_text_is_embedded_again(self):
        self.assertTrue(self.run_embed())
        calls = []
        self.run_embed(encode=fake_encoder(calls)); self.assertEqual(calls, [])
        q = [dict(p) for p in P]; q[3]['text'] = 'زکوٰۃ فرض ہے۔'
        self.run_embed(q, fake_encoder(calls))
        self.assertEqual(calls, [embed.passage_input(q[3])])

    def test_stopped_run_goes_on(self):
        old, embed.PART = embed.PART, 2
        self.addCleanup(setattr, embed, 'PART', old)
        self.assertFalse(self.run_embed(minutes=1e-9))
        self.assertIsNone(embed.load(self.d, P, H))
        calls = []
        self.assertTrue(self.run_embed(encode=fake_encoder(calls)))
        self.assertEqual(len(calls), 4)         # 6 texts, 2 were done

    def test_vectors_of_other_text_are_refused(self):
        self.run_embed()
        q = [dict(p) for p in P]; q[0]['text'] += ' اور'
        with self.assertRaises(SystemExit): embed.load(self.d, q, H)
        with self.assertRaises(SystemExit): embed.load(self.d, P[::-1], H)

    def test_int8_keeps_cosine(self):
        v = np.random.default_rng(1).standard_normal((50, 1024)).astype(np.float32)
        v /= np.linalg.norm(v, axis=1, keepdims=True)
        q = v[7] + 0.5 * v[8]; q /= np.linalg.norm(q)
        np.testing.assert_allclose(embed.scorer(embed.quantise(v))(q), v @ q, atol=0.005)


class Search(Data):
    def test_words_only(self):
        R = Retriever(self.d, config={})
        self.assertEqual(R.search('صبر').ranked[0], 0)
        self.assertEqual(R.search('patience').ranked, [])
        self.assertNotIn('B', R.search('صبر').lists)

    def test_meaning_reaches_passage_and_head(self):
        self.run_embed()
        R = Retriever(self.d, config={}, encoder=fake_encoder())
        r = R.search('patience')
        self.assertEqual((r.ranked[0], r.lists['B'][0], r.lists['C'][0]), (0, 0, 0))
        self.assertEqual(r.lists['A'], [])

    def test_routes_volume_and_sources(self):
        R = Retriever(self.d, config={})
        self.assertEqual(R.search('2:184')[:2], ('ayah', [2]))
        self.assertEqual(R.search('جلد ۱ صفحہ ۲')[:2], ('page', [1]))
        self.assertEqual(R.search('دوسرا وعظ')[:2], ('sermon', [2, 3]))
        self.assertEqual(R.search('صبر', vol=2).ranked, [])
        self.assertEqual(R.sources([0, 1, 2, 3], 6), [0, 1, 2, 3])
        R.passages = [dict(p, sermon='x') for p in P]
        self.assertEqual(R.sources([3, 0, 1], 6), [3, 0])

    def test_fusion_and_reranker(self):
        R = Retriever(self.d, config={}, reranker=lambda q, texts: [len(t) for t in texts])
        self.assertEqual(R.fuse({'A': [1, 2], 'C': [2, 3]})[0], 2)
        self.assertEqual(R.fuse({'A': [1, 2], 'C': [2, 3]}, cfg={'wC': 0}), [1, 2])
        self.assertEqual(R.fuse({'A': [0, 1]}, category='حکایت', cfg={'type_bonus': 1})[0], 1)
        r = R.search('صبر روزہ', rerank=True).ranked
        self.assertEqual(r, sorted(r, key=lambda i: -len(P[i]['text'])))


class Queries(unittest.TestCase):
    def test_ayah_forms(self):
        for q in ('2:183', '۲:۱۸۳', 'البقرۃ ۱۸۳', 'سورہ البقرہ آیت نمبر ۱۸۳', 'Surah Baqarah verse 183', 'Al-Baqara 183',
                  'surah baqra ayat 183'):
            self.assertEqual(ayah_query(q), '2:183', q)
        self.assertEqual(ayah_query('Ale Imran 102'), '3:102')
        for q in ('جلد ۲ صفحہ ۱۸۳', 'vol 2 p 183', 'صبر', 'room 5 people 3', '200:5', 'why 5'):
            self.assertIsNone(ayah_query(q), q)
        self.assertEqual(page_query('vol 2 p. 16'), (2, 16))

    def test_every_surah_name(self):
        from retrieve import SURAH_EN, surah_from_latin
        self.assertEqual(len(SURAH_EN), 114)
        self.assertEqual([surah_from_latin(n) for n in SURAH_EN], list(range(1, 115)))

    def test_roman(self):
        r = Roman({'توبہ': 50, 'کھانا': 40, 'خیرات': 40, 'پردہ': 30, 'چٹنی': 9})
        for a, b in (('tauba', 'توبہ'), ('khana', 'کھانا'), ('khairat', 'خیرات'), ('parda', 'پردہ'), ('chatni', 'چٹنی'),
                     ('zebra', 'zebra')):
            self.assertEqual(r.word(a), b)
        self.assertTrue(is_roman_urdu('tauba kaise karen aur kab'))
        self.assertFalse(is_roman_urdu('What is patience and who is patient?'))
        self.assertTrue(may_be_roman_urdu('imam ghazali'))
        self.assertFalse(may_be_roman_urdu('love of Allah'))


class Evaluation(unittest.TestCase):
    def test_files_and_measures(self):
        ids = [r['id'] for f in ('stories', 'names', 'questions') for r in evaluate.tsv(f)]
        self.assertEqual(len(ids), len(set(ids)))
        for r in evaluate.tsv('questions'):
            self.assertTrue(r['question'] and r['lang'] in evaluate.LANGS and r['pages'])
            self.assertEqual(bool(r['urdu']), r['lang'] == 'roman', r['id'])
        m = evaluate.measure([1, 0, 6, 2])
        self.assertEqual(m['hit5'], 0.5); self.assertAlmostEqual(m['mrr'], (1 + 1 / 6 + 1 / 2) / 4)

    def test_check_reports_moved_pages(self):
        self.assertTrue(any('not found' in b for b in evaluate.check(H, P)))


if __name__ == '__main__':
    unittest.main()
