"""Cut the renders into web layers: a base with holes, plus the moving crops that fill them."""
import cv2,sys,os,numpy as np
from PIL import Image
S=1.25;src='out/';dst='../assets/layers/';os.makedirs(dst,exist_ok=True)
DOG=(860,432,340,368);MAN=dict(awake=(536,396,128,144),panic=(420,360,360,260),asleep=(440,432,320,248))
def save(a,n,q): Image.fromarray(a).save(dst+n+'.webp',quality=q,alpha_quality=88,method=6);return os.path.getsize(dst+n+'.webp')
OFF={}
def fit(f,b,X,Y,WW,HH,i):
    """The renderer can drop a row or column when rounding a crop. Find where the crop sits and pad it."""
    h,w=f.shape[:2]
    if (h,w)==(HH,WW): return f
    assert HH-h in (0,1) and WW-w in (0,1),(f.shape,HH,WW)
    full=b[Y:Y+HH,X:X+WW].astype(float);best=min((np.abs(full[a:a+h,c:c+w]-f).mean(),a,c) for a in range(HH-h+1) for c in range(WW-w+1))
    _,a,c=OFF.setdefault((X,Y,id(b)),best)
    return np.pad(f,((a,HH-h-a),(c,WW-w-c),(0,0)),'edge')
L=lambda p:np.array(Image.open(p).convert('RGBA'))
for p in('night','dusk','dawn','day'):
    if os.path.exists(src+f'view_{p}.png'): print(p,save(L(src+f'view_{p}.png'),'view_'+p,82))
for c in sys.argv[1:]:
    b=L(src+c+'_base.png');tot=0
    for w,(x,y,ww,h) in (('dog',DOG),('man',MAN[c.split('_')[0]])):
        X,Y,WW,HH=(round(v*S) for v in (x,y,ww,h))
        for i in range(5):
            f=fit(L(f'{src}{c}_{w}{i}.png'),b,X,Y,WW,HH,i);tot+=save(f,f'{c}_{w}{i}',80)
        b[Y:Y+HH,X:X+WW]=0
    for x,y,w,h in ((112,246,226,178),(862,246,226,178)): b[round(y*S):round((y+h)*S),round(x*S):round((x+w)*S)]=0  # window posts must not show through the side screens
    print(c,'base',save(b,c+'_base',84),'frames',tot)
