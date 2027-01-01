"""Synthetic benchmark: blender --background --factory-startup --python tests/blender_performance.py.

Optional arguments after --: --grid 32 --sources 3 --per-folder 24 --label baseline
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
from time import perf_counter
from unittest.mock import patch

import bpy


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--grid', type=int, default=32)
parser.add_argument('--sources', type=int, default=3)
parser.add_argument('--per-folder', type=int, default=24)
parser.add_argument('--label', default='current')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
ROOT = Path(__file__).resolve().parents[1]
PACKAGE = 'facial_shapekeys_performance_test'
spec = importlib.util.spec_from_file_location(
    PACKAGE, ROOT / '__init__.py', submodule_search_locations=[str(ROOT)])
addon = importlib.util.module_from_spec(spec)
sys.modules[PACKAGE] = addon
spec.loader.exec_module(addon)
bpy.context.preferences.addons.new().module = PACKAGE
addon.register()

for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
vertices = [(x / args.grid, y / args.grid, 0) for y in range(args.grid) for x in range(args.grid)]
faces = [(y * args.grid + x, y * args.grid + x + 1,
          (y + 1) * args.grid + x + 1, (y + 1) * args.grid + x)
         for y in range(args.grid - 1) for x in range(args.grid - 1)]
objects = []
for source in range(args.sources):
    mesh = bpy.data.meshes.new(f'BenchmarkMesh{source}')
    mesh.from_pydata(vertices, [], faces)
    obj = bpy.data.objects.new(f'BenchmarkMesh{source}', mesh)
    bpy.context.collection.objects.link(obj)
    obj.location.x = source * 2
    obj.shape_key_add(name='Basis', from_mix=False)
    for folder_index in range(3):
        folder = obj.shape_key_add(name=f'Folder{folder_index}', from_mix=False)
        folder.vertex_group = addon.core.folder.generate(children=args.per_folder)
        for number in reversed(range(args.per_folder)):
            key = obj.shape_key_add(name=f'Key{folder_index}_{source}_{number:03}', from_mix=False)
            key.data[number % len(vertices)].co.z += 0.001 * (number + 1)
            if number == 0:
                key.value = 0.25
    objects.append(obj)
bpy.context.view_layer.update()
for obj in objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = objects[0]
addon.core.settings = bpy.context.scene.shape_keys_plus

counters = {}
operator_type = type(bpy.ops.object.join)
original_call = operator_type.__call__
original_apply = addon.memory.Tree.apply


def trace_operator(operator, *call_args, **kwargs):
    name = operator.idname()
    if name == 'OBJECT_OT_shape_key_move':
        counters['move_calls'] += 1
    start = perf_counter()
    try:
        return original_call(operator, *call_args, **kwargs)
    finally:
        if name == 'OBJECT_OT_join':
            counters['native_join_seconds'] += perf_counter() - start


def trace_apply(tree):
    start = perf_counter()
    try:
        return original_apply(tree)
    finally:
        counters['hierarchy_apply_seconds'] += perf_counter() - start


results = {}
with patch.object(operator_type, '__call__', trace_operator), patch.object(addon.memory.Tree, 'apply', trace_apply):
    for label, operation in [('join', bpy.ops.object.skp_join), ('sort', bpy.ops.object.skp_shape_key_sort)]:
        counters = {'move_calls': 0, 'native_join_seconds': 0, 'hierarchy_apply_seconds': 0}
        start = perf_counter()
        assert operation() == {'FINISHED'}
        counters['total_seconds'] = perf_counter() - start
        results[label] = dict(counters)

obj = bpy.context.object
tree = addon.memory.Tree()
assert list(obj.data.shape_keys.key_blocks.keys()) == addon.core.utils.flatten(tree.tree)
expected = addon.memory.Tree()
expected.sort_selected([])
assert expected.tree == tree.tree
print('BENCHMARK ' + json.dumps({
    'label': args.label, 'blender': bpy.app.version_string,
    'vertices': len(obj.data.vertices), 'shape_keys': len(obj.data.shape_keys.key_blocks),
    'sources': args.sources, 'results': results,
}, sort_keys=True), flush=True)
addon.unregister()
