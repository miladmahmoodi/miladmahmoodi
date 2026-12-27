import numpy as np, math
from skimage.measure import marching_cubes
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
def nrm(v): return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
def build(mood,seed=3):
    """Golden retriever sitting (faces -Y, head turned to +X). Returns verts, faces, hair arrays, face parts."""
    rng=np.random.default_rng(seed)
    asleep=mood=='asleep'; alert=mood=='panic'
    caps=[] # a,b,ra,rb,k
    lie=asleep
    def C(a,b,ra,rb,k=.03,tag=0): caps.append((np.array(a,float),np.array(b,float),ra,rb,k,tag))
    if not lie:
        # torso
        C((0,.12,.12),(0,.025,.28),.132,.134,.08); C((0,.025,.28),(0,-.075,.45),.134,.124,.08)
        C((0,-.09,.40),(0,-.13,.33),.105,.10,.05)
        for s in (1,-1):
            C((s*.085,.09,.115),(s*.13,-.04,.13),.100,.074,.06); C((s*.14,-.05,.10),(s*.13,-.02,.035),.05,.035,.03); C((s*.13,-.02,.03),(s*.135,-.16,.025),.034,.03,.02)
            C((s*.062,-.085,.38),(s*.078,-.13,.27),.066,.054,.09); C((s*.088,-.13,.27),(s*.08,-.165,.05),.042,.032,.03); C((s*.08,-.17,.035),(s*.08,-.22,.025),.034,.028,.02)
        nk=np.array((.012,-.125,.565)); C((0,-.085,.45),nk,.114,.084,.10)
    else:
        C((-.20,.02,.125),(-.02,0,.135),.125,.128,.06);C((-.02,0,.135),(.13,0,.13),.128,.112,.06)
        C((-.20,.10,.10),(-.08,.13,.085),.098,.066,.05);C((-.08,.14,.06),(-.02,.14,.032),.045,.034,.03);C((-.03,.14,.03),(.07,.15,.026),.032,.028,.02)
        for s in (1,-1): C((.13,s*.07,.10),(.19,s*.08,.05),.062,.044,.05);C((.19,s*.08,.035),(.36,s*.065,.028),.034,.03,.02)
        nk=np.array((.215,.02,.155));C((.12,0,.15),nk,.105,.080,.07)
    yaw=math.radians(62 if not alert else 66); pit=math.radians(-6 if not alert else 9)
    if lie: yaw=math.radians(100);pit=math.radians(-9)
    H=nk+(np.array((.075,.012,-.045)) if lie else np.array((.02,-.012,.078))); f=np.array((math.sin(yaw)*math.cos(pit),-math.cos(yaw)*math.cos(pit),math.sin(pit)))
    up=np.array((0,0,1.)); r=nrm(np.cross(f,up)); up=np.cross(r,f)
    L=lambda x,y,z: H+f*x+r*y+up*z     # head space: x forward, y dog's right, z up
    C(nk,L(-.01,0,-.01),.080,.068,.05,1)
    C(L(-.014,0,.022),L(.036,0,.028),.069,.059,.03,1)   # cranium
    C(L(.03,0,.0),L(.085,0,-.008),.056,.041,.026,1)
    C(L(.080,0,-.004),L(.146,0,-.010),.0395,.0310,.018,2)  # muzzle
    jaw=.022 if alert else .012
    C(L(.03,0,-.032),L(.130,0,-.033-jaw),.032,.0165,.012,2)
    for s in (1,-1):
        C(L(.055,s*.026,.036),L(.03,s*.036,.04),.018,.02,.015,1); C(L(.10,s*.016,-.022),L(.14,s*.012,-.022),.018,.013,.012,2)
    ears=[]
    for s in (1,-1): ears.append((L(-.012,s*.058,.052),L(-.018,s*.083,.012),L(-.004,s*.079,-.048)))
    for a,b,c in ears: C(a,b,.017,.022,.012,3); C(b,c,.022,.016,.01,3)
    # tail over the edge of the bench, swinging to the side
    tp=[(-.30,.06,.09),(-.36,.12,.05),(-.36,.19,.035),(-.29,.235,.035),(-.20,.245,.035)] if lie else [(0,.235,.09),(-.03,.30,.055),(-.10,.335,.035),(-.19,.34,.05),(-.27,.325,.095)]
    for a,b,ra,rb in zip(tp,tp[1:],(.036,.03,.026,.021),(.03,.026,.021,.013)): C(a,b,ra,rb,.02,4)
    lo=np.array((-.46,-.32,-.02));hi=np.array((.58,.42,.82 if not lie else .42));h=.0065
    ax=[np.arange(lo[i],hi[i],h) for i in range(3)]
    G=np.stack(np.meshgrid(*ax,indexing='ij'),-1).astype(np.float32)
    d=np.full(G.shape[:3],9.,np.float32)
    def cap(p,c):
        a,b,ra,rb=c[:4];ab=b-a;t=np.clip(((p-a)@ab)/(ab@ab),0,1);return np.linalg.norm(p-a-t[...,None]*ab,axis=-1)-(ra+(rb-ra)*t)
    for c in caps:
        e=cap(G,c);k=c[4];q=np.clip(.5+.5*(d-e)/k,0,1);d=d+(e-d)*q-k*q*(1-q)
    V,F,_,_=marching_cubes(d,0,spacing=(h,)*3);V=V+lo;F=F[:,::-1]
    g=np.stack(np.gradient(d,h),-1)
    def normal(p): 
        q=((p-lo)/h).T;return nrm(np.stack([map_coordinates(g[...,i],q,order=1) for i in range(3)],-1))
    # sample hair roots
    tri=V[F];ar=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1);N=300000
    idx=rng.choice(len(F),N,p=ar/ar.sum());u,v=rng.random((2,N));m=u+v>1;u[m],v[m]=1-u[m],1-v[m]
    R=tri[idx,0]+u[:,None]*(tri[idx,1]-tri[idx,0])+v[:,None]*(tri[idx,2]-tri[idx,0]);n=normal(R)
    D=np.stack([cap(R,c) for c in caps],-1);tag=np.array([c[5] for c in caps])[D.argmin(1)]
    hx=(R-H)@f;hy=(R-H)@r;hz=(R-H)@up
    flow=np.zeros((N,3));ln=np.full(N,.045);lift=np.full(N,.20)
    b=tag==0
    back=np.clip((R[:,1]+.02)/.12,0,1)
    flow[b]=np.stack([.25*np.sign(R[b,0])*np.clip(abs(R[b,0])/.1,0,1),.30*back[b],-np.ones(b.sum())],-1)
    front=b&(R[:,1]<-.12)&(R[:,2]>.22); ln[front]=.075;lift[front]=.32
    low=b&(R[:,2]<.09);ln[low]=.022
    leg=b&(R[:,1]<-.09)&(R[:,2]<.25)&(R[:,2]>.05);ln[leg]=.024
    ha=b&(R[:,1]>-.02)&(R[:,2]<.24);ln[ha]=.05
    nkh=b&(R[:,2]>.46);ln[nkh]=.058;lift[nkh]=.28
    if lie:
        flow[b]=np.stack([-.9*np.ones(b.sum()),.5*np.sign(R[b,1])*np.clip(abs(R[b,1])/.08,0,1),-.75*np.clip(abs(R[b,1])/.1,.1,1)],-1);ln[b]=.05;lift[b]=.22
        front=b&(R[:,0]>.10)&(R[:,2]<.16);ln[front]=.055;leg=b&(R[:,2]<.075)&(R[:,0]>.17);flow[leg]=(1,0,-.1);ln[leg]=.018;ha=b&(R[:,1]>.08)&(R[:,0]<0);low=b&(R[:,1]>.10)&(R[:,2]<.06);ln[low]=.018
    k=(tag==1)|(tag==2)
    # face: hair streams back from the nose
    fl=-f+np.outer(np.clip((.03-hx)/.08,0,1),-up*1.2)+np.outer(np.clip(-hz/.04,0,1),-up*.5)
    flow[k]=fl[k]; ln[k]=np.interp(hx[k],[-.05,0,.04,.09,.15],[.042,.024,.0155,.0105,.0065]);lift[k]=.27
    e=tag==3;flow[e]=(-up*1.0-f*.18);ln[e]=np.interp(hz[e],[-.06,0,.06],[.040,.034,.016]);lift[e]=.28
    t=tag==4;pts=np.array(tp);seg=nrm(np.diff(pts,axis=0));j=np.array([c for c in range(len(caps)) if caps[c][5]==4]);w=D[:,j].argmin(1)
    flow[t]=seg[w[t]]*.9+np.array((0,0,-.75));ln[t]=np.interp(np.linalg.norm(R[t]-pts[0],axis=1),[0,.1,.3],[.05,.10,.085]);lift[t]=.35
    # clumps
    cen=R[rng.choice(N,17000,replace=False)];tr=cKDTree(cen);cd,ci=tr.query(R)
    cn=rng.normal(size=(17000,3));wn=np.stack([np.sin(R@np.array(q)*s0+p0) for q,s0,p0 in (((9,4,7),2.3,0),((5,8,3),3.1,1),((3,7,9),2.7,2))],-1)
    flow=nrm(flow)+cn[ci]*.13+rng.normal(size=(N,3))*.07+wn*.12
    flow=nrm(flow-(flow*n).sum(1,keepdims=True)*n)
    ln*=rng.uniform(.7,1.2,N)*(1+.18*cn[ci][:,0].clip(-1.5,1.5))
    K=7;P=np.zeros((N,K,3));p=R-n*np.where(k|e,.0004,.002)[:,None];dirn=nrm(flow*(1-lift)[:,None]+n*lift[:,None]*1.6);P[:,0]=p
    tip=cen[ci]
    for i in range(1,K):
        s=i/(K-1);p=p+dirn*(ln/(K-1))[:,None]
        dirn=nrm(dirn+flow*.30+np.array((0,0,-.12))-n*.10)
        P[:,i]=p
    # pull tips together inside each clump
    root=R[ci*0+np.arange(N)];cl=np.zeros((17000,K,3));cnt=np.bincount(ci,minlength=17000)[:,None]+1e-9
    for i in range(K):
        for a in range(3): cl[:,i,a]=np.bincount(ci,P[:,i,a],minlength=17000)/cnt[:,0]
        P[:,i]+= (cl[ci,i]-P[:,i])*(.42*(i/(K-1))**1.3)*(ln>.018)[:,None]
    # keep hair off eyes and nose
    eyes=[]
    for s in (1,-1):
        ys=np.linspace(.01,.08,80);q=np.array([L(.071,s*y,.031) for y in ys]);dv=map_coordinates(d,((q-lo)/h).T,order=1);j_=int(np.argmax(dv>0));eyes.append(L(.071,s*(ys[j_]-.0035),.031))
    nose=L(.176,0,-.002)
    ok=np.ones(N,bool)
    for q in eyes: ok&=np.linalg.norm(R-q,axis=1)>.0135
    ok&=np.linalg.norm(R-nose,axis=1)>.017
    mouth=k&(hx>.05)&(abs(hz+.030+.10*(hx-.15)*0)<.0035)&(hx<.17); ok&=~mouth
    # tone 0 dark .. 1 light
    tone=.50+.10*cn[ci][:,1]+rng.normal(size=N)*.07+.05*wn[:,0]
    tone[front]+=.20;tone[e]-=.20;tone[k]+=np.interp(hx[k],[0,.05,.12],[-.02,.03,.14]);tone[t]+=.14
    tone[ha&(R[:,1]>.1)]+=.10; tone[b]-=.06*np.clip((R[b,2]-.2)/.2,0,1)
    return dict(nk=nk,tail0=np.array(tp[0]),lie=lie,V=V,F=F,P=P[ok],tone=np.clip(tone[ok],0,1),long=ln[ok],eyes=eyes,nose=nose,f=f,r=r,up=up,L=L,jaw=jaw,n=normal,H=H,ear_tag=None)
