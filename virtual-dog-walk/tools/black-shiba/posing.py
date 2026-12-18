"""Optional wrist/hock IK targets on the editable rig. Neutral pose uses FK."""
import bpy
from mathutils import Vector

def ensure_foot_drivers(rig):
    """Reconnect existing IK controls in an older saved character if needed."""
    data=rig.animation_data_create()
    for b in rig.pose.bones:
        for constraint in b.constraints:
            if constraint.type!='IK' or not constraint.subtarget.startswith('IK.'):
                continue
            path=constraint.path_from_id("influence")
            if data.drivers.find(path):
                continue
            driver=constraint.driver_add("influence").driver
            driver.type='AVERAGE'
            prop=driver.variables.new()
            prop.name='influence'
            prop.type='SINGLE_PROP'
            prop.targets[0].id=rig
            prop.targets[0].data_path='["'+constraint.subtarget+'"]'
    rig.update_tag()
    bpy.context.view_layer.update()

def add_foot_targets(rig):
    data=rig.data
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode="EDIT")
    setups=[]
    for suffix in [".L",".R"]:
        for label,link in [("Front","Forearm"),("Hind","Shin")]:
            name="IK."+label+suffix
            driven=data.edit_bones[link+suffix]
            ctrl=data.edit_bones.new(name)
            ctrl.head=driven.tail.copy();ctrl.tail=ctrl.head+Vector((0,-.04,0))
            ctrl.use_deform=False;ctrl.parent=data.edit_bones["Root"]
            setups.append((name,link+suffix))
    bpy.ops.object.mode_set(mode="OBJECT")
    collection=data.collections.new("Foot IK targets")
    for name,link in setups:
        ctrl=data.bones[name]
        for coll in list(ctrl.collections):coll.unassign(ctrl)
        collection.assign(ctrl)
        ctrl.color.palette="THEME04"
        rig[name]=0.0
        rig.id_properties_ui(name).update(min=0,max=1,default=0,
            description="0 for FK; 1 to place the wrist or hock with this IK target")
        con=rig.pose.bones[link].constraints.new("IK")
        con.name="Foot placement";con.target=rig;con.subtarget=name
        con.chain_count=2;con.use_stretch=False
        drv=con.driver_add("influence").driver
        drv.type="AVERAGE"
        prop=drv.variables.new();prop.name="influence";prop.type="SINGLE_PROP"
        prop.targets[0].id=rig;prop.targets[0].data_path='["'+name+'"]'
    # Exercise the actual constraints, then return all four limbs to FK.
    for name,link in setups:
        rig[name]=1.0;rig.update_tag();bpy.context.view_layer.update()
        ctrl=rig.pose.bones[name];m=ctrl.matrix.copy();m.translation.z+=.022
        ctrl.matrix=m
        bpy.context.view_layer.update()
        delta=(rig.pose.bones[link].tail-ctrl.head).length
        assert delta<.0015, (name,delta)
        ctrl.matrix_basis.identity()
        ctrl.location=(0,0,0);rig[name]=0.0;rig.update_tag();bpy.context.view_layer.update()
