"""Generate a shared Rigify layout while preserving individual actions."""
import bpy


def upgrade(scene):
    if not hasattr(bpy.types.PoseBone, 'rigify_type'):
        raise ValueError('Enable Rigify in Blender Preferences or turn off Rigify controls.')
    actors=[o for o in scene.objects if o.type=='ARMATURE' and o.name.startswith('Rig • ')]
    template=actors[0].copy()
    template.data=actors[0].data.copy()
    template.animation_data_clear()
    template.parent=None
    template.name='metarig • RhythmScape'
    scene.collection.objects.link(template)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=template
    template.select_set(True)
    controls=template.data.collections.new('Performance')
    controls.rigify_ui_row=1
    for bone in template.pose.bones:
        bone.matrix_basis.identity()
        bone.rigify_type='basic.raw_copy'
        controls.assign(bone.bone)
    bpy.ops.pose.rigify_generate()
    target=template.data.rigify_target_rig
    layout=target.data
    for source in template.data.bones:
        bone=layout.bones[source.name]
        bone.use_deform=True
        if source.parent and bone.parent!=layout.bones[source.parent.name]:
            raise ValueError('Rigify changed the finger or toe hierarchy')
    layout.display_type='STICK'
    for actor in actors:
        old=actor.data
        actor.data=layout
        actor['rs_rig']='Rigify basic.raw_copy'
        if not old.users:
            bpy.data.armatures.remove(old)
    for obj in (template,target):
        obj.hide_render=True
        obj.hide_set(True)
    bpy.context.view_layer.objects.active=actors[12]
    actors[12].select_set(True)
