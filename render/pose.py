"""python3 pose.py MOOD -> man_MOOD.blend : posed body + simulated sweatshirt + jeans"""
import bpy,sys,math,bmesh,random
from mathutils import Vector,Matrix,Euler
mood=sys.argv[1]
bpy.ops.wm.open_mainfile(filepath='human0.blend')
h=bpy.data.objects['Human'];rig=bpy.data.objects['Human.rig']
sc=bpy.context.scene
P=rig.pose.bones
drop=.40
_h=h.modifiers['Hide helpers'];_h.show_viewport=False
bpy.context.view_layer.update();_dg=bpy.context.evaluated_depsgraph_get();_m=h.evaluated_get(_dg).to_mesh()
RESTW=[(rig.matrix_world.inverted()@h.matrix_world@v.co).copy() for v in _m.vertices];_h.show_viewport=True
rig.location=(0,0,-drop)
bpy.context.view_layer.update()
def rot(b,x=0,y=0,z=0):
    """rotate about world axes through the bone head"""
    bpy.context.view_layer.update()
    pb=P[b];M=rig.matrix_world@pb.matrix;h0=M.translation.copy()
    R=Euler([math.radians(v) for v in (x,y,z)]).to_matrix().to_4x4()
    pb.matrix=rig.matrix_world.inverted()@(Matrix.Translation(h0)@R@Matrix.Translation(-h0)@M)
    bpy.context.view_layer.update()
def empty(p):
    e=bpy.data.objects.new('t',None);sc.collection.objects.link(e);e.location=p;return e
def ik(bone,target,pole,ang):
    c=P[bone].constraints.new('IK');c.target=empty(target);c.chain_count=2;c.pole_target=empty(pole);c.pole_angle=math.radians(ang)
# facing -Y; leaning forward = rotate +X (head moves to -Y)
lean={'awake':(5,4,3,8,4),'panic':(9,5,4,14,8),'asleep':(24,16,14,20,18)}[mood]
for b,a in zip(('spine_01','spine_02','spine_03','neck_01','head'),lean): rot(b,x=a)
if mood=='asleep': rot('head',z=-22,y=8); 
if mood=='panic':
    for s,n in ((1,'l'),(-1,'r')): rot('clavicle_'+n,y=-s*14)
def S(b): return rig.matrix_world@P[b].head
hd=S('head')
A={}
for s,n in ((1,'l'),(-1,'r')):
    ik('calf_'+n,(s*.17,-.42,.09),(s*.25,-1.5,.6),0)
    if mood=='awake': t=(s*.15,-.50,.80);p=(s*.62,.35,.72)
    elif mood=='panic': t=(s*.155,hd.y+.02,hd.z+.075);p=(s*1.2,hd.y-.25,hd.z-.28)
    else: t=(s*-.02,-.62-.03*s,.80);p=(s*.9,-.1,.65)
    ik('lowerarm_'+n,t,p,0);A[n]=(s,t,p)
# choose pole angles that bring elbow/knee toward the pole
for n,(s,t,p) in A.items():
    for bone,c in ((('lowerarm_'+n),P['lowerarm_'+n].constraints[0]),('calf_'+n,P['calf_'+n].constraints[0])):
        best=None
        for a in range(-180,180,10):
            c.pole_angle=math.radians(a);bpy.context.view_layer.update()
            d=(rig.matrix_world@P[bone].head-c.pole_target.location).length
            if best is None or d<best[0]: best=(d,a)
        c.pole_angle=math.radians(best[1])
bpy.context.view_layer.update()
for n,(s,t,p) in A.items():
    tip={'awake':(s*.10,-.70,.775),'panic':(s*.03,hd.y+.105,hd.z+.125),'asleep':(s*-.2,-.60,.79)}[mood]
    c=P['hand_'+n].constraints.new('DAMPED_TRACK');c.target=empty(tip);c.track_axis='TRACK_Y'
bpy.context.view_layer.update()
print('head',S('head'),'elbow',S('lowerarm_l'),'wrist',S('hand_l'),'mid',S('middle_01_l'),'idx',S('index_01_l'),'pinky',S('pinky_01_l'))
if mood!='asleep':
  for s,n in ((1,'l'),(-1,'r')):  # palm roll: spread index/pinky the right way
    best=None;b='hand_'+n;c0=P[b].constraints[0]
    P[b].rotation_mode='AXIS_ANGLE'
    for a in range(-180,180,10):
        P[b].rotation_axis_angle=(math.radians(a),0,1,0);bpy.context.view_layer.update()
        i=S('index_01_'+n);k=S('pinky_01_'+n);w=S(b);nrm=(i-w).cross(k-w)*s;nrm.normalize()
        f=S('middle_03_'+n)-w
        want=Vector((0,0,-1)) if mood=='awake' else (hd+Vector((0,.02,.10))-(w+f*.6)).normalized()
        # palm side: fingers curl toward the palm
        palm=(S('middle_03_'+n)-S('middle_01_'+n)); m=(S('middle_01_'+n)-w).normalized(); palm=(palm-m*palm.dot(m)).normalized()
        v=palm.dot(want)
        if best is None or v>best[0]: best=(v,a)
    P[b].rotation_axis_angle=(math.radians(best[1]),0,1,0);print(n,'palm',best)
bpy.context.view_layer.update()
if mood=='panic':
  for n in 'lr':
    for f in ('index','middle','ring','pinky'):
      for j,a in ((1,8),(2,14),(3,10)):
        pb=P[f'{f}_0{j}_{n}'];pb.rotation_mode='XYZ'
# bake to static mesh
h.modifiers['Hide helpers'].show_viewport=False
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
me=bpy.data.meshes.new_from_object(h.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg);me.transform(h.matrix_world)
names={g.name:g.index for g in h.vertex_groups}
at=me.attributes.new('rest','FLOAT_VECTOR','POINT')
for i,v in enumerate(h.data.vertices): at.data[i].vector=RESTW[i]
HM=rig.matrix_world@P['head'].matrix@rig.data.bones['head'].matrix_local.inverted()
import json
rest=h.data.vertices
def sub(name,keep):
    m2=me.copy();ob=bpy.data.objects.new(name,m2);sc.collection.objects.link(ob)
    for g in h.vertex_groups: 
        if g.name not in ob.vertex_groups: ob.vertex_groups.new(name=g.name)
    bm=bmesh.new();bm.from_mesh(m2);dl=bm.verts.layers.deform.active;bm.verts.ensure_lookup_table()
    dead=[v for v in bm.verts if not keep(v[dl],rest[v.index].co)]
    bmesh.ops.delete(bm,geom=dead,context='VERTS');bm.to_mesh(m2);bm.free();return ob
body=sub('Body',lambda w,c:names['body'] in w)
# REST coordinates decide where garments end (T/A pose, metres)
wr=.505
def top(w,c): return names['helper-tights'] in w and c.z>.93 and not(c.z>1.505 and abs(c.x)<.12) and abs(c.x)<wr
def legs(w,c): return names['helper-tights'] in w and c.z<1.0 and abs(c.x)<.3 and c.z>.08
shirt=sub('Shirt',top);jeans=sub('Jeans',legs)
keep={body.name,shirt.name,jeans.name}
for o in list(bpy.data.objects):
    if o.name not in keep: bpy.data.objects.remove(o,do_unlink=True)
for o,inf,cuts in ((shirt,.024,1),(jeans,.012,1)):
    for md in list(o.modifiers): o.modifiers.remove(md)
    bpy.context.view_layer.objects.active=o
    d=o.modifiers.new('s','SUBSURF');d.levels=cuts;bpy.ops.object.modifier_apply(modifier='s')
    m=o.data
    for v in m.vertices: v.co+=v.normal*inf
# cloth
col=body.modifiers.new('c','COLLISION');body.collision.thickness_outer=.004;body.collision.cloth_friction=12
# table collider
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,-.74,.72));tb=bpy.context.object;tb.scale=(2.4,.8,.04);tb.modifiers.new('c','COLLISION')
g=shirt.vertex_groups.new(name='pin')
bm=bmesh.new();bm.from_mesh(shirt.data);bnd=[v.index for v in bm.verts if v.is_boundary and v.co.z>.85];bm.free()
hz=max(v.co.z for v in shirt.data.vertices)
nk=[i for i in bnd if (shirt.data.vertices[i].co-hd).length<.24]
cf=[i for i in bnd if i not in nk]
g.add(nk,1,'ADD');g.add(cf,1,'ADD');print('pins',len(nk),len(cf),len(shirt.data.vertices))
cl=shirt.modifiers.new('cloth','CLOTH');s=cl.settings
s.quality=6;s.mass=.35;s.tension_stiffness=18;s.compression_stiffness=12;s.shear_stiffness=8;s.bending_stiffness=3.5;s.vertex_group_mass='pin';s.shrink_min=-.03;s.air_damping=3
cl.collision_settings.use_self_collision=True;cl.collision_settings.self_distance_min=.006;cl.collision_settings.distance_min=.004;cl.collision_settings.collision_quality=2
sc.frame_start=1;sc.frame_end=45;cl.point_cache.frame_end=45
for f in range(1,46): sc.frame_set(f);bpy.context.view_layer.update()
bpy.context.view_layer.objects.active=shirt
bpy.ops.object.modifier_apply(modifier='cloth')
body.modifiers.clear();bpy.data.objects.remove(tb)
for o,th in ((shirt,.0035),(jeans,.003)):
    md=o.modifiers.new('sm','SMOOTH');md.factor=.5;md.iterations=3
    md=o.modifiers.new('so','SOLIDIFY');md.thickness=th;md.offset=1
    md=o.modifiers.new('su','SUBSURF');md.levels=md.render_levels=2
b=body.modifiers.new('su','SUBSURF');b.levels=b.render_levels=2
for o in (body,shirt,jeans):
    for p in o.data.polygons: p.use_smooth=True
sc['head']=list(hd);sc['HM']=[x for r in HM for x in r]
bpy.ops.wm.save_as_mainfile(filepath=f'man_{mood}.blend')
