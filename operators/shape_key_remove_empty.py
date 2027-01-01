import bpy

from .. import core
from .. import memory


class OBJECT_OT_skp_shape_key_remove_empty(bpy.types.Operator):
    bl_idname = 'object.skp_shape_key_remove_empty'
    bl_label = core.strings['operators.ShapeKeyRemoveEmpty.bl_label']
    bl_description = core.strings['operators.ShapeKeyRemoveEmpty.bl_description']
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.object
        return bool(obj and obj.type == 'MESH' and obj.mode == 'OBJECT'
                    and obj.data.shape_keys and len(obj.data.shape_keys.key_blocks) > 1
                    and bpy.ops.object.shape_key_remove.poll())

    def execute(self, context):
        obj = context.object
        empty = core.key.find_empty_names(obj)
        if not empty:
            self.report({'INFO'}, core.strings['operators.ShapeKeyRemoveEmpty.report[Removed %s]'] % 0)
            return {'FINISHED'}

        removed = set(empty)
        shape_keys = obj.data.shape_keys
        key_blocks = shape_keys.key_blocks
        props = shape_keys.shape_keys_plus
        active_name = obj.active_shape_key.name
        active_index = obj.active_shape_key_index
        selections = [key_blocks[index].name for index in core.key.get_selected_indices()
                      if 0 < index < len(key_blocks)]
        anchor_name = props.select_anchor_name
        if not anchor_name and 0 < props.select_anchor < len(key_blocks):
            anchor_name = key_blocks[props.select_anchor].name

        # Capture the hierarchy before deletion changes the meaning of folder child counts.
        tree = memory.tree()

        def prune(branch):
            result = []
            for item in branch:
                if isinstance(item, list):
                    result.append([item[0]] + prune(item[1:]))
                elif item not in removed:
                    result.append(item)
            return result

        tree.tree = prune(tree.tree)
        tree.forget()
        hidden = core.utils.hide(obj)
        try:
            props.selections.clear()
            for name in reversed(empty):
                # Blender also removes the deleted key's animation and repairs relative-key links.
                obj.shape_key_remove(key_blocks[name])
            # The surviving order already matches the pruned tree; apply refreshes folder counts.
            tree.apply()
        finally:
            core.key.reselect(selections)
            obj.active_shape_key_index = (key_blocks.find(active_name) if active_name in key_blocks
                                          else min(active_index, len(key_blocks) - 1))
            props.select_anchor_name = anchor_name if anchor_name in key_blocks else ""
            props.select_anchor = key_blocks.find(props.select_anchor_name) if props.select_anchor_name else -1
            core.utils.show(hidden)

        memory.changed()
        self.report({'INFO'}, core.strings['operators.ShapeKeyRemoveEmpty.report[Removed %s]'] % len(empty))
        return {'FINISHED'}
