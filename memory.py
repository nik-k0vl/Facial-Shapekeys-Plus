import bpy

from . import core


class Tree:
    """
    The tree hierarchy of a single object's shape keys.
    
    The root directory is a list, `Tree.tree`, containing each key's name. If a shape key is a folder, it becomes
    another list with its own name at index 0, and the names of its children appended to it. If any of these children
    are also folders, they too become lists, and so on.
    
    `Tree.get_*` methods retrieve data from `Tree.cache`. These are meant to be used in polls,
    so that expensive functions aren't being called on idle frames.
    
    `Tree.active` is the `Tree` that is created on each poll where a change is detected in the object's shape keys.
    
    After calling a method that modifies the hierarchy, `Tree.forget()` will also be called, to initialize the cache.
    
    At the end of tree manipulation, call `Tree.apply()` to sort the object's shape keys according to the tree.
    `Tree.apply()` will **not** automatically call `core.utils.hide()` or `core.utils.show()`.

    Pass `obj` to capture another object's hierarchy, or `tree` to apply an already
    constructed hierarchy without reading the object's current child counts.
    """
    
    active = None # type: Tree
    
    def __init__(self, obj=None, tree=None):
        self.tree = tree if tree is not None else []
        self.cache = {}
        
        obj = bpy.context.object if obj is None else obj
        if tree is None and obj and obj.data.shape_keys:
            self.tree = self._tree(obj.data.shape_keys.key_blocks)
        
        self.forget()
    
    def __str__(self):
        import json
        return json.dumps(self.tree, indent=4, default=repr)
    
    def _tree(self, keys):
        root = []
        # Each stack frame stores a branch and its remaining direct child count.
        stack = [[root, None]]
        for key in keys:
            while len(stack) > 1 and stack[-1][1] == 0:
                stack.pop()
            branch, remaining = stack[-1]
            if remaining is not None:
                stack[-1][1] -= 1
            if core.key.is_folder(key):
                folder = [key.name]
                branch.append(folder)
                children = max(0, core.folder.get_block_value(key, 'children'))
                if children:
                    stack.append([folder, children])
            else:
                branch.append(key.name)
        return root
    
    def forget(self):
        self.cache = {
            'flattened': [],
            'ancestries': {},
            'parents': {},
            'families': {},
            'locations': {}
        }
    
    def get_flattened(self):
        if self.cache['flattened']:
            return self.cache['flattened']
        
        self.cache['flattened'] = core.utils.flatten(self.tree)
        return self.cache['flattened']
    
    def get_ancestry(self, name):
        if name in self.cache['ancestries']:
            return self.cache['ancestries'][name]
        
        self.cache['ancestries'][name] = self.ancestry(name)
        return self.cache['ancestries'][name]
    
    def get_parents(self, name):
        if name in self.cache['parents']:
            return self.cache['parents'][name]
        
        self.cache['parents'][name] = [p[0] for p in self.get_ancestry(name)[1:][::-1]]
        return self.cache['parents'][name]
    
    def get_family(self, name):
        if name in self.cache['families']:
            return self.cache['families'][name]
        
        ans = self.get_ancestry(name)
        fam = ans[-1][1:] if len(ans) > 1 else ans[-1]
        
        self.cache['families'][name] = fam
        return self.cache['families'][name]
    
    def get_location(self, name):
        if name in self.cache['locations']:
            return self.cache['locations'][name]
        
        self.cache['locations'][name] = self.locate(name)
        return self.cache['locations'][name]
    
    def index(self, name):
        return self.get_flattened().index(name)
    
    def locate(self, name, root=None):
        assert type(name) == str
        
        root = root or self.tree
        
        for i, branch in enumerate(root):
            if type(branch) == list:
                loc = self.locate(name, branch)
                
                if loc:
                    if name in loc[0] and loc[0].index(name) == 0:
                        return (root, i)
                    
                    return loc
            
            elif branch == name:
                return (root, i)
    
    def move(self, name, mode):
        if name == self.get_flattened()[0]:
            return
        ans = self.ancestry(name)
        loc = self.locate(name, ans[-1])
        
        if mode == 'TOP':
            loc[0].insert(1, loc[0].pop(loc[1]))
        elif mode == 'UP':
            loc[0].insert(core.utils.loop(loc[1] - 1, len(ans) > 1, len(loc[0])), loc[0].pop(loc[1]))
        elif mode == 'DOWN':
            loc[0].insert(core.utils.loop(loc[1] + 1, 1, len(loc[0])), loc[0].pop(loc[1]))
        elif mode == 'BOTTOM':
            loc[0].append(loc[0].pop(loc[1]))
        
        self.forget()
    
    def sort_selected(self, names, reverse=False):
        """Sort checked keys (all if none), keeping alphabetized folder blocks last."""
        selected = set(names)

        def sort_branch(branch, sort_all=False):
            keys = []
            folders = []
            # Index 0 is the Basis at the root, or the folder's own name below it.
            for item in branch[1:]:
                if isinstance(item, list):
                    # Checking a folder includes its descendants in the sorting scope.
                    sort_branch(item, sort_all or item[0] in selected)
                    folders.append(item)
                else:
                    keys.append(item)

            positions = [index for index, name in enumerate(keys) if sort_all or name in selected]
            ordered = sorted(
                (keys[index] for index in positions), key=str.casefold, reverse=reverse)
            for index, name in zip(positions, ordered):
                keys[index] = name

            # Keep this partition independent of reverse so Z-to-A also puts folders last.
            folders.sort(key=lambda folder: folder[0].casefold(), reverse=reverse)
            branch[1:] = keys + folders

        sort_branch(self.tree, sort_all=not selected)
        self.forget()

    def reinsert(self, a, b=None):
        if a == b:
            return
        
        ansa = self.ancestry(a)
        ansb = self.ancestry(b) if b else None
        loca = self.locate(a, ansa[-1])
        locb = self.locate(b, ansb[-1]) if b else None
        
        if b:
            locb[0].insert(locb[1] - (loca[0] == locb[0] and loca[1] < locb[1]), loca[0].pop(loca[1]))
        else:
            self.tree.append(loca[0].pop(loca[1]))
        
        self.forget()
    
    def transfer(self, a, b):
        if a == b:
            return
        
        ansa = self.ancestry(a)
        ansb = self.ancestry(b)
        loca = self.locate(a, ansa[-1])
        locb = self.locate(b, ansb[-1])
        
        if b:
            locb[0][locb[1]].append(loca[0].pop(loca[1]))
        
        self.forget()
    
    def ancestry(self, name):
        stop = self.index(name)
        ancestry = [self.tree]
        
        i = 0
        j = 0
        
        while j <= stop:
            branch = ancestry[-1][i]
            
            if type(branch) == list:
                size = len(core.utils.flatten(branch))
                
                if j + size > stop:
                    ancestry.append(branch)
                    i = 0
                else:
                    i += 1
                    j += size
            else:
                i += 1
                j += 1
        
        if i == 1 and len(ancestry) > 1:
            return ancestry[:-1]
        else:
            return ancestry
    
    def get(self, name):
        return core.utils.get(*self.locate(name))
    
    def apply(self):
        """Apply this hierarchy with a bounded number of native shape key moves."""
        
        obj = bpy.context.object
        key_blocks = obj.data.shape_keys.key_blocks
        
        self.forget()
        desired = self.get_flattened()
        # Older Blender versions let TOP replace Basis for absolute keys.
        moves = core.reorder.plan_moves(
            list(key_blocks.keys()), desired, allow_top=obj.data.shape_keys.use_relative)
        for name, mode, repetitions in moves:
            index = key_blocks.find(name)
            for _ in range(repetitions):
                obj.active_shape_key_index = index
                if 'FINISHED' not in bpy.ops.object.shape_key_move(type=mode):
                    raise RuntimeError('Could not move shape key: ' + name)
                if mode == 'UP':
                    index -= 1

        if list(key_blocks.keys()) != desired:
            raise RuntimeError('Shape key order does not match the requested hierarchy')

        # Counts can change even when no reordering was necessary, such as during cleanup.
        def update_counts(branch):
            for item in branch:
                if isinstance(item, list):
                    key = key_blocks[item[0]]
                    children = len(item) - 1
                    if core.folder.get_block_value(key, 'children') != children:
                        core.folder.set_block_value(key, 'children', children)
                    update_counts(item[1:])

        update_counts(self.tree)


tree = Tree
frame = {}


def changed():
    _frame = {
        'object': bpy.context.object,
        'comparator': []
    }
    
    if _frame['object'] and _frame['object'].data.shape_keys:
        for i, key in enumerate(_frame['object'].data.shape_keys.key_blocks):
            _frame['comparator'].append({
                'hash': hash(key),
                'name': key.name,
                'index': i,
                'children': core.folder.get_capacity(key, recursive=False)
            })
    
    global frame
    
    _changed = _frame != frame
    
    if _changed:
        frame = _frame
        Tree.active = Tree()
    
    return _changed
