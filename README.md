# Facial-Shapekeys++

A fork of [ShapeKeys+](https://github.com/MichaelGlenMontague/shape_keys_plus) with a big focus on improving the automatization and workflow on Face Tracking blendshapes (ARKit and UE)

Add-on made for [Blender](https://www.blender.org/) which adds a panel containing extra features for creating, sorting, viewing, and driving shape keys.

Automatically hides the default ***Shape Keys*** panel, which can be enabled again via the add-on's preferences. 

Install **Facial-Shapekeys-Plus.zip** from the [GitHub releases](https://github.com/nik-k0vl/Facial-Shapekeys-Plus/releases)
through Blender Preferences > Add-ons, then enable **Facial-Shapekeys++**. Restart Blender after an update.

---
# Overview
Facial-Shapekeys++ focuses on automatically adding useful list of blendshapes for VRChat and Vtubing, such as creating the Visemes folder, as well as ARKit, Unified Expressions and Blended shapes for Face Tracking.

And you read that right! it uses the folder system made by ShapeKeys+, allowing you to collapse or expand the list, and keep everything tiny and easy to access or move.

---
# Features
Carried from Shapekeys+ it saves you time by decreasing the number of clicks needed for common operations such as moving or copying shape keys. Some QoL features have been added for Face Tracking.

To access these advanced features, you must Click and hold the **Add**, **Copy** or **Remove** buttons.

<img width="36" height="73" alt="image" src="https://github.com/user-attachments/assets/255f71f9-2312-4402-9226-2e4580ff82df" />

## Add
<img width="256" height="194" alt="image" src="https://github.com/user-attachments/assets/9085cb6f-bb5a-4238-83bf-e3755a444b61" />

### From ShapeKeys+
**New Combined:** Gives you access to the Vanilla feature from Blender to combine the active value of Shapekeys into a new one. Has been renamed from *"New Shape from Mix"* to align with the new name.

**New Folder:** Adds an empty shapekey that is treated as a folder with the addon panel, allowing you to collapse it or move all the shapekeys inside it with ease.

### New
Automatically adds folders and empty shapekeys with the nomenclatures for **ARKit, Unified Expressions, UE Blended Shapes, and Visemes**

<img width="227" height="335" alt="image" src="https://github.com/user-attachments/assets/9cb64686-f230-4a22-a346-aa9eaed36eb4" />

Allows you to translate between ARKit <---> UE nomenclatures by duplicating and parenting the new Blendshapes to their respective folders.

## Copy
**Copy Mirrored** Copies a shapekey on its mirrored vertex.

**Copy Inverted** Copies a shapekey as if its value was -1. but with a normalized value (goes from 0 to 1)

## Remove
Allows you to quickly remove ALL shapekeys

---
# TLDR

# Features from the original ShapeKeys+

- **Folders**
> Manage shape keys with folders.

With the add-on enabled, **Ctrl+J** merges equally named shape key folders when joining meshes,
including nested folders and joins of more than two meshes. You can also use **Join (Keep Shape Key
Folders)** in the Object menu or the right-click context menu. Names must match exactly; `Folder_1`
and `Folder_1.001` remain separate. When the same key or folder has different parents, the active
mesh's hierarchy takes precedence, followed by the other meshes. Its folder icons and open/closed
state are retained. Blender still merges equally named blendshapes into a single shape key.
The original **Join** menu entry and scripts calling `bpy.ops.object.join()` use Blender's native
join; scripts can use `bpy.ops.object.skp_join()` to preserve folders.

- **Shape Key Placement**
> Control where shape keys are automatically placed after specific operations.

- **Copy Shape Key**
> Copy the shape key, its driver, and all or some of its properties. Capable of copying and mirroring at the same time. Mirrored copies automatically detect and rename Left/Right (and similar) naming conventions using Blender's own name-flipping logic.

- **Multi-Selection**
> Perform basic operations on multiple shape keys and folders at once. Compatible with “New Combined” as it creates a new shape out of a mix of the selected shape keys, even if some of them currently have a value of 0. Features compatible with multi-selection become exposed when at least one shape key or folder is selected.

Check one shape key's checkbox, then **Shift+click** another checkbox to select both keys and
every key between them. Other checked keys stay selected, and further Shift+clicks use the
original starting checkbox. A normal click toggles one checkbox and sets a new starting point.

Use **Sort A to Z** or **Sort Z to A** in the downward-arrow menu to sort alphabetically,
ignoring capitalization. With no checkboxes checked, all keys and folder contents are sorted.
Otherwise, checked regular keys sort in their existing sibling positions, and checking a folder
includes all its contents. Mixed selections at the root and inside folders are handled separately,
so keys keep their folder membership. A single checked key or folder is also supported.

Folders always move below regular keys at each level, including nested folders and sorting
Z to A. Folder names sort alphabetically within that bottom group, and folders move with their
contents. This folder placement applies even to unchecked folders; unchecked regular keys keep
their order. Row numbers can change as folder blocks move. The Basis, active key, checkbox
selections, and Shift-click starting key are preserved.

- **Driver Sub-Panel**
> View and edit the driver for a shape key’s value directly within the Facial-Shapekeys++ panel.

- **Manual Translation**
> All UI elements are set up for manual translation, with the two current languages being English and Japanese. The language can be configured at any time simply by changing the language property in the shape_keys_plus/config.ini file and restarting Blender.

# New Features

- **Remove Empty Shape Keys**
> The button at the bottom of the panel checks every shape key on the active mesh,
> regardless of checkbox selection. It removes keys only when every vertex is within
> `1e-9` of Basis, measured as a distance in mesh coordinates. Basis, all folders (even
> empty ones), folder nesting, and surviving key order are preserved. Surviving selections
> and the active key are retained. The operation supports Undo and Redo.

- **Copy Shape Key, Inverted**
> Copies a shapekey as if its value was -1. but with a normalized value (goes from 0 to 1)

- **ARKit / Unified Expressions / Viseme Automation**
> Automatically generates an empty blendshape list with all ARKit, Unified Expressions, UE Blended shapes or Visemes, each parented into an auto-created "---Face Tracking---" folder (Except for Visemes, that one is by itself).

---
# AI Disclaimer

Fork maintainers MooshPaw and xonxt use AI-generated code for their contributions.

YES, I know

If you don't like AI, feel free to fork this and redo the code yourself, or try to implement the new features from the original add-on. I'm a designer, not a programmer, even though I helped with simple things such as the Blendshape list for each nomenclature, 95% of the modifications are made by Claude, as I can't find anyone who would do these features quick enough, and the original repo has been archived.

With all of that said, the AI didn't generate much bloat and stuck to making the new features with a couple lines of code. The automations are very fast (basically instant tbh) and at the end of the day, it's intended to make my and other people's workflow faster and easier. AI helped me get this tool out and make my work twice as fast, so I can't be upset by that. But it's something YOU should know for transparency.

Despite the AI, this would not have been possible without the original work from [MichaelGlenMontague](https://github.com/MichaelGlenMontague), credited below. Thank you so much for such an amazing add-on, and I'm happy to have directed this new version for my needs.

---
# Credits
[MichaelGlenMontague](https://github.com/MichaelGlenMontague) - Original work on [Shapekeys+](https://github.com/MichaelGlenMontague/shape_keys_plus) from which this project is based on

[MooshPaw](https://github.com/MooshPaw) - Fork maintainer; AI-coded contributions.

xonxt - Fork maintainer; AI-coded contributions.

Blender's built-in Maintainer field uses a single line. Full credits appear on three separate
lines in the add-on preferences.

## Building and publishing releases

Run `python scripts/build_release.py` to rebuild the installable ZIP in the repository root.
The script includes only runtime files, configuration, and the license, with a stable package
folder name and reproducible contents across Windows and Linux.

To publish a new version, update all three `bl_info` versions and the changelog, add release notes
at `releases/vX.Y.Z.md`, and commit the changes. Validate the package with
`python scripts/build_release.py --tag vX.Y.Z`, then push the commit and its matching tag:

```sh
git tag -a vX.Y.Z -m "Release vX.Y.Z"
git push --atomic origin master vX.Y.Z
```

The **Release add-on** GitHub Actions workflow checks the version, builds the ZIP, and publishes
a release with that ZIP attached. It uses GitHub's built-in token; no additional secrets are
required. The workflow also supports manual runs for an existing version tag, accepting
both `X.Y.Z` and `vX.Y.Z` in the tag input. For an existing release, it replaces the installable
ZIP and updates its release notes.

## Performance checks

Joining and sorting share a reorder planner that replaces long runs of single-row moves
with direct native Blender moves. Small edits still use adjacent moves when those cost fewer
calls. Folder hierarchy capture uses one pass through the keys. Basis and the native shape key
data blocks are retained; geometry is not copied or reconstructed by the reorder planner.

The synthetic benchmark in `tests/blender_performance.py` creates three grid meshes with
220 combined keys (including folders) and joins and sorts them. Run it in a fresh background
Blender session:

```sh
blender --background --factory-startup --python tests/blender_performance.py -- --grid 128
```

Illustrative before/after results on Blender 5.0 with 49,152 combined vertices:

| Operation | Previous native move calls | Optimized calls | Previous total time | Optimized total time |
| --- | ---: | ---: | ---: | ---: |
| Join with folders | 5,328 | 146 | 0.255 s | 0.132 s |
| Alphabetical sort | 2,484 | 216 | 0.107 s | 0.041 s |

These are individual background measurements on synthetic meshes, not predictions for every
project. Real timings depend on geometry, drivers, modifiers, other scene dependencies, and
hardware. Blender's native joining still has to combine mesh and shape key geometry; the planner
reduces the add-on's subsequent reordering work.
