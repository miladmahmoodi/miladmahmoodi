import bpy,sys,math,addon_utils
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
m=addon_utils.enable("bl_ext.user_default.mpfb",default_set=True)
from bl_ext.user_default.mpfb.services import HumanService,TargetService
info=TargetService.get_default_macro_info_dict()
info.update(gender=1.0,age=.5,muscle=.47,weight=.44,height=.55,proportions=.6)
info['race']=dict(asian=0,caucasian=1,african=0)
h=HumanService.create_human(macro_detail_dict=info)
rig=HumanService.add_builtin_rig(h,"game_engine")
print(h.dimensions[:],rig.name); 
for b in rig.data.bones: print(b.name,[round(v,2) for v in b.head_local],[round(v,2) for v in b.tail_local])
print([g.name for g in h.vertex_groups][:80]); print([x.name for x in h.modifiers])
bpy.ops.wm.save_as_mainfile(filepath='human0.blend')
