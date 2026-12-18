"""Blender background import of the adapted shot into the dedicated role copy."""
import bpy,json,shutil
from pathlib import Path
here=Path(__file__).resolve().parent
role=here.parents[3]/'人物库/角色/李徵-汝水夜半-v1'
book=here.parents[1]/'stories/sangetsuki-long'
info=json.loads((role/'角色.json').read_text())
assert info['名称']==role.name and info['基准']=='v1'
variant=json.loads((here/'variant.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=30
bpy.ops.import_scene.gltf(filepath=str(book/variant['model']))
actor=bpy.data.objects['RiverLi']
keep={actor,*actor.children_recursive}
assert len(keep)==15
for obj in list(scene.objects):
    if obj not in keep:bpy.data.objects.remove(obj,do_unlink=True)
scene.frame_start=0
scene.frame_end=750
scene.frame_set(63)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(role/'人物.blend'))
shutil.copyfile(book/'media/9e367c1928c47ec5dc22ca0901f83aa1edaf15811569ba910ee7781d1d83e7a0.png',role/'设定图.png')
info.update(状态='汝水夜半单镜头副本，待审',体型='V0.8 RiverLi 原比例',腰高与身高='沿用原模型，身高约 7 cm',服装与面料='浅灰寝衣，分件网格及卧姿形变，无布料模拟',
    动作差异=['惊醒、起身推门、循声、两段跃溪、撑地爬行。专用脚本在 diorama-book/studio/riverside，不使用蓝袍通用动作。'],
    额外碰撞对=['原床、门扇、寒舍陈设及屋顶'],人工复核={'循声渡溪':'浏览器关键姿态抽查，待审'},模型=variant)
(role/'角色.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')
