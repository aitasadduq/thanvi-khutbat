"""Roman Urdu -> Urdu script without a model: each Latin word becomes the most likely word of the books.

Spellings of Roman Urdu vary, so words are compared by a key of their consonants in which letters that Latin
script does not tell apart are one (س ص ث, ز ذ ض ظ, ت ط, ک ق, ہ ح, ا ع). Among the book words with the same key the
one whose vowels fit best wins, then the more frequent one. `COMMON` fixes the everyday words.

This is the free first step. RAG_PLAN.md §6.2 plans one LLM call for it in the answer server; `rag/evaluate.py`
compares this with a hand transliteration, so the gain of an LLM call can be measured before it is added.
"""
import re
from collections import defaultdict

CLASS = {'ب': 'b', 'پ': 'p', 'ت': 't', 'ط': 't', 'ٹ': 't', 'ث': 's', 'س': 's', 'ص': 's', 'ج': 'j', 'چ': 'c', 'ح': 'h',
         'ہ': 'h', 'ھ': 'h', 'خ': 'x', 'د': 'd', 'ڈ': 'd', 'ذ': 'z', 'ز': 'z', 'ض': 'z', 'ظ': 'z', 'ژ': 'z', 'ر': 'r',
         'ڑ': 'r', 'ش': 'S', 'غ': 'G', 'ف': 'f', 'ق': 'k', 'ک': 'k', 'گ': 'g', 'ل': 'l', 'م': 'm', 'ن': 'n', 'ں': 'n',
         'و': 'w', 'ی': 'y', 'ے': 'y', 'ا': 'a', 'ع': 'a', 'ء': ''}
# Latin letter groups, longest first; each is read once. kh/gh/ch/ph stand for خ or کھ, غ or گھ, چ or چھ, ف or پھ.
LATIN = {'kh': 'x', 'gh': 'G', 'sh': 'S', 'ch': 'c', 'ph': 'f', 'q': 'k', 'x': 'ks', 'v': 'w', 'c': 'k'}
_LATIN = re.compile('|'.join(LATIN))
ASPIRATE = {'کھ': 'x', 'گھ': 'G', 'چھ': 'c', 'پھ': 'f'}
_ASPIRATE = re.compile('|'.join(ASPIRATE))
MAX_COST = 1.6          # a book word further away than this is no match; the Latin word is then left as it is
COMMON = dict(p.split(':') for p in (
    'ka:کا ki:کی ke:کے kay:کے ko:کو se:سے say:سے mein:میں main:میں me:میں mai:میں ne:نے nay:نے aur:اور or:اور hai:ہے '
    'hay:ہے he:ہے hain:ہیں hen:ہیں ho:ہو hota:ہوتا hoti:ہوتی hote:ہوتے tha:تھا thi:تھی the:تھے kya:کیا kia:کیا kyun:کیوں '
    'kyon:کیوں kiyun:کیوں kaise:کیسے kaisay:کیسے kaisa:کیسا kaisi:کیسی kis:کس kaun:کون kon:کون kab:کب kahan:کہاں '
    'kitna:کتنا kitni:کتنی par:پر pe:پر per:پر wo:وہ woh:وہ ye:یہ yeh:یہ is:اس us:اس un:ان in:ان jo:جو ke:کے liye:لیے '
    'liay:لیے lie:لیے na:نہ nahi:نہیں nahin:نہیں nahi:نہیں bhi:بھی to:تو hi:ہی ek:ایک aik:ایک do:دو kuch:کچھ '
    'karna:کرنا karne:کرنے karta:کرتا karte:کرتے karti:کرتی kiya:کیا karen:کریں kar:کر kare:کرے chahiye:چاہیے '
    'chahye:چاہیے wala:والا wale:والے wali:والی baad:بعد pehle:پہلے bare:بارے baare:بارے mutaliq:متعلق allah:اللہ '
    'quran:قرآن nabi:نبی hazrat:حضرت maulana:مولانا thanvi:تھانوی namaz:نماز roza:روزہ dua:دعا sawab:ثواب gunah:گناہ '
    'ilm:علم amal:عمل aulad:اولاد aurat:عورت mard:مرد shadi:شادی biwi:بیوی shohar:شوہر khuda:خدا dil:دل e: o:و '
    'farmaya:فرمایا kaha:کہا farq:فرق haqiqat:حقیقت ilaj:علاج matlab:مطلب zikr:ذکر fikr:فکر').split())
# Roman Urdu function words that are not English words: how a Latin-script query is told from English.
MARKERS = set('ka ki ke kay ko se say mein ne aur hai hay hain ho hota hoti hote tha thi kya kia kyun kyon kaise kaisay '
              'kaisa kaisi kis kaun kab kahan kitna kitni wo woh ye yeh jo liye nahi nahin bhi hi ek aik karna karne '
              'karta karte kiya kar chahiye wala wale wali baad pehle bare mutaliq unhon unho jab phir'.split())


def is_latin(q):
    return bool(re.search(r'[A-Za-z]', q)) and not re.search(r'[\u0600-\u06FF]', q)


def is_roman_urdu(q):
    """At least two marker words, or one in a query of up to three words. («to», «is», «main» are not markers.)"""
    w = re.findall(r"[a-z']+", q.lower())
    n = sum(x in MARKERS for x in w)
    return n >= 2 or (n >= 1 and len(w) <= 3)


ENGLISH = set('the of in and what why how does did is are who when where which an for with from about that his their was '
              'were can should'.split())


def may_be_roman_urdu(q):
    """A Latin-script query with no English function word («imam ghazali», «sabr»): Urdu words or names, possibly."""
    return not any(x in ENGLISH for x in re.findall(r"[a-z']+", q.lower()))


def _squeeze(s):
    return re.sub(r'(.)\1+', r'\1', s)


def latin_forms(w):
    w = re.sub(r"[^a-z]", '', w.lower())
    return _squeeze(_LATIN.sub(lambda m: LATIN[m.group(0)], w))


def key(form):
    """Consonants only; h, w and y count only at the start, since writers drop or add them elsewhere."""
    form = re.sub(r'[aeiou]', '', form) if form[:1] not in 'aeiou' else 'a' + re.sub(r'[aeiou]', '', form)
    return form[:1] + re.sub(r'[hwy]', '', form[1:])


def urdu_form(w):
    if len(w) > 2 and w[-1] == 'ہ' and w[-2] not in 'اوی': w = w[:-1] + 'ا'       # پردہ is written parda
    w = _ASPIRATE.sub(lambda m: ASPIRATE[m.group(0)], w)
    return _squeeze(''.join(CLASS.get(c, c) for c in w))


_VOW = str.maketrans({'o': 'w', 'u': 'w', 'e': 'y', 'i': 'y'})


def _distance(a, b):
    """Edit distance; a missing short vowel costs little because Urdu does not write it."""
    prev = [0.0]
    for c in b: prev.append(prev[-1] + (0.6 if c in 'awy' else 1))
    for x in a:
        cur = [prev[0] + (0.35 if x in 'awy' else 1)]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + (0.35 if x in 'awy' else 1), cur[-1] + (0.6 if y in 'awy' else 1),
                           prev[j - 1] + (0 if x == y else 1)))
        prev = cur
    return prev[-1]


class Roman:
    def __init__(self, df, min_df=3):
        """df: {normalised book word: passages holding it}."""
        self.df, self.by_key = df, defaultdict(list)
        for w, c in df.items():
            if c >= min_df and 1 < len(w) <= 14 and all(ch in CLASS for ch in w):
                f = urdu_form(w)
                if f: self.by_key[key(f)].append((w, f))
        self.cache = {}

    def word(self, w):
        w = w.lower()
        if w in COMMON: return COMMON[w]
        if w in self.cache: return self.cache[w]
        import math
        f = latin_forms(w)
        out = w
        if f:
            g = f.translate(_VOW)
            c = [(d - 0.12 * math.log(self.df[x]), x) for x, u in self.by_key.get(key(f), ())
                 if (d := _distance(g, u)) <= MAX_COST]
            if c: out = min(c)[1]
        self.cache[w] = out
        return out

    def urdu(self, q):
        out = [self.word(t) if re.match(r"[A-Za-z']", t) else t for t in re.findall(r"[A-Za-z']+|\d+", q)]
        return ' '.join(w for w in out if w)          # the izafat «e» is not written
