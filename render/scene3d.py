"""python3 scene3d.py MOOD LIGHT OUT [scale] [samples] [layer]"""
import bpy,sys,math,numpy as np
from mathutils import Vector,Matrix
import dog3d
a=sys.argv[1:];mood,light,out=a[:3];scale=float(a[3]) if len(a)>3 else 1;spp=int(a[4]) if len(a)>4 else 48;layer=a[5] if len(a)>5 else 'all'
bpy.ops.wm.open_mainfile(filepath=f'man_{mood}.blend')
sc=bpy.context.scene;col=sc.collection;rng=np.random.default_rng(5)
body,shirt,jeans=(bpy.data.objects[n] for n in('Body','Shirt','Jeans'))
HM=Matrix([list(sc['HM'])[i*4:i*4+4] for i in range(4)])
groups={'man':[body,shirt,jeans],'dog':[],'room':[]}
# ---------- materials
def M(name,color=(.5,.5,.5),rough=.5,metal=0,**k):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    for q,v in k.items(): b.inputs[q.replace('_',' ')].default_value=v
    return m
def noise_bump(m,scale_,strength,dist=.001,detail=4,color=None,stretch=None):
    t=m.node_tree;b=t.nodes['Principled BSDF'];n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale_;n.inputs['Detail'].default_value=detail
    c=t.nodes.new('ShaderNodeTexCoord');mp=t.nodes.new('ShaderNodeMapping');t.links.new(c.outputs['Object'],mp.inputs[0]);t.links.new(mp.outputs[0],n.inputs['Vector'])
    if stretch: mp.inputs['Scale'].default_value=stretch
    bp=t.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=strength;bp.inputs['Distance'].default_value=dist
    t.links.new(n.outputs[0],bp.inputs['Height']);t.links.new(bp.outputs[0],b.inputs['Normal'])
    if color:
        r=t.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.3;r.color_ramp.elements[1].position=.72;r.color_ramp.elements[0].color=(*color[0],1);r.color_ramp.elements[1].color=(*color[1],1)
        t.links.new(n.outputs[0],r.inputs[0]);t.links.new(r.outputs[0],b.inputs['Base Color'])
    return m
skin=noise_bump(M('skin',(.50,.27,.18),.48,Subsurface_Weight=.18,Subsurface_Scale=.01),260,.18,.0006,color=((.43,.21,.135),(.56,.32,.22)))
knit=noise_bump(M('knit',(.05,.07,.11),.92,Sheen_Weight=.35,Sheen_Roughness=.5),900,.5,.0012,color=((.030,.040,.066),(.062,.080,.125)))
denim=noise_bump(M('denim',(.03,.035,.05),.9),700,.4,.001)
wood=noise_bump(M('wood',(.2,.1,.05),.52,Specular_IOR_Level=.28),5,.12,.001,9,((.085,.040,.020),(.235,.120,.058)),(.35,6,6))
black=noise_bump(M('black',(.018,.019,.023),.42),500,.12,.0004);metal=M('metal',(.35,.36,.4),.28,1);dark=M('dark',(.012,.013,.017),.55)
cush=M('cush',(.014,.014,.016),.5);ceramic=M('ceramic',(.78,.76,.72),.22);frame=M('frame',(.03,.032,.04),.4);keys=M('keys',(.035,.037,.045),.6)
leather=noise_bump(M('leather',(.10,.045,.022),.45),260,.35,.001);floor=noise_bump(M('floor',(.06,.035,.022),.3),3,.1,.001,8,((.035,.019,.011),(.09,.05,.028)),(6,.3,1))
nosem=noise_bump(M('nose',(.012,.010,.010),.28),1500,.5,.0006);eyem=M('eye',(.028,.010,.004),.04);tongue=M('tongue',(.55,.17,.17),.3,Subsurface_Weight=.3,Subsurface_Scale=.004)
def assign(o,m,g='room'):
    o.data.materials.clear();o.data.materials.append(m);groups[g].append(o) if o not in groups[g] else None;return o
assign(body,skin,'man');assign(shirt,knit,'man');assign(jeans,denim,'man')
def hairmat(name,ramp,rough=.35,rad=.4):
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputMaterial');h=t.nodes.new('ShaderNodeBsdfHairPrincipled')
    at=t.nodes.new('ShaderNodeAttribute');at.attribute_name='tone';r=t.nodes.new('ShaderNodeValToRGB');e=r.color_ramp.elements
    e[0].position,e[0].color=ramp[0][0],(*ramp[0][1],1);e[1].position,e[1].color=ramp[-1][0],(*ramp[-1][1],1)
    for p,c in ramp[1:-1]: x=e.new(p);x.color=(*c,1)
    t.links.new(at.outputs['Fac'],r.inputs[0]);t.links.new(r.outputs[0],h.inputs['Color']);h.inputs['Roughness'].default_value=rough;h.inputs['Radial Roughness'].default_value=rad
    t.links.new(h.outputs[0],o.inputs[0]);return m
def hair(name,P,tone,r0,r1,m,g):
    n,k,_=P.shape;c=bpy.data.hair_curves.new(name);c.add_curves([k]*n)
    c.attributes['position'].data.foreach_set('vector',P.astype(np.float32).ravel())
    ra=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT');w=(r0+(r1-r0)*np.linspace(0,1,k)**1.5)
    ra.data.foreach_set('value',np.tile(w,n).astype(np.float32));ta=c.attributes.new('tone','FLOAT','CURVE');ta.data.foreach_set('value',tone.astype(np.float32))
    o=bpy.data.objects.new(name,c);col.objects.link(o);c.materials.append(m);groups[g].append(o);return o
# ---------- geometry helpers
def link(me,name,m,g='room',smooth=True):
    o=bpy.data.objects.new(name,me);col.objects.link(o);assign(o,m,g)
    if smooth:
        for p in me.polygons: p.use_smooth=True
    return o
def box(c,s,m,g='room',bev=.004,M_=None):
    bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.data.transform(Matrix.Diagonal((*s,1)));o.matrix_world=(M_ or Matrix())@Matrix.Translation(c)
    if bev: b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=3
    return assign(o,m,g)
def cyl(p,q,r,m,g='room',r2=None):
    p,q=Vector(p),Vector(q);bpy.ops.mesh.primitive_cone_add(radius1=r,radius2=r if r2 is None else r2,depth=(q-p).length,vertices=48);o=bpy.context.object
    o.matrix_world=Matrix.Translation((p+q)/2)@(q-p).to_track_quat('Z','Y').to_matrix().to_4x4()
    for f in o.data.polygons: f.use_smooth=len(f.vertices)==4
    b=o.modifiers.new('b','BEVEL');b.width=min(r*.12,.003);b.segments=2;return assign(o,m,g)
def ball(p,r,m,g='room',s=(1,1,1),R=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,segments=32,ring_count=16);o=bpy.context.object;o.matrix_world=Matrix.Translation(p)@(R or Matrix())@Matrix.Diagonal((*s,1))
    for f in o.data.polygons: f.use_smooth=True
    return assign(o,m,g)
def tube(pts,r,m,g='room',closed=False,flat=1):
    c=bpy.data.curves.new('t','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=6;s=c.splines.new('NURBS');s.points.add(len(pts)-1)
    for i,p in enumerate(pts): s.points[i].co=(*p,1)
    s.use_cyclic_u=closed;s.use_endpoint_u=True;s.order_u=4;s.resolution_u=10;o=bpy.data.objects.new('t',c);col.objects.link(o);c.materials.append(m);groups[g].append(o);return o
# ---------- man: hair
dg=bpy.context.evaluated_depsgraph_get();bm=body.data
co=np.empty(len(bm.vertices)*3);bm.vertices.foreach_get('co',co);co=co.reshape(-1,3);rs=np.empty_like(co);bm.attributes['rest'].data.foreach_get('vector',rs.ravel() if False else (tmp:=np.empty(co.size)));rs=tmp.reshape(-1,3)
bm.calc_loop_triangles();T=np.array([t.vertices[:] for t in bm.loop_triangles])
c=rs[T].mean(1)
top=rs[:,2].max();ctr=np.array((0,-.045,top-.105))
def hairline(p):
    x,y,z=np.abs(p[...,0]),p[...,1]-ctr[1],p[...,2]-top
    lim=np.interp(y,[-.10,-.075,-.05,-.02,.02,.05,.09],[-.045,-.055,-.075,-.098,-.125,-.170,-.182]);return z-lim   # >0 inside
sel=(hairline(c)>-.004)&(c[:,2]>top-.20)
ear=(np.abs(c[:,0])>.074)&(c[:,2]<top-.095)&(c[:,1]<ctr[1]+.035);sel&=~ear
Ts=T[sel];ar=np.linalg.norm(np.cross(rs[Ts[:,1]]-rs[Ts[:,0]],rs[Ts[:,2]]-rs[Ts[:,0]]),axis=1);N=120000
i=rng.choice(len(Ts),N,p=ar/ar.sum());u,v=rng.random((2,N));q=u+v>1;u[q],v[q]=1-u[q],1-v[q]
B=lambda X:X[Ts[i,0]]+u[:,None]*(X[Ts[i,1]]-X[Ts[i,0]])+v[:,None]*(X[Ts[i,2]]-X[Ts[i,0]])
R=B(rs);inn=hairline(R)+rng.normal(size=N)*.004;kp=inn>0;R=R[kp];inn=inn[kp];N=len(R)
n=dog3d.nrm((R-ctr)*np.array((1,1,.85)));crown=np.array((.012,ctr[1]+.055,top-.012))
rad=R-crown;ang=np.arctan2(rad[:,1],rad[:,0]);tang=np.cross(n,dog3d.nrm(rad))
fl=dog3d.nrm(rad)*1+tang*.35*np.exp(-np.linalg.norm(rad,axis=1)/.04)[:,None];fl+=np.outer(np.clip((top-.06-R[:,2])/.06,0,1),(0,0,-1.2))
cen=R[rng.choice(N,2600,replace=False)];ci=dog3d.cKDTree(cen).query(R)[1];cn=rng.normal(size=(2600,3))
fl=dog3d.nrm(fl)+cn[ci]*.13+rng.normal(size=(N,3))*.09;fl=dog3d.nrm(fl-(fl*n).sum(1,keepdims=True)*n)
L=np.interp(inn,[0,.02,.05,.10],[.003,.007,.016,.030])*rng.uniform(.75,1.15,N)*(1+.15*cn[ci][:,0].clip(-1.5,1.5));lift=np.interp(inn,[0,.05,.12],[.25,.30,.36])
K=7;P=np.zeros((N,K,3));p=R-n*.0015;d=dog3d.nrm(fl*(1-lift)[:,None]+n*lift[:,None]);P[:,0]=p
for j in range(1,K): p=p+d*(L/(K-1))[:,None];d=dog3d.nrm(d+fl*.22+np.array((0,0,-.05)));P[:,j]=p
cnt=np.bincount(ci,minlength=2600)+1e-9
for j in range(K):
    cl=np.stack([np.bincount(ci,P[:,j,a_],minlength=2600)/cnt for a_ in range(3)],-1);P[:,j]+=(cl[ci]-P[:,j])*(.32*(j/(K-1))**1.4)*(L>.012)[:,None]
hm=np.array(HM);P=P@hm[:3,:3].T+hm[:3,3]
hairm=hairmat('hair',[(0,(.005,.0035,.003)),(.5,(.010,.0068,.0052)),(1,(.022,.0145,.0105))],.28,.35)
hair('hair',P,np.clip(.42+.07*cn[ci][:,1]+rng.normal(size=N)*.12,0,1),.000075,.00003,hairm,'man')
# headphones (rest-space, then moved with the head)
def onhead(o): o.matrix_world=HM@o.matrix_world
ez=top-.118;ey=ctr[1]+.004
for s in (1,-1):
    onhead(cyl((s*.076,ey,ez),(s*.094,ey,ez),.041,cush,'man'));o=cyl((s*.093,ey,ez),(s*.113,ey,ez),.039,black,'man',.034);onhead(o)
    onhead(cyl((s*.1125,ey,ez),(s*.1145,ey,ez),.026,metal,'man'));onhead(tube([(s*.103,ey,ez+.03),(s*.106,ey,ez+.06),(s*.104,ey,ez+.085)],.004,metal,'man'))
arc=[(math.sin(t)*.106,ey+.002,ez+.045+math.cos(t)*.103) for t in np.linspace(-1.75,1.75,15)]
for dy in np.linspace(-.011,.011,7): onhead(tube([(x*(1.0),y+dy,z) for x,y,z in arc],.0062,black,'man'))
for dy in np.linspace(-.009,.009,5): onhead(tube([(x*.945,y+dy,ez+.045+(z-ez-.045)*.945) for x,y,z in arc[3:-3]],.006,cush,'man'))
# collar rib
bpy.context.view_layer.update()
sm=shirt.data;import bmesh
b=bmesh.new();b.from_mesh(sm);ed=[e for e in b.edges if e.is_boundary];loops=[];seen=set()
adj={}
for e in ed:
    for x,y in ((e.verts[0],e.verts[1]),(e.verts[1],e.verts[0])): adj.setdefault(x,[]).append(y)
for s0 in adj:
    if s0 in seen: continue
    lp=[s0];seen.add(s0);cur=s0
    while True:
        nx=[y for y in adj[cur] if y not in seen]
        if not nx: break
        cur=nx[0];seen.add(cur);lp.append(cur)
    loops.append([v.co.copy() for v in lp])
b.free();hd=Vector(sc['head'])
for lp in loops:
    if len(lp)>8:
        cc=sum(lp,Vector())/len(lp);neck=(cc-hd).length<.25;wrist=len(lp)<70 and not neck
        if neck or wrist: tube([cc+(p-cc)*1.0 for p in lp[::2]],.0085 if neck else .007,knit,'man',True)
# ---------- chair
def meshmat():
    m=M('mesh',(.022,.024,.03),.6);t=m.node_tree;b=t.nodes['Principled BSDF'];c=t.nodes.new('ShaderNodeTexCoord');w=[]
    for ax in 'XZ':
        q=t.nodes.new('ShaderNodeTexWave');q.bands_direction=ax;q.inputs['Scale'].default_value=62;t.links.new(c.outputs['Object'],q.inputs['Vector']);w.append(q)
    mx=t.nodes.new('ShaderNodeMath');mx.operation='MAXIMUM';t.links.new(w[0].outputs['Fac'],mx.inputs[0]);t.links.new(w[1].outputs['Fac'],mx.inputs[1])
    g=t.nodes.new('ShaderNodeMath');g.operation='GREATER_THAN';g.inputs[1].default_value=.52;t.links.new(mx.outputs[0],g.inputs[0]);t.links.new(g.outputs[0],b.inputs['Alpha']);return m
W=.235;zb,zt=.56,.955;cy=.235
def back(u,v): # u -1..1, v 0..1
    w=W*(.86+.16*math.sin(v*2.6));return (u*w,cy+.045-.05*u*u-.035*math.sin(v*3.1)+.05*v,zb+(zt-zb)*v)
nu,nv=24,24;vs=[back(-1+2*x/nu,y/nv) for y in range(nv+1) for x in range(nu+1)];fs=[(y*(nu+1)+x,y*(nu+1)+x+1,(y+1)*(nu+1)+x+1,(y+1)*(nu+1)+x) for y in range(nv) for x in range(nu)]
me=bpy.data.meshes.new('mb');me.from_pydata(vs,[],fs);link(me,'mb',meshmat())
rim=[back(-1,v) for v in np.linspace(0,1,9)]+[back(u,1) for u in np.linspace(-.8,.8,7)]+[back(1,v) for v in np.linspace(1,0,9)]+[back(u,0) for u in np.linspace(.8,-.8,5)]
tube(rim,.0125,black,closed=True);tube([(0,cy+.10,zb-.12),(0,cy+.105,.66),(0,cy+.09,.80),(0,cy+.07,.87)],.018,black)
for v in (.35,.72): tube([(x*1.0,y+.012,z) for x,y,z in (back(u,v) for u in np.linspace(-1,1,9))],.008,black)
box((0,-.02,.475),(.50,.48,.075),black,bev=.03)
for s in (1,-1): tube([(s*.25,.06,.47),(s*.315,.06,.50),(s*.32,.05,.66)],.013,black);box((s*.32,-.02,.675),(.075,.25,.028),cush,bev=.012)
cyl((0,-.02,.1),(0,-.02,.45),.025,metal)
# ---------- desk
box((0,-.74,.72),(4.6,.80,.04),wood,bev=.004)
for x in (-1.9,1.9): box((x,-.74,.35),(.06,.7,.70),frame)
kz=.748;box((0,-.60,kz),(.44,.135,.014),black,bev=.004)
for rr in range(5):
    for cc in range(15): box((-.196+cc*.028,-.65+rr*.025,kz+.010),(.0245,.0215,.007),keys,bev=.002)
ball((-.33,-.60,.752),.033,black,s=(.95,1.6,.55))
mx=-.52;my=-.66
me=bpy.data.meshes.new('mug');pr=[(.0,.742),(.030,.742),(.037,.748),(.0395,.80),(.0405,.842),(.0385,.843),(.037,.80),(.034,.752),(0,.750)];n_=48
me.from_pydata([(mx+r*math.cos(t),my+r*math.sin(t),z) for r,z in pr for t in np.linspace(0,2*math.pi,n_,endpoint=False)],[],[(k*n_+j,k*n_+(j+1)%n_,(k+1)*n_+(j+1)%n_,(k+1)*n_+j) for k in range(len(pr)-1) for j in range(n_)]);link(me,'mug',ceramic)
tube([(mx-.037,my,.825),(mx-.066,my,.826),(mx-.070,my,.795),(mx-.058,my,.766),(mx-.036,my,.764)],.0055,ceramic)
cyl((mx,my,.80),(mx,my,.829),.0372,M('coffee',(.02,.008,.003),.08))
for z,(w,d_,h_),cl,ro in ((.754,(.21,.15,.026),(.22,.05,.035),4),(.776,(.19,.14,.018),(.05,.10,.12),-7),(.794,(.175,.13,.016),(.42,.36,.26),9)):
    box((0,0,0),(w,d_,h_),M('bk',cl,.7),bev=.003,M_=Matrix.Translation((.72,-.72,z))@Matrix.Rotation(math.radians(ro),4,'Z'))
# lamp
lx=1.28;cyl((lx,-.80,.74),(lx,-.80,.757),.085,black);cyl((lx,-.80,.75),(lx+.07,-.80,1.05),.007,metal);cyl((lx+.07,-.80,1.05),(lx-.14,-.77,1.30),.007,metal);ball((lx+.07,-.80,1.05),.014,black)
hp=Vector((lx-.14,-.77,1.30));hdv=Vector((-.45,.10,-1)).normalized();cyl(hp-hdv*.03,hp+hdv*.09,.022,black,r2=.075)
# ---------- screens: frames only, the picture shows through
def sx(px): return -(px-600)/250
def sz(py): return 1.66-(py-320)/250
SY=-2.7
SCR={'c':(362,212,476,216),'l':(112,246,226,178),'r':(862,246,226,178)}
for k_,(x,y,w,h_) in SCR.items():
    x0,x1,z1,z0=sx(x),sx(x+w),sz(y),sz(y+h_);cx,cz=(x0+x1)/2,(z0+z1)/2;W_,H_=abs(x0-x1),z1-z0;bz=.026
    for c_,s_ in (((cx,SY-.012,z1+bz/2),(W_+2*bz,.05,bz)),((cx,SY-.012,z0-bz/2),(W_+2*bz,.05,bz)),((x0+bz/2,SY-.012,cz),(bz,.05,H_)),((x1-bz/2,SY-.012,cz),(bz,.05,H_))): box(c_,s_,black,bev=.004)
    box((cx,SY-.012,z0/2-.02),(.07,.04,z0-.04),frame);box((cx,SY-.10,.015),(.6,.4,.02),frame)
# window wall
WY=-3.3
for x in (sx(350)*8/7,sx(850)*8/7,2.75,-2.75): box((x,WY,1.6),(.05,.10,3.4),frame)
box((0,WY,.06),(6,.14,.14),frame);box((0,WY,3.06),(6,.14,.10),frame)
box((0,-.5,-.02),(8,7.5,.04),floor,bev=0)
# ---------- dog on an upholstered stool
D=dog3d.build(mood);DX=Matrix.Translation((-.93 if mood!='asleep' else -.96,.10,.605))@Matrix.Rotation(math.radians(8),4,'Z')@Matrix.Scale(1.05,4)
box((-.96,.16,.56),(1.06,.58,.085),M('seat',(.055,.06,.075),.95,Sheen_Weight=.4),bev=.035)
for x in (-1.42,-.50):
    for y in (-.06,.38): cyl((x,y,.0),(x,y,.53),.014,wood)
def dg_(o): o.matrix_world=DX@o.matrix_world;return o
me=bpy.data.meshes.new('dog');me.from_pydata(D['V'].tolist(),[],D['F'].tolist());dg_(link(me,'dog',M('dskin',(.30,.145,.05),.9),'dog'))
gold=hairmat('gold',[(0,(.11,.034,.008)),(.28,(.28,.105,.026)),(.55,(.47,.215,.062)),(.80,(.64,.36,.135)),(1,(.78,.54,.27))],.34,.45)
dg_(hair('fur',D['P'],D['tone'],.00023,.00007,gold,'dog'))
fw,rt,up=(Vector(D[k_]) for k_ in('f','r','up'));RH=Matrix((fw,rt,up)).transposed().to_4x4()
for s,e in zip((1,-1),D['eyes']):
    if D['lie']:
        e=Vector(e);dg_(tube([e+fw*x_-up*z_-rt*s*.0015 for x_,z_ in ((-.013,.001),(-.007,.0045),(0,.0058),(.007,.0045),(.012,.0015))],.0017,nosem,'dog'));continue
    dg_(ball(Vector(e)-rt*s*.0045-fw*.002,.0125,eyem,'dog'))
    LL=D['L'];dg_(tube([*[tuple(Vector(e)+fw*(.0125*math.cos(t))+up*(.0088*math.sin(t))+rt*s*(.0022-.004*math.cos(t))) for t in np.linspace(0,2*math.pi,10,endpoint=False)]],.0014,nosem,'dog',True))
nz=Vector(D['nose']);dg_(ball(nz-fw*.004,.0152,nosem,'dog',(.85,1.12,.86),RH))
for s in (1,-1): dg_(ball(nz+fw*.0078+rt*s*.0068-up*.002,.0036,dark,'dog',(1,1,1.3),RH))
if mood!='asleep':
    j=D['jaw'];LL=D['L']
    for y_ in np.linspace(-.007,.007,5): dg_(tube([LL(.07,y_,-.034-j*.35),LL(.115,y_*1.1,-.033-j*.45),LL(.142,y_*1.2,-.037-j*.6),LL(.153,y_*1.1,-.052-j*.8),LL(.155,y_*.8,-.066-j)],.0042,tongue,'dog'))
    for s in (1,-1): dg_(tube([LL(.055,s*.031,-.026),LL(.09,s*.029,-.031),LL(.125,s*.024,-.031),LL(.155,s*.017,-.026),LL(.170,s*.006,-.024)],.0022,nosem,'dog'))
# collar
nk=Vector((.006,-.115,.535));ax_=Vector((.05,-.12,1)).normalized();e1=ax_.orthogonal().normalized();e2=ax_.cross(e1)
None if D['lie'] else dg_(tube([nk+e1*math.cos(t)*.101+e2*math.sin(t)*.101 for t in np.linspace(0,2*math.pi,20,endpoint=False)],.0105,leather,'dog',True))
# ---------- light
LG={'night':dict(sky=(.10,.16,.38),s=.16,win=26,key=34,scr=1.0,lamp=9),'day':dict(sky=(.62,.78,1.0),s=.85,win=130,key=26,scr=.6,lamp=0),'warm':dict(sky=(.95,.52,.40),s=.34,win=55,key=18,scr=.85,lamp=6)}[light]
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(*LG['sky'],1);bg.inputs[1].default_value=LG['s']
def area(p,target,size,e,c,sy=None):
    l=bpy.data.lights.new('a','AREA');l.energy=e;l.color=c;l.size=size
    if sy: l.shape='RECTANGLE';l.size_y=sy
    o=bpy.data.objects.new('a',l);col.objects.link(o);o.location=p;o.rotation_euler=(Vector(target)-Vector(p)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;return o
sc_c=(1,.10,.13) if mood=='panic' else (.38,.78,1)
for k_,(x,y,w_,h_) in SCR.items():
    p=(sx(x+w_/2),SY+.03,sz(y+h_/2));area(p,(p[0],p[1]+1,p[2]),w_/250,(46 if k_=='c' else 20)*LG['scr'],sc_c,h_/250)
area((0,WY+.05,1.9),(0,0,1.0),5,LG['win'],LG['sky'],2.4)
area((1.9,2.6,2.9),(-.2,-.1,1.0),1.4,LG['key'],(1,.80,.60))
area((-2.6,-1.6,2.3),(-.8,0,1.0),.7,LG['key']*1.1,sc_c);area((2.4,-1.7,2.3),(.1,0,1.1),.7,LG['key']*.9,(1,.72,.45) if light!='day' else (1,.95,.88));area((-2.2,1.2,2.4),(-.9,.1,1.0),.8,LG['key']*.55,(.62,.76,1))
if LG['lamp'] and mood!='asleep':
    l=bpy.data.lights.new('s','SPOT');l.energy=LG['lamp']*4;l.color=(1,.66,.33);l.spot_size=2.0;l.spot_blend=.6;l.shadow_soft_size=.03;o=bpy.data.objects.new('s',l);col.objects.link(o);o.location=hp+hdv*.07;o.rotation_euler=hdv.to_track_quat('-Z','Y').to_euler();o.visible_camera=False
    bulb=M('bulb',(1,.8,.5));bb=bulb.node_tree.nodes['Principled BSDF'];bb.inputs['Emission Color'].default_value=(1,.72,.40,1);bb.inputs['Emission Strength'].default_value=9;ball(hp+hdv*.066,.03,bulb)
# ---------- camera + render
c=bpy.data.cameras.new('c');c.sensor_width=36;c.lens=52.5;c.shift_y=-80/1200;o=bpy.data.objects.new('c',c);col.objects.link(o);o.location=(0,4.3,1.66);o.rotation_euler=(math.radians(90),0,math.radians(180));sc.camera=o
r=sc.render;r.engine='CYCLES';r.resolution_x=1200;r.resolution_y=800;r.resolution_percentage=int(scale*100);r.film_transparent=True;r.image_settings.file_format='PNG';r.image_settings.color_mode='RGBA'
cy_=sc.cycles;cy_.samples=spp;cy_.use_denoising=True;cy_.max_bounces=6;cy_.transparent_max_bounces=16;cy_.use_adaptive_sampling=True;cy_.adaptive_threshold=.02;cy_.sample_clamp_indirect=3
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.35
bpy.context.view_layer.update()
def smooth(x,a,b): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def getco(o):
    me=o.data
    if o.type=='CURVES': a_=me.attributes['position'].data;v=np.empty(len(a_)*3,np.float32);a_.foreach_get('vector',v)
    elif o.type=='CURVE': v=np.array([p.co[:3] for s_ in me.splines for p in s_.points],np.float32).ravel()
    else: v=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v)
    v=v.reshape(-1,3).astype(float);m=np.array(o.matrix_world);return v@m[:3,:3].T+m[:3,3]
def setco(o,w):
    m=np.linalg.inv(np.array(o.matrix_world));v=(w@m[:3,:3].T+m[:3,3]).astype(np.float32);me=o.data
    if o.type=='CURVES': me.attributes['position'].data.foreach_set('vector',v.ravel())
    elif o.type=='CURVE':
        i_=0
        for s_ in me.splines:
            for p in s_.points: p.co=(*v[i_],1);i_+=1
    else: me.vertices.foreach_set('co',v.ravel());me.update()
    o.data.update_tag()
ORIG={o:getco(o) for g in ('man','dog') for o in groups[g]}
def rotabout(P,piv,axis,ang):  # ang per point
    ax=np.array(axis,float);ax/=np.linalg.norm(ax);q=P-piv;c_,s_=np.cos(ang)[:,None],np.sin(ang)[:,None];return piv+q*c_+np.cross(ax,q)*s_+np.outer(q@ax,ax)*(1-c_)
dm=np.array(DX);dw=lambda p:dm[:3,:3]@np.array(p)+dm[:3,3];NK,TL=dw(D['nk']),dw(D['tail0']);hd_=np.array(sc['head'])
def pose(ph,wh='both'):
    s_=math.sin(ph)
    for o in groups['dog']:
        if wh=='man': break
        P=ORIG[o].copy();loc=(P-dm[:3,3])@np.linalg.inv(dm[:3,:3]).T
        if not D['lie']:
            wt=smooth(loc[:,1],.20,.30)*smooth(-loc[:,2],-.22,-.10)
            P=rotabout(P,TL,(0,.35,1),wt*math.radians((17 if mood!='panic' else 26)*s_))
            wn=smooth(loc[:,2],.47,.60);amp=(3.0,2.2) if mood!='panic' else (1.5,6.5)
            P=rotabout(P,NK,D['f'],wn*math.radians(amp[0]*s_));P=rotabout(P,NK,D['r'],wn*math.radians(amp[1]*s_))
            P[:,1]+=.0025*s_*smooth(loc[:,2],.15,.35)*(1-wn)
        else:
            br=np.exp(-((loc[:,0]+.03)/.17)**2)*smooth(loc[:,2],.05,.22);P[:,2]+=.0075*s_*br;P[:,1]+=.004*s_*br*np.sign(loc[:,1])
        setco(o,P)
    for o in groups['man']:
        if wh=='dog': break
        P=ORIG[o].copy();piv=np.array((0,hd_[1]+.02,hd_[2]-.10))
        if mood=='asleep': P[:,2]+=.006*s_*smooth(P[:,2],.80,1.05);
        else:
            w_=smooth(P[:,2],hd_[2]-.13,hd_[2]+.02)
            if mood=='panic': P=rotabout(P,piv,(0,0,1),w_*math.radians(3.2*s_));P=rotabout(P,piv,(0,1,0),w_*math.radians(1.5*s_))
            else: P=rotabout(P,piv,(0,1,0),w_*math.radians(3.2*s_));P=rotabout(P,piv,(1,0,0),w_*math.radians(2.2*abs(s_)))
        setco(o,P)
def shot(path_,b_=None):
    r.use_border=r.use_crop_to_border=bool(b_)
    if b_: r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=b_[0]/1200,b_[2]/1200,1-b_[3]/800,1-b_[1]/800
    r.filepath=path_;bpy.ops.render.render(write_still=True)
if layer=='all': shot(out)
elif layer=='frames':  # out is a prefix
    REG={'man':{'awake':(536,396,664,540),'panic':(420,360,780,620),'asleep':(440,432,760,680)}[mood],'dog':(860,432,1200,800)}
    shot(out+'_base.png')
    NF=5;cy_.samples=max(24,int(spp*.7))
    for w_ in ('dog','man'):
        for i_ in range(NF): pose(-math.pi/2+math.pi*i_/(NF-1),w_);shot(f'{out}_{w_}{i_}.png',REG[w_])
        pose(0,w_)
