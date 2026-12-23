"""Compare the ayat of a volume with the scan itself, to find misprints that the transcription did not report.

    python3 -I tools/scan_ayat.py ocr "<vol dir>" <volume.pdf> <work dir>      (slow; can be stopped and resumed)
    python3 -I tools/scan_ayat.py compare "<vol dir>" <work dir>

Needs pdfimages and tesseract (apt-get install tesseract-ocr tesseract-ocr-ara) and, for a second opinion, the
"best" Arabic model: <work dir>/../tess/ara.traineddata from github.com/tesseract-ocr/tessdata_best, with a copy of
the `configs` folder of the installed tessdata beside it.

mark_arabic.py compares the transcription with the Qur'an, so a misprint that was silently typed right while
transcribing is never reported. Here every page with an ayah mark is read by OCR several times (two models, two
sizes). A word of the ayah counts as printed right when any reading has it, allowing the spellings the book uses
(alif for the small alif, ة for ت, hamza seats). What is left is listed and shown on <work dir>/review/sheet*.png,
numbered as in the list, to be read by eye: OCR makes mistakes of its own, so a line is a question, not a finding.
"""
import csv
import difflib
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:          # only the OCR and the review sheets need it, not tools/review_reports.py
    Image = ImageDraw = ImageFont = None

MARK = re.compile(r'﴿([^|﴾]*)\|([^﴾]*)﴾')
PASSES = tuple(os.environ.get('SCAN_PASSES', 'f2 b2 f3 b3').split())   # f/b: installed ("fast") or "best" model; 2/3: enlargement
SIGNS = '\u0610-\u061a\u064b-\u065f\u06d6-\u06dc\u06df-\u06ed\u08d3-\u08ff\u0640\u200b-\u200f\ufeff'
HAMZA = '\ue000'
SAME = str.maketrans('كيىےئٮؤهھةۃآأإٱںڪ', 'کیییییوہہہہااااںک'.replace('ں', 'ن'))


def plain(text):
    return re.sub(f'[{SIGNS}\u0670]', '', text)


def seen_letters(word):
    """An OCR word reduced to letters."""
    return re.sub('[^\u0621-\u063a\u0641-\u064a\u0671-\u06d3]', '', re.sub(f'[{SIGNS}\u0670]', '', word)).translate(SAME)


def tokens(word):
    """A word of the mushaf as [(letter, pattern of what a printed book may have for it)]."""
    word = re.sub('[ئؤٴ]|[ٮىیي][\u064b-\u0653\u06d6-\u06ed]*[\u0654\u0655]|\u0640[\u064b-\u0653]*[\u0654\u0655]|ء', HAMZA, word)
    word = re.sub('[\u0654\u0655]', HAMZA, word)
    word = re.sub('([ٮىیيو])[\u064b-\u0652]*\u0670', lambda m: '\ue002' if m[1] == 'و' else '\ue001', word)
    word = re.sub('\u0670[\u06d6-\u06ed]*ٮ', '\ue001', word)
    word = re.sub(f'[{SIGNS}۝ ]', '', word)
    out = []
    for i, c in enumerate(word):
        last = i == len(word.rstrip('\u0670')) - 1
        if c == HAMZA:
            out.append(('', '[ءیو]?'))
        elif c == '\u0670':
            out.append(('', 'ا?'))
        elif c == '\ue001':
            out.append(('', '[یا]*'))
        elif c == '\ue002':
            out.append(('', '[وا]*'))
        elif c == 'ا':
            out.append(('', 'ا'))
        else:
            t = c.translate(SAME)
            if c == 'ة' or (c == 'ت' and last):
                out.append((t, '[ہت]'))
            elif t in 'یل':
                out.append((t, t + '+'))
            else:
                out.append((t, {'م': '[مہ]', 'ن': '[ند]'}.get(t, re.escape(t))))
    return [(a, b) for a, b in out if a or b]


def marks(vdir):
    """{(pdf page, printed page): [(ref, text)]}, index terms left out."""
    out = {}
    for path in sorted((vdir / 'page-notes').glob('*.txt')):
        page, terms = None, False
        for line in path.read_text(encoding='utf-8').splitlines():
            head = re.match(r'=== (\d+)(?: \| (\S+))?', line)
            if head:
                page, terms = (int(head[1]), head[2] or '?'), False
                continue
            if line.startswith('#'):
                terms = line.startswith('## terms')
            if not terms and page:
                for m in MARK.finditer(line):
                    out.setdefault(page, []).append((m[1], m[2]))
    return out


def page_image(pdf, work, page):
    png = work / f'{page:04d}.png'
    if not png.exists():
        stem = work / f'raw{page:04d}'
        subprocess.run(['pdfimages', '-png', '-f', str(page), '-l', str(page), str(pdf), str(stem)], check=True)
        raws = sorted(work.glob(f'raw{page:04d}-*.png'))
        image = max((Image.open(p).convert('L') for p in raws), key=lambda im: im.size[0] * im.size[1])
        image.resize((image.width * 2, image.height * 2), Image.LANCZOS).save(png)
        for p in raws:
            p.unlink()
    return png


def ocr_page(pdf, work, page):
    best = work.parent / 'tess'
    env = {**os.environ, 'OMP_THREAD_LIMIT': '1'}
    png = page_image(pdf, work, page)
    big = work / f'{page:04d}.x3.png'
    for name in PASSES:
        if (work / f'{page:04d}.{name}.tsv').exists() or (name[0] == 'b' and not best.exists()):
            continue
        if name[1] == '3' and not big.exists():
            im = Image.open(png)
            im.resize((im.width * 3 // 2, im.height * 3 // 2), Image.BICUBIC).save(big)
        model = ['--tessdata-dir', str(best)] if name[0] == 'b' else []
        part = work / f'{page:04d}.{name}.part'
        subprocess.run(['tesseract', str(big if name[1] == '3' else png), str(part), *model, '-l', 'ara', '--psm', '6', 'tsv'],
                       check=True, stderr=subprocess.DEVNULL, env=env)
        Path(f'{part}.tsv').rename(work / f'{page:04d}.{name}.tsv')
    big.unlink(missing_ok=True)


def readings(work, page):
    """[(letters of the page, index of the word each letter belongs to, boxes at 2x)] for every OCR pass."""
    out = []
    for name in PASSES:
        path = work / f'{page:04d}.{name}.tsv'
        if not path.exists():
            continue
        scale = 1 if name[1] == '2' else 2 / 3
        letters, owner, boxes = '', [], []
        with open(path, encoding='utf-8', newline='') as f:
            for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE):
                word = seen_letters(r['text'] or '') if r['level'] == '5' else ''
                if word:
                    x, y, w, h = (int(int(r[k]) * scale) for k in ('left', 'top', 'width', 'height'))
                    letters += word
                    owner += [len(boxes)] * len(word)
                    boxes.append((x, y, x + w, y + h))
        out.append((letters, owner, boxes))
    return out


def bare(letters):
    """Letters without alif and hamza, and where each stood."""
    keep = [i for i, c in enumerate(letters) if c not in 'اء']
    return ''.join(letters[i] for i in keep), keep


def places(q, flat, count):
    """Best places of q in flat, best first, not overlapping."""
    n, scored = len(q), []
    floor = 0.45
    for s in range(0, max(1, len(flat) - n + 1)):
        sm = difflib.SequenceMatcher(None, q, flat[s:s + n], autojunk=False)
        if sm.real_quick_ratio() > floor and sm.quick_ratio() > floor:
            r = sm.ratio()
            if r > floor:
                scored.append((-r, s))
    scored.sort()
    out = []
    for r, s in scored:
        if all(abs(s - o) >= max(2, n // 2) for _, o in out):
            out.append((-r, s))
            if len(out) == count:
                break
    return out


def check(quote, reads, nth, total):
    """What the readings do not confirm: (words not seen, extra letters seen, box, score)."""
    words = [w for w in quote.split() if any(a for a, _ in tokens(w))]
    toks = [tokens(w) for w in words]
    q = ''.join(a for t in toks for a, _ in t)
    whole = ''.join(b for t in toks for _, b in t)
    seen = [False] * len(words)
    without = 0             # readings that have the first word but not its opening و or ف
    said = {}               # what the readings have where a word was expected
    between, box, score = {}, None, 0          # letters read between two words, unless one reading has none
    for letters, owner, boxes in reads:
        starts = {i for i in range(len(letters)) if i == 0 or owner[i] != owner[i - 1]}
        loose = words[0][0] not in 'وفبل'       # a first و must begin a word, or it may end the Urdu word before it
        hits = [m for m in re.finditer(f'(?={whole})', letters) if loose or m.start() in starts]
        if len(hits) >= total:
            return [], '', None, 1.0
        flat, keep = bare(letters)
        found = sorted(places(q, flat, total), key=lambda p: p[1])
        if len(found) <= nth:
            continue
        r, s = found[nth]
        lo, hi = max(0, s - 3), min(len(flat), s + len(q) + 3)
        spot = {}
        for tag, a, b, c, d in difflib.SequenceMatcher(None, q, flat[lo:hi], autojunk=False).get_opcodes():
            for k in range(a, b):
                spot[k] = lo + min(d, c + (k - a) if tag == 'equal' else c)
        if r > score:
            ids = sorted({owner[keep[i]] for i in range(max(0, s), min(len(flat), s + len(q)))})
            bs = [boxes[i] for i in ids]
            box = (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))
            score = r
        at, ends = 0, []
        for i, t in enumerate(toks):
            n = sum(1 for a, _ in t if a)
            a, b = spot.get(at, hi), spot.get(at + n - 1, hi)
            at += n
            a = keep[max(0, min(a, len(keep) - 1))]
            b = keep[max(0, min(b, len(keep) - 1))]
            zone = letters[max(0, a - 3):b + 5]
            m = next((m for m in re.finditer(''.join(p for _, p in t), zone)
                      if i or loose or max(0, a - 3) + m.start() in starts), None)
            said.setdefault(i, []).append(letters[max(0, a - 1):b + 2])
            if not i and not m and words[0][0] in 'وف' and any(
                    max(0, a - 3) + x.start() in starts for x in re.finditer(''.join(p for _, p in t[1:]), zone)):
                without += 1
            ends.append((max(0, a - 3) + m.start(), max(0, a - 3) + m.end()) if m else None)
            seen[i] = seen[i] or bool(m)
        for i, (x, y) in enumerate(zip(ends, ends[1:])):
            if x and y:
                gap = letters[x[1]:y[0]]
                between[i] = '' if len(gap) < 2 else between.get(i, gap)
    missing = [plain(w) for w, ok in zip(words, seen) if not ok]
    if missing and missing == [plain(words[0])] and not seen[0]:
        missing = ['opening ' + words[0][0]] if without >= 2 else ['^' + missing[0]]
    elif missing:
        missing = [f'{w} ({" ".join(dict.fromkeys(said.get(i, [])))})'
                   for i, w in ((i, plain(w)) for i, w in enumerate(words) if not seen[i])]
    return missing, ' '.join(f'{plain(words[i])}+{g}' for i, g in sorted(between.items()) if g), box, score


def compare_page(job):
    work, page, quotes = job
    reads = readings(work, page[0])
    out = []
    texts = [' '.join(re.sub(f'[{SIGNS}\u0670۝]', '', t).split()) for _, t in quotes]
    for i, (ref, text) in enumerate(quotes):
        nth = sum(t.count(texts[i]) for t in texts[:i])
        missing, extra, box, score = check(text, reads, nth, sum(t.count(texts[i]) for t in texts))
        if missing or extra:
            nth = sum(q == (ref, text) for q in quotes[:i])
            out.append((page, ref, text, missing, extra, box, score, nth))
    return out


def page_text(vdir, page):
    """The transcription of one page as letters, and where each ayah mark stands in them."""
    letters, spots = '', []
    for path in sorted((vdir / 'page-notes').glob('*.txt')):
        here = terms = False
        for line in path.read_text(encoding='utf-8').splitlines():
            head = re.match(r'=== (\d+)', line)
            if head:
                here, terms = int(head[1]) == page, False
            elif here:
                if line.startswith('#'):
                    terms = line.startswith('## terms')
                if terms:
                    continue
                at = 0
                for m in MARK.finditer(line):
                    letters += seen_letters(line[at:m.start()])
                    start = len(letters)
                    letters += seen_letters(m[2])
                    spots.append((m[1], m[2], start, len(letters)))
                    at = m.end()
                letters += seen_letters(line[at:])
        if letters:
            break
    return letters, spots


def by_context(job):
    """Boxes of badly read quotations of a page, from the Urdu words around them (Urdu OCR model)."""
    vdir, work, page, wanted = job
    tsv = work / f'{page:04d}.u2.tsv'
    if not tsv.exists():
        subprocess.run(['tesseract', str(work / f'{page:04d}.png'), str(tsv.with_suffix('')), '-l', 'urd', '--psm', '6',
                        'tsv'], check=True, stderr=subprocess.DEVNULL, env={**os.environ, 'OMP_THREAD_LIMIT': '1'})
    letters, owner, boxes = '', [], []
    with open(tsv, encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE):
            word = seen_letters(r['text'] or '') if r['level'] == '5' else ''
            if word:
                letters += word
                owner += [len(boxes)] * len(word)
                boxes.append((int(r['top']), int(r['top']) + int(r['height'])))
    text, spots = page_text(vdir, page)
    pairs = [(a + k, b + k) for a, b, n in
             difflib.SequenceMatcher(None, text, letters, autojunk=False).get_matching_blocks() if n >= 3 for k in range(n)]
    out, used = [], {}
    for ref, quote, nth in wanted:
        same = [x for x in spots if x[0] == ref and x[1] == quote]
        if not same or not pairs:
            out.append(None)
            continue
        _, _, a, b = same[min(nth, len(same) - 1)]
        before = max((p for p in pairs if p[0] <= a), default=pairs[0])
        after = min((p for p in pairs if p[0] >= b), default=pairs[-1])
        y0, y1 = boxes[owner[before[1]]][0], boxes[owner[after[1]]][1]
        out.append((0, min(y0, y1 - 40), 0, max(y1, y0 + 40)))
    return out


def sheets(items, work, height=1560, scale=0.6):
    """The scanned lines stacked on sheets, each with its number in the list."""
    out = work / 'review'
    out.mkdir(exist_ok=True)
    for old in out.glob('*.png'):
        old.unlink()
    font = ImageFont.load_default(size=20)
    sheet, used, count = [], 0, 0
    for item in items + [None]:
        strip = None
        if item:
            number, page, box = item
            im = Image.open(work / f'{page:04d}.png')
            strip = im.crop((70, max(0, box[1] - 8), im.width - 25, min(im.height, box[3] + 8)))
            strip = strip.resize((int(strip.width * scale), int(strip.height * scale)), Image.LANCZOS)
        if sheet and (item is None or used + strip.height + 3 > height):
            canvas = Image.new('L', (max(s.width for _, s in sheet) + 44, used), 255)
            draw, y = ImageDraw.Draw(canvas), 0
            for number, s in sheet:
                canvas.paste(s, (44, y))
                draw.text((1, y + 4), str(number), fill=0, font=font)
                y += s.height + 3
                draw.line([(0, y - 2), (canvas.width, y - 2)], fill=0, width=1)
            count += 1
            canvas.save(out / f'sheet{count:02d}.png')
            sheet, used = [], 0
        if item:
            sheet.append((item[0], strip))
            used += strip.height + 3
    return count


def main():
    if sys.argv[1] == 'ocr':
        vdir, pdf, work = map(Path, sys.argv[2:5])
        work.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            list(pool.map(lambda p: ocr_page(pdf, work, p[0]), marks(vdir)))
        return
    vdir, work = map(Path, sys.argv[2:4])
    found = marks(vdir)
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        rows = [r for part in pool.map(compare_page, [(work, p, q) for p, q in found.items()]) for r in part]
    weak = {}
    for i, r in enumerate(rows):
        if r[6] < 0.8 or not r[5]:
            weak.setdefault(r[0][0], []).append(i)
    jobs = [(vdir, work, p, [(rows[i][1], rows[i][2], rows[i][7]) for i in ids]) for p, ids in weak.items()]
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        for ids, boxes in zip(weak.values(), pool.map(by_context, jobs)):
            for i, box in zip(ids, boxes):
                if box:
                    rows[i] = (*rows[i][:5], box, *rows[i][6:])
    listed, show = [], []
    for n, (page, ref, text, missing, extra, box, score, _) in enumerate(rows, 1):
        text = plain(text)
        words = text.split()
        if len(words) > 14 and missing:
            text = f'({len(words)} words)'
        print(f'{n}. {page[0]}|p{page[1]} {ref} [{score:.2f}] {text} >> {" / ".join(missing)}{" EXTRA " + extra if extra else ""}')
        listed.append({'n': n, 'pdf': page[0], 'printed': page[1], 'ref': ref, 'missing': missing, 'box': box, 'text': text})
        if box and not (missing and missing[0].startswith('opening') and not extra):
            show.append((n, page[0], box))
    (work / 'list.json').write_text(json.dumps(listed, ensure_ascii=False), encoding='utf-8')
    print(f'\n{sum(map(len, found.values()))} ayah marks on {len(found)} pages; {len(rows)} to look at, '
          f'{sheets(show, work)} sheets, {sum(not r[5] for r in rows)} not found on the page')


if __name__ == '__main__':
    main()
