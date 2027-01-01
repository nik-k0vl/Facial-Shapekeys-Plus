"""Run with blender --background --factory-startup --python tests/blender_reordering.py."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import bpy


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = 'facial_shapekeys_reorder_test'
spec = importlib.util.spec_from_file_location(
    PACKAGE, ROOT / '__init__.py', submodule_search_locations=[str(ROOT)])
addon = importlib.util.module_from_spec(spec)
sys.modules[PACKAGE] = addon
spec.loader.exec_module(addon)
bpy.context.preferences.addons.new().module = PACKAGE
addon.register()


class ReorderingTests(unittest.TestCase):
    def setUp(self):
        for obj in list(bpy.data.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        mesh = bpy.data.meshes.new('ReorderMesh')
        mesh.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [])
        self.obj = bpy.data.objects.new('ReorderMesh', mesh)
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

    def make_tree(self, branch):
        for item in branch:
            folder = isinstance(item, list)
            key = self.obj.shape_key_add(name=item[0] if folder else item, from_mix=False)
            if folder:
                key.vertex_group = addon.core.folder.generate(children=len(item) - 1)
                self.make_tree(item[1:])

    def apply_tree(self, branch):
        native_moves = []
        operator_type = type(bpy.ops.object.shape_key_move)
        original_call = operator_type.__call__

        def trace(operator, *args, **kwargs):
            if operator.idname() == 'OBJECT_OT_shape_key_move':
                native_moves.append(kwargs['type'])
            return original_call(operator, *args, **kwargs)

        with patch.object(operator_type, '__call__', trace):
            addon.memory.Tree(tree=branch).apply()
        self.assertEqual(list(self.keys.keys()), addon.core.utils.flatten(branch))
        self.assertEqual(addon.memory.Tree().tree, branch)
        return native_moves

    def test_reversing_256_keys_is_bounded_and_preserves_every_key_and_relative_link(self):
        names = [f'key_{index:03}' for index in range(256)]
        self.make_tree(['Basis'] + names)
        for index, name in enumerate(names):
            self.keys[name].data[0].co.z = index + 1
            if index:
                self.keys[name].relative_key = self.keys[names[index - 1]]
        identities = {key.name: key.as_pointer() for key in self.keys}
        moves = self.apply_tree(['Basis'] + list(reversed(names)))
        self.assertLessEqual(len(moves), len(names))
        self.assertEqual(self.obj.data.shape_keys.reference_key.name, 'Basis')
        for index, name in enumerate(names):
            self.assertEqual(self.keys[name].as_pointer(), identities[name])
            self.assertEqual(self.keys[name].data[0].co.z, index + 1)
            self.assertEqual(self.keys[name].relative_key.name, names[index - 1] if index else 'Basis')

    def test_adjacent_swap_uses_one_native_move(self):
        self.make_tree(['Basis', 'a', 'b', 'c', 'd'])
        self.assertEqual(self.apply_tree(['Basis', 'a', 'c', 'b', 'd']), ['UP'])

    def test_rotating_last_key_to_the_front_uses_one_move(self):
        self.make_tree(['Basis', 'a', 'b', 'c', 'd'])
        self.assertEqual(self.apply_tree(['Basis', 'd', 'a', 'b', 'c']), ['TOP'])

    def test_rotating_first_key_to_the_end_uses_one_move(self):
        self.make_tree(['Basis', 'a', 'b', 'c', 'd'])
        self.assertEqual(self.apply_tree(['Basis', 'b', 'c', 'd', 'a']), ['BOTTOM'])

    def test_unchanged_order_still_repairs_folder_child_counts(self):
        branch = ['Basis', ['Folder', 'a', 'b']]
        self.make_tree(branch)
        self.keys['Folder'].vertex_group = addon.core.folder.generate(children=0, expand=0, icons=-8)
        self.assertEqual(self.apply_tree(branch), [])
        self.assertEqual(self.keys['Folder'].vertex_group, 'SKP.C2.E0.I-8')

    def test_apply_uses_direct_tree_changes_even_after_flattened_order_was_cached(self):
        self.make_tree(['Basis', 'a', 'b'])
        tree = addon.memory.Tree()
        self.assertEqual(tree.get_flattened(), ['Basis', 'a', 'b'])
        tree.tree[:] = ['Basis', 'b', 'a']
        tree.apply()
        self.assertEqual(list(self.keys.keys()), ['Basis', 'b', 'a'])
        self.assertEqual(tree.get_flattened(), ['Basis', 'b', 'a'])

    def test_absolute_keys_match_legacy_adjacent_move_frames(self):
        original = ['Basis', 'a', 'b', 'c', 'd']
        target = ['Basis', 'd', 'b', 'a', 'c']
        self.make_tree(original)
        self.obj.data.shape_keys.use_relative = False

        def legacy_apply(order):
            for destination, name in enumerate(order):
                index = self.keys.find(name)
                while index > destination:
                    self.obj.active_shape_key_index = index
                    bpy.ops.object.shape_key_move(type='UP')
                    index -= 1

        legacy_apply(target)
        expected = [(key.name, key.frame) for key in self.keys]
        legacy_apply(original)
        moves = self.apply_tree(target)
        self.assertNotIn('TOP', moves)
        self.assertEqual([(key.name, key.frame) for key in self.keys], expected)
        self.assertEqual(self.obj.data.shape_keys.reference_key.name, 'Basis')

    def test_first_key_top_and_basis_moves_leave_basis_first(self):
        branch = ['Basis', 'a', 'b']
        self.make_tree(branch)
        for name, mode in [('a', 'TOP'), ('Basis', 'BOTTOM'), ('Basis', 'UP')]:
            tree = addon.memory.Tree()
            tree.move(name, mode)
            tree.apply()
            self.assertEqual(list(self.keys.keys()), branch)

    def test_one_pass_parser_handles_deeply_nested_and_empty_folders(self):
        branch = ['deep_key']
        for depth in reversed(range(60)):
            branch = [[f'Folder{depth}', [f'Empty{depth}']] + branch]
        expected = ['Basis'] + branch + ['root_key']
        self.make_tree(expected)
        self.assertEqual(addon.memory.Tree().tree, expected)

    def test_parser_clamps_negative_and_truncated_child_counts(self):
        self.make_tree(['Basis', ['Folder'], 'a', 'b'])
        self.keys['Folder'].vertex_group = addon.core.folder.generate(children=-1)
        self.assertEqual(addon.memory.Tree().tree, ['Basis', ['Folder'], 'a', 'b'])
        self.keys['Folder'].vertex_group = addon.core.folder.generate(children=999)
        self.assertEqual(addon.memory.Tree().tree, ['Basis', ['Folder', 'a', 'b']])


result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ReorderingTests))
addon.unregister()
if not result.wasSuccessful():
    sys.exit(1)
