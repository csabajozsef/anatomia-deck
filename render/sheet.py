"""Áttekintő lap az előnézetekből: python render/sheet.py ki.png <izom> <izom> … (a tároló gyökeréből)"""
import sys,json,glob
from PIL import Image,ImageDraw
rows=[]
for s in sys.argv[2:]:
    d=f'render/out/{s}/'; J=json.load(open(d+'figure.json')); fs=sorted(glob.glob(d+'f*.webp')) 
    ims=[]
    for f in fs+[d+'bare.webp']:
        im=Image.open(f).convert('RGB'); k=im.width/720; i=0 if 'bare' in f else int(f[-7:-5]); D=ImageDraw.Draw(im)
        at=lambda p:p[min(i,len(p)-1)]
        if 'bare' not in f:
            for g in J['origin']: x,y=at(g['pts']); D.ellipse([x*k-6,y*k-6,x*k+6,y*k+6],outline='blue',width=2)
            for g in J['insertion']: x,y=at(g['pts']); D.rectangle([x*k-6,y*k-6,x*k+6,y*k+6],outline='orange',width=2)
            for l in J['labels']: x,y=at(l['pts']); D.point([x*k,y*k],fill='black'); D.text((x*k,y*k),l['key'],fill=(0,90,0))
        D.text((4,4),s,fill='black'); ims.append(im)
    w=ims[0].width
    r=Image.new('RGB',(w*4,w),'white')
    for j,m in enumerate(ims): r.paste(m,((j if m is not ims[-1] else 3)*w,0))
    rows.append(r)
o=Image.new('RGB',(rows[0].width,sum(r.height for r in rows)))
y=0
for r in rows:o.paste(r,(0,y));y+=r.height
o.save(sys.argv[1])
