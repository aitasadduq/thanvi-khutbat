"""Compare the ayat of a volume with the scan itself, to find misprints that the transcription did not report.

Usage (needs tesseract with the Arabic model: apt-get install tesseract-ocr tesseract-ocr-ara; and pdfimages):
    python3 -I tools/scan_ayat.py "<vol dir>" <volume.pdf> <work dir>

mark_arabic.py compares the transcription with the Qur'an, so a misprint that was typed correctly while
transcribing is never reported. Here every page with an ayah mark is read by OCR and each quotation is looked up in
the OCR text. The list printed (and <work dir>/review/sheet*.png, the enlarged lines with the same numbers) is what has to be looked at by eye:
OCR makes mistakes of its own, so a line here is a question, not a finding.
"""
import csv
import difflib
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arabic import norm  # noqa: E402

MARK = re.compile(r'﴿([^|﴾]*)\|([^﴾]*)﴾')


def key(word):
    """Letters of a word; hamza, its seats and alif (which the scripts write differently) are set aside."""
    word = re.sub('[\u200b-\u200f\ufeff۝]', '', word)
    word = re.sub('[يىیٮو][\u064b-\u065f\u0670\u06d6-\u06ed]*[\u0654\u0655]', '', word)
    return norm(re.sub('[ئؤٴ]', '', word.replace('ں', 'ن').replace('ے', 'ی'))).replace(' ', '')


def marks(vdir):
    """{(pdf page, printed page): [(ref, text)]}, index terms left out."""
    out = {}
    for path in sorted((vdir / 'page-notes').glob('*.txt')):
        page, terms = None, False
        for line in path.read_text(encoding='utf-8').splitlines():
            head = re.match(r'=== (\d+)(?: \| (\d+))?', line)
            if head:
                page, terms = (int(head[1]), int(head[2] or 0)), False
                continue
            if line.startswith('#'):
                terms = line.startswith('## terms')
            if not terms and page:
                for m in MARK.finditer(line):
                    out.setdefault(page, []).append((m[1], m[2]))
    return out


def read_page(pdf, work, page):
    """OCR words of a page: [(word, line id, box)]; kept in the work folder."""
    tsv = work / f'{page:04d}.tsv'
    png = work / f'{page:04d}.png'
    if not tsv.exists():
        stem = work / f'raw{page:04d}'
        subprocess.run(['pdfimages', '-png', '-f', str(page), '-l', str(page), str(pdf), str(stem)], check=True)
        raws = sorted(work.glob(f'raw{page:04d}-*.png'))
        image = max((Image.open(p).convert('L') for p in raws), key=lambda im: im.size[0] * im.size[1])
        image.resize((image.width * 2, image.height * 2), Image.LANCZOS).save(png)
        for p in raws:
            p.unlink()
        subprocess.run(['tesseract', str(png), str(work / f'{page:04d}'), '-l', 'ara', '--psm', '6', 'tsv'], check=True,
                       stderr=subprocess.DEVNULL, env={**os.environ, 'OMP_THREAD_LIMIT': '1'})
    words = []
    with open(tsv, encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE):
            if r['level'] == '5' and r['text'].strip():
                x, y, w, h = (int(r[k]) for k in ('left', 'top', 'width', 'height'))
                words.append((r['text'], (r['block_num'], r['par_num'], r['line_num']), (x, y, x + w, y + h)))
    return words


def compare(words, text):
    """(score, words that differ, box) for the place on the page closest to `text`."""
    want = [w for w in text.split() if key(w)]
    q = ''.join(key(w) for w in want)
    flat, owner = '', []
    for i, (w, _, _) in enumerate(words):
        k = key(w)
        flat += k
        owner += [i] * len(k)
    best = (0, 0, 0)
    n = len(q)
    for s in range(0, max(1, len(flat) - n + 1)):
        sm = difflib.SequenceMatcher(None, q, flat[s:s + n], autojunk=False)
        if sm.real_quick_ratio() > best[0] and sm.quick_ratio() > best[0]:
            r = sm.ratio()
            if r > best[0]:
                best = (r, s, s + n)
    if best[0] == 0:
        return 0, want, None, ''
    score, s, e = best
    s, e = max(0, s - 3), min(len(flat), e + 3)
    # بنٰىها printed بناها, الصلٰوة printed الصلاة: the letter that carries a small alif may be missing
    bare = [key(re.sub('[يىیٮو]\u0670|\u0670[يىیٮو](?![\u064b-\u0652])', '', w)) for w in want]
    exact = re.search(''.join(f'(?:{key(w)}|{b})' for w, b in zip(want, bare)), flat)
    if exact:
        s, e, score = *exact.span(), 1.0
    ids = sorted(set(owner[s:e]))
    boxes = [words[i][2] for i in ids]
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    return score, [], box, ' '.join(words[i][0] for i in ids)


def sheets(strips, out, height=1500):
    """The scanned lines stacked on sheets, each with its number in the list."""
    font = ImageFont.load_default(size=30)
    sheet, used, count = [], 0, 0
    for item in strips + [None]:
        if sheet and (item is None or used + item[2].height + 6 > height):
            canvas = Image.new('L', (max(s.width for _, _, s in sheet) + 90, used), 255)
            draw, y = ImageDraw.Draw(canvas), 0
            for number, _, strip in sheet:
                canvas.paste(strip, (90, y))
                draw.text((4, y + 10), str(number), fill=0, font=font)
                y += strip.height + 6
                draw.line([(0, y - 3), (canvas.width, y - 3)], fill=0, width=2)
            count += 1
            canvas.save(out / f'sheet{count:02d}.png')
            sheet, used = [], 0
        if item:
            sheet.append(item)
            used += item[2].height + 6


def blind_spots(found, texts):
    """What the letter comparison cannot see: a quotation repeated on a page that OCR finds fewer times, and an alif
    of the ayah that is missing in the OCR (alif is set aside in key())."""
    plain = lambda t: re.sub('[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u08d3-\u08ff\u0640]', '', t)
    alifs = lambda t: len(re.findall('[اآأإٱ]', t))
    for page, quotes in found.items():
        words = texts[page]
        flat = ''.join(key(w) for w, _, _ in words)
        owner = [i for i, (w, _, _) in enumerate(words) for _ in key(w)]
        keys = [''.join(key(w) for w in text.split()) for _, text in quotes]
        for k in dict.fromkeys(keys):
            need, have = sum(other.count(k) for other in keys), flat.count(k)
            ref, text = quotes[keys.index(k)]
            if 0 < have < need:
                print(f'pdf {page[0]} p{page[1]} {ref}: quoted {need} times, OCR finds {have}: {plain(text)}')
            at = flat.find(k)
            for word in text.split() if k and at >= 0 else []:
                n = len(key(word))
                seen = ''.join(words[i][0] for i in sorted(set(owner[at:at + n])))
                at += n
                if n and alifs(seen) < alifs(plain(word)):
                    print(f'pdf {page[0]} p{page[1]} {ref}: alif missing? {plain(word)} / ocr {seen}')


def main():
    vdir, pdf, work = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    work.mkdir(parents=True, exist_ok=True)
    (work / 'review').mkdir(exist_ok=True)
    found = marks(vdir)
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        texts = dict(zip(found, pool.map(lambda p: read_page(pdf, work, p[0]), found)))
    same = n = 0
    strips = []
    for old in (work / 'review').glob('*.png'):
        old.unlink()
    for page, quotes in found.items():
        for ref, text in quotes:
            score, _, box, seen = compare(texts[page], text)
            if score == 1.0:
                same += 1
                continue
            n += 1
            print(f'{n}. pdf {page[0]} p{page[1]} {ref} [{score:.2f}]\n   site: {text}\n   ocr:  {seen}')
            if box:
                im = Image.open(work / f'{page[0]:04d}.png')
                strip = im.crop((0, max(0, box[1] - 12), im.width, min(im.height, box[3] + 12)))
                strips.append((n, page[0], strip))
    sheets(strips, work / 'review')
    print('\nAlso to look at (page images are in the work folder):')
    blind_spots(found, texts)
    print(f'\n{sum(map(len, found.values()))} ayah marks on {len(found)} pages: {same} read the same by OCR, {n} to look at')


if __name__ == '__main__':
    main()
