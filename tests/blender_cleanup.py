"""Run with blender --background --factory-startup --python tests/blender_cleanup.py."""
import importlib.util
from pathlib import Path
import sys
from types import MethodType, SimpleNamespace
import unittest

import bpy


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = 'facial_shapekeys_cleanup_test'
spec = importlib.util.spec_from_file_location(
    PACKAGE, ROOT / '__init__.py', submodule_search_locations=[str(ROOT)])
addon = importlib.util.module_from_spec(spec)
sys.modules[PACKAGE] = addon
spec.loader.exec_module(addon)
bpy.context.preferences.addons.new().module = PACKAGE
addon.register()


class RecordedLayout:
    def __init__(self, records=None):
        self.records = records if records is not None else []

    def row(self, **kwargs):
        return RecordedLayout(self.records)

    column = row
    box = row
    split = row

    def operator(self, operator, **kwargs):
        self.records.append(('operator', operator, kwargs))
        return SimpleNamespace()

    operator_menu_hold = operator

    def record(self, **kwargs):
        self.records.append(('item', kwargs))

    prop = record
    label = record
    menu = record
    prop_menu_enum = record
    prop_search = record
    template_list = record

    def separator(self):
        self.records.append(('separator',))


class CleanupTests(unittest.TestCase):
    def setUp(self):
        for obj in list(bpy.data.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        mesh = bpy.data.meshes.new('CleanupMesh')
        mesh.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [])
        self.obj = bpy.data.objects.new('CleanupMesh', mesh)
        bpy.context.collection.objects.link(self.obj)
        bpy.context.view_layer.update()
        self.obj.select_set(True)
        bpy.context.view_layer.objects.active = self.obj
        addon.memory.frame = {}
        addon.memory.tree.active = None
        addon.core.settings = bpy.context.scene.shape_keys_plus

    @property
    def keys(self):
        return self.obj.data.shape_keys.key_blocks

    @property
    def props(self):
        return self.obj.data.shape_keys.shape_keys_plus

    def make_tree(self, branch):
        for item in branch:
            folder = isinstance(item, list)
            key = self.obj.shape_key_add(name=item[0] if folder else item, from_mix=False)
            if folder:
                key.vertex_group = addon.core.folder.generate(children=len(item) - 1)
                self.make_tree(item[1:])

    def deform(self, name, amount=1.0, vertex=0):
        self.keys[name].data[vertex].co.z += amount

    def check(self, *names):
        for name in names:
            self.assertEqual(bpy.ops.object.skp_shape_key_select(
                mode='TOGGLE', index=self.keys.find(name)), {'FINISHED'})

    def clean(self):
        self.assertEqual(bpy.ops.object.skp_shape_key_remove_empty(), {'FINISHED'})

    def assert_tree(self, expected):
        self.assertEqual(addon.memory.tree().tree, expected)
        self.assertEqual(list(self.keys.keys()), addon.core.utils.flatten(expected))

    def assert_selected(self, *names):
        self.assertEqual(set(key.name for key in addon.core.key.get_selected()), set(names))
        self.assertEqual(len(self.props.selections), len(names))

    def test_removes_all_empty_keys_and_checks_every_vertex(self):
        self.make_tree(['Basis', 'EmptyA', 'LastVertexMoves', 'EmptyB', 'FirstVertexMoves'])
        self.deform('LastVertexMoves', vertex=2)
        self.deform('FirstVertexMoves')
        self.clean()
        self.assert_tree(['Basis', 'LastVertexMoves', 'FirstVertexMoves'])
        self.assertEqual(self.keys['LastVertexMoves'].data[2].co.z, 1)

    def test_threshold_uses_per_vertex_distance_including_all_three_axes(self):
        self.make_tree(['Basis', 'Below', 'AtThreshold', 'Above', 'Diagonal', 'Negative'])
        self.deform('Below', 0.5e-9)
        self.deform('AtThreshold', 1e-9)
        self.deform('Above', 1.01e-9)
        self.keys['Diagonal'].data[0].co[:] = (0.8e-9, 0.8e-9, 0.8e-9)
        self.deform('Negative', -1.01e-9)
        self.clean()
        self.assert_tree(['Basis', 'Above', 'Diagonal', 'Negative'])

    def test_compares_against_actual_basis_not_mesh_or_active_key(self):
        self.make_tree(['Foundation', 'CopyOfBasis', 'SameAsMesh'])
        self.keys['Foundation'].data[0].co.x = 2
        self.keys['CopyOfBasis'].data[0].co.x = 2
        self.obj.active_shape_key_index = 2
        self.clean()
        self.assert_tree(['Foundation', 'SameAsMesh'])
        self.assertEqual(self.obj.data.shape_keys.reference_key.name, 'Foundation')
        self.assertEqual(self.keys['Foundation'].data[0].co.x, 2)

    def test_nested_folders_keep_membership_and_newly_empty_folders(self):
        self.make_tree(['Basis', ['Face', 'EmptyA', ['Eyes', 'blink', 'EmptyB',
                        ['EmptyNested', 'EmptyC']], 'smile', 'EmptyD'],
                        ['AllEmpty', 'EmptyE'], ['InitiallyEmpty'], 'EmptyRoot', 'root'])
        for name in ('blink', 'smile', 'root'):
            self.deform(name)
        self.keys['Face'].vertex_group = addon.core.folder.generate(children=4, expand=0, icons=-8)
        self.keys['Eyes'].vertex_group = addon.core.folder.generate(children=3, expand=1, icons=3)
        self.clean()
        self.assert_tree(['Basis', ['Face', ['Eyes', 'blink', ['EmptyNested']], 'smile'],
                          ['AllEmpty'], ['InitiallyEmpty'], 'root'])
        self.assertEqual(self.keys['Face'].vertex_group, 'SKP.C2.E0.I-8')
        self.assertEqual(self.keys['Eyes'].vertex_group, 'SKP.C2.E1.I3')
        for name in ('EmptyNested', 'AllEmpty', 'InitiallyEmpty'):
            self.assertEqual(addon.core.folder.get_block_value(self.keys[name], 'children'), 0)
        self.assertEqual(addon.memory.tree.active.tree, addon.memory.tree().tree)

    def test_all_normal_keys_can_be_removed_without_removing_basis(self):
        self.make_tree(['Basis', 'EmptyA', 'EmptyB'])
        self.clean()
        self.assertIsNotNone(self.obj.data.shape_keys)
        self.assert_tree(['Basis'])
        self.assertFalse(bpy.ops.object.skp_shape_key_remove_empty.poll())

    def test_folder_keys_are_retained_even_if_their_geometry_was_edited(self):
        self.make_tree(['Basis', ['EmptyFolder'], ['EditedFolder', 'Empty']])
        self.deform('EditedFolder')
        self.clean()
        self.assert_tree(['Basis', ['EmptyFolder'], ['EditedFolder']])

    def test_checkbox_selection_mute_and_slider_values_do_not_restrict_cleanup(self):
        self.make_tree(['Basis', 'UncheckedEmpty', 'CheckedEmpty', 'Keep'])
        self.deform('Keep')
        self.keys['UncheckedEmpty'].mute = True
        self.keys['UncheckedEmpty'].value = 1
        self.keys['Keep'].value = 0
        self.check('CheckedEmpty', 'Keep')
        self.clean()
        self.assert_tree(['Basis', 'Keep'])
        self.assert_selected('Keep')

    def test_surviving_active_key_selection_and_anchor_keep_their_identity(self):
        self.make_tree(['Basis', 'EmptyA', ['Folder', 'EmptyB', 'Keep'], 'Other'])
        self.deform('Keep')
        self.deform('Other')
        self.check('EmptyA', 'Folder', 'Keep')
        self.obj.active_shape_key_index = self.keys.find('Keep')
        self.clean()
        self.assert_tree(['Basis', ['Folder', 'Keep'], 'Other'])
        self.assert_selected('Folder', 'Keep')
        self.assertEqual(self.obj.active_shape_key.name, 'Keep')
        self.assertEqual(self.props.select_anchor_name, 'Keep')
        self.assertEqual(self.props.select_anchor, self.keys.find('Keep'))

    def test_removed_active_key_and_anchor_do_not_leave_invalid_indices(self):
        self.make_tree(['Basis', 'Keep', ['Folder', 'Empty']])
        self.deform('Keep')
        self.check('Empty')
        self.obj.active_shape_key_index = self.keys.find('Empty')
        self.clean()
        self.assert_tree(['Basis', 'Keep', ['Folder']])
        self.assert_selected()
        self.assertTrue(0 <= self.obj.active_shape_key_index < len(self.keys))
        self.assertEqual(self.props.select_anchor_name, '')
        self.assertEqual(self.props.select_anchor, -1)

    def test_legacy_selection_anchor_is_remapped_after_deleted_rows(self):
        self.make_tree(['Basis', 'Empty', 'Keep'])
        self.deform('Keep')
        self.check('Keep')
        self.props.select_anchor_name = ''
        self.props.select_anchor = 2
        self.clean()
        self.assertEqual((self.props.select_anchor_name, self.props.select_anchor), ('Keep', 1))

    def test_repeated_cleanup_with_no_empty_keys_keeps_ui_state(self):
        expected = ['Basis', ['Folder', 'Keep']]
        self.make_tree(['Basis', 'Empty', ['Folder', 'Keep']])
        self.deform('Keep')
        self.check('Keep')
        self.obj.active_shape_key_index = self.keys.find('Keep')
        self.clean()
        self.clean()
        self.assert_tree(expected)
        self.assert_selected('Keep')
        self.assertEqual(self.obj.active_shape_key.name, 'Keep')
        self.assertEqual(self.props.select_anchor_name, 'Keep')

    def test_geometry_relative_keys_and_drivers_are_preserved(self):
        removed_name = 'Empty"\\name'
        self.make_tree(['Basis', removed_name, 'Keep', 'Derived'])
        self.deform('Keep', 2)
        self.deform('Derived', 3)
        self.keys['Derived'].relative_key = self.keys['Keep']
        self.keys['Keep'].relative_key = self.keys[removed_name]
        self.keys['Keep'].slider_min = -1
        self.keys['Keep'].slider_max = 2
        self.keys['Keep'].value = 0.7
        self.keys['Keep'].mute = True
        self.keys['Keep'].vertex_group = 'Mask'
        self.keys[removed_name].driver_add('value').driver.expression = '0.5'
        self.keys['Keep'].driver_add('value').driver.expression = '0.7'
        self.keys['Derived'].keyframe_insert('value', frame=1)
        action = self.obj.data.shape_keys.animation_data.action
        self.clean()
        self.assert_tree(['Basis', 'Keep', 'Derived'])
        self.assertEqual(self.keys['Keep'].relative_key.name, 'Basis')
        self.assertEqual(self.keys['Derived'].relative_key.name, 'Keep')
        self.assertEqual(self.keys['Keep'].data[0].co.z, 2)
        self.assertEqual(self.keys['Derived'].data[0].co.z, 3)
        self.assertEqual(self.keys['Keep'].slider_min, -1)
        self.assertEqual(self.keys['Keep'].slider_max, 2)
        self.assertAlmostEqual(self.keys['Keep'].value, 0.7)
        self.assertTrue(self.keys['Keep'].mute)
        self.assertEqual(self.keys['Keep'].vertex_group, 'Mask')
        anim = self.obj.data.shape_keys.animation_data
        self.assertEqual(anim.action, action)
        self.assertEqual([curve.data_path for curve in anim.drivers], ['key_blocks["Keep"].value'])
        self.assertEqual(anim.drivers[0].driver.expression, '0.7')

    def test_only_active_mesh_is_cleaned_even_when_multiple_meshes_are_selected(self):
        self.make_tree(['Basis', 'Empty', 'Keep'])
        self.deform('Keep')
        mesh = bpy.data.meshes.new('OtherMesh')
        mesh.from_pydata([(0, 0, 0)], [], [])
        other = bpy.data.objects.new('OtherMesh', mesh)
        bpy.context.collection.objects.link(other)
        other.shape_key_add(name='Basis')
        other.shape_key_add(name='OtherEmpty')
        bpy.context.view_layer.update()
        other.select_set(True)
        self.clean()
        self.assert_tree(['Basis', 'Keep'])
        self.assertEqual(list(other.data.shape_keys.key_blocks.keys()), ['Basis', 'OtherEmpty'])
        self.assertTrue(other.select_get())
        self.assertTrue(self.obj.select_get())
        self.assertFalse(self.obj.hide_viewport)

    def test_absolute_keys_keep_surviving_frames_and_order(self):
        self.make_tree(['Basis', 'Empty', 'Keep', 'Other'])
        self.deform('Keep')
        self.deform('Other', 2)
        self.obj.data.shape_keys.use_relative = False
        frames = {name: self.keys[name].frame for name in ('Basis', 'Keep', 'Other')}
        self.clean()
        self.assert_tree(['Basis', 'Keep', 'Other'])
        self.assertFalse(self.obj.data.shape_keys.use_relative)
        self.assertEqual({name: self.keys[name].frame for name in frames}, frames)

    def test_poll_disables_cleanup_without_keys_and_in_edit_mode(self):
        self.assertFalse(bpy.ops.object.skp_shape_key_remove_empty.poll())
        self.make_tree(['Basis'])
        self.assertFalse(bpy.ops.object.skp_shape_key_remove_empty.poll())
        self.obj.shape_key_add(name='Empty', from_mix=False)
        self.assertTrue(bpy.ops.object.skp_shape_key_remove_empty.poll())
        bpy.ops.object.mode_set(mode='EDIT')
        try:
            self.assertFalse(bpy.ops.object.skp_shape_key_remove_empty.poll())
        finally:
            bpy.ops.object.mode_set(mode='OBJECT')
        bpy.context.view_layer.objects.active = None
        self.assertFalse(bpy.ops.object.skp_shape_key_remove_empty.poll())

    def test_footer_button_is_present_for_active_folders_basis_keys_and_no_keys(self):
        self.make_tree(['Basis', ['Folder', 'Empty'], 'Keep'])
        self.deform('Keep')
        self.check('Keep')
        addon.memory.changed()
        for active_index in (0, 1, 2, 3):
            self.obj.active_shape_key_index = active_index
            panel = SimpleNamespace(layout=RecordedLayout())
            panel._draw_shape_keys = MethodType(addon.panels.ShapeKeysPlus._draw_shape_keys, panel)
            addon.panels.ShapeKeysPlus.draw(panel, bpy.context)
            self.assertEqual(panel.layout.records[-1][:2],
                             ('operator', 'object.skp_shape_key_remove_empty'))
        self.obj.shape_key_clear()
        panel = SimpleNamespace(layout=RecordedLayout())
        panel._draw_shape_keys = MethodType(addon.panels.ShapeKeysPlus._draw_shape_keys, panel)
        addon.panels.ShapeKeysPlus.draw(panel, bpy.context)
        self.assertEqual(panel.layout.records[-1][:2],
                         ('operator', 'object.skp_shape_key_remove_empty'))
        self.assertIn('TRASH', bpy.types.UILayout.bl_rna.functions['operator'].parameters['icon'].enum_items)

    def test_cleanup_can_be_undone_and_redone_with_folder_hierarchy_and_selection(self):
        original = ['Basis', ['Folder', 'Empty', 'Keep'], 'EmptyRoot']
        self.make_tree(original)
        self.deform('Keep')
        self.check('Empty', 'Keep')
        self.obj.active_shape_key_index = self.keys.find('Keep')
        bpy.ops.ed.undo_push(message='Before empty-key cleanup')
        bpy.ops.object.skp_shape_key_remove_empty('EXEC_DEFAULT', True)
        self.assert_tree(['Basis', ['Folder', 'Keep']])
        self.assert_selected('Keep')
        bpy.ops.ed.undo()
        self.obj = bpy.data.objects['CleanupMesh']
        self.assert_tree(original)
        self.assert_selected('Empty', 'Keep')
        self.assertEqual(self.obj.active_shape_key.name, 'Keep')
        bpy.ops.ed.redo()
        self.obj = bpy.data.objects['CleanupMesh']
        self.assert_tree(['Basis', ['Folder', 'Keep']])
        self.assert_selected('Keep')
        self.assertEqual(self.obj.active_shape_key.name, 'Keep')


result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(CleanupTests))
addon.unregister()
if not result.wasSuccessful():
    sys.exit(1)
