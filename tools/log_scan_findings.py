"""logv.py: volumes' findings.tsv -> volNN-corrections.md rows + reports/ayat-scan-check.md
fields: vol|pdf|ref|start of ayah text|kind M/S/W/T|book|why     (M misprint, S spacing, W words left out, T transcription slip, fixed, R reference changed; field 8: our text before, for T and R)"""
import re,sys
sys.path.insert(0,'tools')
from pathlib import Path
import scan_ayat as s
R=Path('reports');rows=[l.rstrip('\n').split('|') for l in open(R/'ayat-scan-findings.tsv',encoding='utf-8') if l.strip() and l[0]!='#']
K={'M':'Ayah wording','S':'Ayah wording','W':'Ayah fragment','T':'Ayah transcription','R':'Ayah reference'}
def folder(v): return next(Path('.').glob(f'Vol {v} *'),Path('Index pilot - 01 dunya o akhiret'))
cache={}
def mk(v):
    if v not in cache: cache[v]={k[0]:(k[1],q) for k,q in s.marks(folder(v)).items()}
    return cache[v]
out={}
for v,pdf,ref,start,kind,book,why,*_ in rows:
    pr,q=mk(v)[int(pdf)]
    hit=[t for r,t in q if r==ref and s.plain(t).startswith(start)]
    if not hit: print('NO MARK',v,pdf,ref,start,[(r,s.plain(t)[:30]) for r,t in q]); continue
    t=hit[0].split(); t=t if len(t)<=16 else t[:8]+['…']+t[-4:]
    out.setdefault(v,[]).append((int(pdf),pr,ref,' '.join(t),kind,book,why))
for v,L in out.items():
    f=R/f'vol{v}-corrections.md'
    if not f.exists(): f.write_text(f'# Vol {v}: corrections\n\nPlaces where the book differs from the Qur\'an, found by the scan check of 2026-12-22. The site has the Qur\'an\'s words.\n\n| Page | Kind | Book had | Applied | How decided |\n|---|---|---|---|---|\n',encoding='utf-8')
    X=f.read_text(encoding='utf-8').rstrip('\n').split('\n')
    for pdf,pr,ref,t,kind,book,why in sorted(L):
        if v=='06' or kind=='W': continue
        row=f'| p{pr} (PDF {pdf}) | {K[kind]} | «{book}» | '+(f'﴿{ref}﴾ «{t}»' if kind!='T' else 'the book\'s own words restored')+f' | {why}. Found by the scan check of 2026-12-22'+(', for the owner' if kind in 'MS' else '')+' |'
        if row not in X: X.append(row)
    f.write_text('\n'.join(X)+'\n',encoding='utf-8')
