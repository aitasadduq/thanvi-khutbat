"""Ayah quotations our copy may have cut short: the page goes on (or starts earlier) with the ayah's own words.
Usage: python3 -I tools/scan_cut.py <work folder> NN [NN ...]   (after scan_ayat.py; crops in trNN.png there)"""
import sys,re,glob,json
from pathlib import Path
from difflib import SequenceMatcher as SM
sys.path.insert(0,str(Path(__file__).parent))
import scan_ayat as s
from arabic import load_qurancom
from PIL import Image,ImageDraw,ImageFont
S=Path(sys.argv.pop(1))  # work folder: w/NN/ holds scan_ayat.py's page images and OCR
D={}
for a in load_qurancom(): D[(a[0],a[1])]=a[-1]
P=lambda t:[w for w in (s.seen_letters(x) for x in t.split()) if w]
def sim(a,b):
    a=re.sub('[اء]','',a);b=re.sub('[اء]','',b)
    if not a or not b: return 0
    return SM(None,a,b,autojunk=False).ratio()
res=[]
for v in sys.argv[1:]:
    vd=next(Path('.').glob(f'Vol {v} *'),None) or Path('Index pilot - 01 dunya o akhiret')
    for (pdf,pr),L in s.marks(vd).items():
        W=S/'w'/v
        if not (W/f'{pdf:04d}.f3.tsv').exists(): continue
        pages=[]
        for letters,owner,boxes in s.readings(W,pdf):
            ws=['']*len(boxes)
            for c,o in zip(letters,owner): ws[o]+=c
            pages.append((ws,boxes))
        for k,(ref,t) in enumerate(L):
            c,vv=ref.split(':'); vv=re.split('[-–]',vv); a=D.get((int(c),int(vv[0]))); z=D.get((int(c),int(vv[-1])))
            if not a or not z: continue
            q=P(t); A=P(a); Z=P(z); n=len(q)
            if not q: continue
            near=' '.join(' '.join(P(x)) for _,x in L[max(0,k-1):k+2] if x!=t)
            for side in 'NP':
                X=Z if side=='N' else A
                key=q[-min(2,n):] if side=='N' else q[:min(2,n)]
                idx=[i for i in range(len(X)-len(key)+1) if X[i:i+len(key)]==key]
                cand={X[i+len(key)] for i in idx if i+len(key)<len(X)} if side=='N' else {X[i-1] for i in idx if i>0}
                cand={x for x in cand if len(x)>=2}
                hits=0;box=None;word=None
                for ws,bx in pages:
                    ok=False
                    for i in range(len(ws)):
                        e=i+len(key)
                        if e>len(ws): break
                        if min(sim(ws[i+j],key[j]) for j in range(len(key)))<.6: continue
                        o=e if side=='N' else i-1
                        if not 0<=o<len(ws): continue
                        for x in cand:
                            if sim(ws[o],x)>=.75: ok=True;box=bx[o];word=x
                    hits+=ok
                # is there another mark on this page that holds the word next to the key?
                if hits:
                    pair=' '.join(key+[word]) if side=='N' else ' '.join([word]+key)
                    if any(pair in ' '.join(P(x)) for r,x in L if r.split(':')[0]==c and x!=t): continue
                    res.append((v,pdf,pr,ref,s.plain(t),side,word,hits,len(pages),box))
F=ImageFont.load_default(size=26); out=[];
for n,r in enumerate(res,1):
    print(n,f'{r[0]} pdf{r[1]} {r[3]} {" ".join(r[4].split()[:3])} … {" ".join(r[4].split()[-3:])} | {"next" if r[5]=="N" else "prev"}: {r[6]} {r[7]}/{r[8]}')
    im=Image.open(S/'w'/r[0]/f'{r[1]:04d}.png').convert('L'); b=r[9]; c=im.crop((60,max(0,b[1]-30),im.width-20,b[3]+30)); c=c.resize((int(c.width*.6),int(c.height*.6)))
    g=Image.new('L',(c.width+60,c.height+3),255); g.paste(c,(60,0)); ImageDraw.Draw(g).text((1,2),str(n),fill=0,font=F); ImageDraw.Draw(g).line([(0,g.height-1),(g.width,g.height-1)],fill=0); out.append(g)
pg=[[]];h=0
for g in out:
    if h+g.height>1500: pg.append([]);h=0
    pg[-1].append(g);h+=g.height
for i,x in enumerate(pg,1):
    if not x: continue
    C=Image.new('L',(max(g.width for g in x),sum(g.height for g in x)),255);y=0
    for g in x: C.paste(g,(0,y));y+=g.height
    C.save(S/f'tr{i:02d}.png')
print(len(pg),'sheets')
