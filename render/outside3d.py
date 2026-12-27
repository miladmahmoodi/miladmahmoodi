"""python3 outside3d.py PERIOD OUT : Ararat and Yerevan. Units: km. Camera looks along +Y."""
import bpy,sys,math,numpy as np
from mathutils import Vector
per,out=sys.argv[1:3];scale=float(sys.argv[3]) if len(sys.argv)>3 else 1.25
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;rng=np.random.default_rng(12)
C={'night':dict(sun=(.55,.66,1),e=.30,az=60,el=38,amb=(.10,.15,.33),a=.33,haze=(.026,.046,.115),far=62,lit=.20,em=3.0),
   'day':dict(sun=(1,.95,.87),e=3.6,az=70,el=36,amb=(.42,.62,1.0),a=.85,haze=(.52,.70,.88),far=62,lit=.0,em=0),
   'dusk':dict(sun=(1,.42,.22),e=3.2,az=84,el=9,amb=(.33,.25,.52),a=.55,haze=(.36,.155,.15),far=70,lit=.17,em=2.0),
   'dawn':dict(sun=(1,.60,.40),e=2.8,az=-84,el=9,amb=(.40,.36,.58),a=.62,haze=(.46,.30,.27),far=70,lit=.07,em=1.6)}[per]
# --- noise
def vnoise(x,y,seed):
    xi,yi=np.floor(x).astype(int),np.floor(y).astype(int);fx,fy=x-xi,y-yi;fx,fy=fx*fx*fx*(fx*(fx*6-15)+10),fy*fy*fy*(fy*(fy*6-15)+10)
    h=lambda a,b:((np.sin(a*127.1+b*311.7+seed*74.7)*43758.5453)%1)
    return (h(xi,yi)*(1-fx)+h(xi+1,yi)*fx)*(1-fy)+(h(xi,yi+1)*(1-fx)+h(xi+1,yi+1)*fx)*fy
def fbm(x,y,s,o=6,ridge=False):
    v=0;a=.5
    for i in range(o):
        n=vnoise(x,y,s+i);v=v+a*((1-abs(2*n-1))**2 if ridge else n);x,y=x*2.03+3.1,y*2.03+1.7;a*=.5
    return v
nx,ny=1300,520;X,Y=np.meshgrid(np.linspace(-26,28,nx),np.linspace(44,66,ny))
def cone(px,py,H,a,seed,dome):
    wx=X+.9*(fbm(X*.35,Y*.35,seed+40)-.5)*2;wy=Y+.9*(fbm(X*.35+9,Y*.35,seed+50)-.5)*2
    dx,dy=wx-px,(wy-py)*1.0;r_=np.hypot(dx,dy);th=np.arctan2(dy,dx)
    base=H*np.exp(-(np.sqrt(r_**2+dome**2)-dome)/a)
    g=0
    for k,am in ((9,.55),(21,.30),(47,.15)): g=g+am*(1-abs(2*vnoise((th+math.pi)*k/(2*math.pi)*1.0+fbm(X*.5,Y*.5,seed+k,3)*1.6,r_*.35,seed+k)-1))
    env=np.exp(-((r_-a*.75)/(a*.75))**2)
    return base-H*.15*env*g
Z=np.maximum(cone(4.6,55,8.4,6.0,1,2.0),cone(-7.3,54.5,6.1,3.9,7,.9))
Z=Z+.75*(fbm(X*.42,Y*.42,3,7,True)-.45)*np.clip(Z/2.2,.15,1)*np.clip(1.25-Z/9,.25,1)+.10*(fbm(X*2.2,Y*2.2,5,4)-.5)
_f=np.clip((Y-44.3)/7,0,1);Z=np.maximum((Z-.55)*_f*_f*(3-2*_f),-.03)
gy,gx=np.gradient(Z,Y[:,0],X[0]);slope=np.hypot(gx,gy);sn=np.clip((Z-(3.1+1.5*(fbm(X*.9,Y*.9,21,5)-.5)*2))/.55+.5,0,1)*np.clip((2.0-slope)/.6,0,1)
me=bpy.data.meshes.new('m');idx=np.arange(nx*ny).reshape(ny,nx);F=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4)
me.from_pydata(np.stack([X,Y,Z],-1).reshape(-1,3).tolist(),[],F.tolist());at=me.attributes.new('snow','FLOAT','POINT');at.data.foreach_set('value',sn.astype(np.float32).ravel())
for p in me.polygons: p.use_smooth=True
mt=bpy.data.objects.new('m',me);sc.collection.objects.link(mt)
def hazed(name,dens):
    """returns nodes, links, principled; final colour fades into haze with distance"""
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF'];o=t.nodes['Material Output'];b.inputs['Roughness'].default_value=.9
    cd=t.nodes.new('ShaderNodeCameraData');k=t.nodes.new('ShaderNodeMath');k.operation='MULTIPLY';k.inputs[1].default_value=-1/dens;t.links.new(cd.outputs['View Distance'],k.inputs[0])
    e=t.nodes.new('ShaderNodeMath');e.operation='EXPONENT';t.links.new(k.outputs[0],e.inputs[0]);em=t.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(*C['haze'],1)
    mx=t.nodes.new('ShaderNodeMixShader');t.links.new(e.outputs[0],mx.inputs[0]);t.links.new(em.outputs[0],mx.inputs[1]);t.links.new(b.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],o.inputs[0]);return m,t,b,k
m,t,b,k=hazed('mount',C['far']);a=t.nodes.new('ShaderNodeAttribute');a.attribute_name='snow';mc=t.nodes.new('ShaderNodeMix');mc.data_type='RGBA'
t.links.new(a.outputs['Fac'],mc.inputs['Factor']);mc.inputs['A'].default_value=(.105,.085,.075,1);mc.inputs['B'].default_value=(.86,.89,.95,1);t.links.new(mc.outputs['Result'],b.inputs['Base Color']);me.materials.append(m)
# more haze low down
g=t.nodes.new('ShaderNodeNewGeometry');sp=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(g.outputs['Position'],sp.inputs[0]);mr=t.nodes.new('ShaderNodeMapRange');mr.inputs['From Min'].default_value=0;mr.inputs['From Max'].default_value=5.5;mr.inputs['To Min'].default_value=-1.9/C['far'];mr.inputs['To Max'].default_value=-.10/C['far'];t.links.new(sp.outputs['Z'],mr.inputs[0]);t.links.new(mr.outputs[0],k.inputs[1])
# --- city
V=[];F=[];UV=[];CO=[];n=0
def block(x,y,w,d,h,rot,col,i):
    global n
    c,s=math.cos(rot),math.sin(rot);P=[(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)];P=[(x+c*a-s*b,y+s*a+c*b) for a,b in P]
    V.extend([(p[0],p[1],0) for p in P]+[(p[0],p[1],h) for p in P]);u0=i*37.0
    for j in range(4):
        L=(w,d,w,d)[j]*1000/3.2;k_=(j+1)%4;F.append((n+j,n+k_,n+4+k_,n+4+j));UV.extend([(u0+j*50,0),(u0+j*50+L,0),(u0+j*50+L,h*1000/3.1),(u0+j*50,h*1000/3.1)]);CO.append(col)
    F.append((n+4,n+5,n+6,n+7));UV.extend([(-1,-1)]*4);CO.append(tuple(v*.55 for v in col));n+=8
i=0
tuff=[(.42,.25,.19),(.50,.33,.24),(.55,.44,.35),(.44,.40,.37),(.58,.52,.46),(.35,.22,.19)]
y=.50
while y<9:
    st=.030+y*.009;xw=.42*y+.1;x=-xw
    while x<xw:
        w=rng.uniform(.018,.05);d=rng.uniform(.014,.03);h=rng.choice([.012,.016,.028,.032,.045],p=[.22,.26,.26,.18,.08])*rng.uniform(.9,1.12)
        h=min(h,.052)
        if rng.random()<.88: block(x+rng.uniform(-.006,.006),y+rng.uniform(-.008,.008),w,d,h,rng.choice([0,.12,-.2,1.57])+rng.normal()*.04,tuff[rng.integers(6)],i);i+=1
        x+=w+rng.uniform(.008,.022)*(1+y*.35)
    y+=st
cm=bpy.data.meshes.new('c');cm.from_pydata(V,[],F);ul=cm.uv_layers.new(name='UV');ul.data.foreach_set('uv',np.array(UV,np.float32).ravel())
ca=cm.attributes.new('wall','FLOAT_COLOR','FACE');ca.data.foreach_set('color',np.array([(*c,1) for c in CO],np.float32).ravel())
co_=bpy.data.objects.new('c',cm);sc.collection.objects.link(co_);print('buildings',i)
m,t,b,k=hazed('city',9 if per!='night' else 14);cm.materials.append(m);L=t.links.new;N=t.nodes.new
def math_(op,a,b_=None):
    q=N('ShaderNodeMath');q.operation=op
    for j,v in enumerate((a,b_)):
        if v is None: continue
        if isinstance(v,(int,float)): q.inputs[j].default_value=v
        else: L(v,q.inputs[j])
    return q.outputs[0]
uv=N('ShaderNodeUVMap');sp=N('ShaderNodeSeparateXYZ');L(uv.outputs[0],sp.inputs[0]);u,v=sp.outputs[0],sp.outputs[1]
fu,fv=math_('FRACT',u),math_('FRACT',v)
band=lambda q,lo,hi:math_('MULTIPLY',math_('GREATER_THAN',q,lo),math_('LESS_THAN',q,hi))
win=math_('MULTIPLY',math_('MULTIPLY',band(fu,.30,.72),band(fv,.28,.78)),math_('GREATER_THAN',v,0))
cx=N('ShaderNodeCombineXYZ');L(math_('FLOOR',u),cx.inputs[0]);L(math_('FLOOR',v),cx.inputs[1]);wn=N('ShaderNodeTexWhiteNoise');L(cx.outputs[0],wn.inputs['Vector'])
wa=N('ShaderNodeAttribute');wa.attribute_name='wall';mc=N('ShaderNodeMix');mc.data_type='RGBA';L(win,mc.inputs['Factor']);L(wa.outputs['Color'],mc.inputs['A']);mc.inputs['B'].default_value=(.03,.04,.055,1);L(mc.outputs['Result'],b.inputs['Base Color'])
if C['em']:
    lit=math_('MULTIPLY',win,math_('LESS_THAN',wn.outputs['Value'],C['lit']));r_=N('ShaderNodeValToRGB');e=r_.color_ramp.elements;e[0].color=(1,.50,.18,1);e[1].color=(.75,.86,1,1);e[1].position=1;x_=e.new(.7);x_.color=(1,.74,.42,1)
    s2=N('ShaderNodeSeparateColor');L(wn.outputs['Color'],s2.inputs[0]);L(s2.outputs[1],r_.inputs[0]);L(r_.outputs[0],b.inputs['Emission Color']);L(math_('MULTIPLY',math_('MULTIPLY',lit,C['em']),math_('ADD',s2.outputs[2],.25)),b.inputs['Emission Strength'])
m,t,b,k=hazed('ground',9 if per!='night' else 14);b.inputs['Base Color'].default_value=(.055,.052,.05,1)
if C['em']: b.inputs['Emission Color'].default_value=(1,.45,.15,1);b.inputs['Emission Strength'].default_value=.05*C['em']/2
bpy.ops.mesh.primitive_plane_add(size=1);gr=bpy.context.object;gr.scale=(120,72,1);gr.location=(0,36,-.0005);gr.data.materials.append(m)
if C['em']:  # street lamps
    P=[];Fq=[];k_=0
    for _ in range(5200):
        yy=.5*math.exp(rng.random()*3.0);xx=rng.uniform(-.42,.42)*yy;s_=.00055*(1+yy*.35);z=.009
        for dx,dz in ((-s_,-s_),(s_,-s_),(s_,s_),(-s_,s_)): P.append((xx+dx,yy,z+dz))
        Fq.append((k_,k_+1,k_+2,k_+3));k_+=4
    lm=bpy.data.meshes.new('l');lm.from_pydata(P,[],Fq);lo_=bpy.data.objects.new('l',lm);sc.collection.objects.link(lo_);mm=bpy.data.materials.new('l');mm.use_nodes=True;bb=mm.node_tree.nodes['Principled BSDF'];bb.inputs['Emission Color'].default_value=(1,.55,.22,1);bb.inputs['Emission Strength'].default_value=C['em']*1.6;lm.materials.append(mm)
# --- light
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(*C['amb'],1);bg.inputs[1].default_value=C['a']
s=bpy.data.lights.new('s','SUN');s.energy=C['e'];s.color=C['sun'];s.angle=.01;so=bpy.data.objects.new('s',s);sc.collection.objects.link(so)
az,el=math.radians(C['az']),math.radians(C['el']);d=Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)));so.rotation_euler=d.to_track_quat('Z','Y').to_euler()
c=bpy.data.cameras.new('c');c.lens=52.5;c.sensor_width=36;c.shift_y=-80/1200;c.clip_end=500;c.clip_start=.01;o=bpy.data.objects.new('c',c);sc.collection.objects.link(o);o.location=(0,0,.19);o.rotation_euler=(math.radians(90),0,0);sc.camera=o
r=sc.render;r.engine='CYCLES';r.resolution_x=1200;r.resolution_y=800;r.resolution_percentage=int(scale*100);r.film_transparent=True;r.image_settings.color_mode='RGBA';sc.cycles.samples=24;sc.cycles.use_denoising=False;sc.cycles.max_bounces=2;sc.cycles.diffuse_bounces=0;sc.cycles.sample_clamp_direct=8
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.3
r.filepath='/tmp/raw_'+per+'.png';bpy.ops.render.render(write_still=True)
# photographic finish: the room is in focus, the view is slightly not; lights bloom
import cv2
im=cv2.imread('/tmp/raw_'+per+'.png',cv2.IMREAD_UNCHANGED).astype(np.float32);A=im[...,3:]/255;rgb=im[...,:3]*A;k=scale
near=cv2.GaussianBlur(np.dstack([rgb,A]),(0,0),2.1*k);far=cv2.GaussianBlur(np.dstack([rgb,A]),(0,0),.75*k)
yy=np.arange(im.shape[0])[:,None,None]/k;t=np.clip((yy-318)/60,0,1);o=far*(1-t)+near*t
if C['em']:
    br=np.clip(rgb-(95 if per=='night' else 205),0,None);br[:int(322*k)]=0;o[...,:3]+=cv2.GaussianBlur(br,(0,0),5*k)*.9+cv2.GaussianBlur(br,(0,0),16*k)*.7
a_=np.clip(o[...,3:],1e-3,1);cv2.imwrite(out,np.dstack([np.clip(o[...,:3]/a_,0,255),np.clip(o[...,3],0,1)*255]).astype(np.uint8))
