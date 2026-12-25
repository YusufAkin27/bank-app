# L_Forest: status (PAUSED until the REF1 corridor reaches reference quality)

## Done
- `make_textures.py`, `make_prints.py`, `make_cards.py`: ground, bark, plaster, metal, vehicle, sign, paper and foliage textures (T_For_, T_Ext_, T_Veh_).
- `make_plants.py`: spruce, beech, dead trees, fallen spruce, undergrowth, rocks. Seen only in neutral test renders, never in a full scene.
- `world.py`: terrain, road, path (135 m), yard. `make_terrain.py`: terrain tiles, road, path, yard, ridges. **Exported but not yet rendered or inspected.**
- `make_vehicle.py`, `vehicle_rig.py`: saloon with interior and separate moving parts, ambulance. Pivots in `.cache/vehicle_parts.json` (run the script to regenerate).
- `make_materials.py`: `materials_forest.json`.

## Open, in this order
1. `make_exterior.py` does **not exist yet** (facade kit, entrance, side annex, gate, walls, booth, lamp posts, signs, guard rail). Agreed sizes: bay 4.8 m x 10,
   plinth 0.9 m, ground storey 4.2 m, upper storeys 3.9 m, yard side = Blender -Y; canopy 19.2 m wide over the middle 4 bays, 6 steps; lit window = 4th bay from the right, top floor;
   side annex with BoothKey door at the right end; booth 3.6 x 2.8 m at world.BOOTH; gate opening world.GATE_W. Sign regions are laid out in `make_prints.signs()` / `papers()`.
2. `make_layout.py` -> `SourceArt/Layouts/L_Forest.json` (ids from REQUIREMENTS.md, `cameras`: Cam_REF2, Cam_REF4). Not started.
3. `validate_layout.py`, `render_previews.py`, comparisons with REF2 and REF4. Not started; no forest_*.png preview exists.
4. Vehicle: re-check the driver view after lowering the steering wheel (centre z 0.802 m); it must not hide the speedometer.

## Notes
- `bslib.export_fbx` wrote empty FBX files directly after `reset()`; `geo.export` syncs the view layer first and checks the file size.
- `bslib.render` allows 12 transparent bounces: foliage turns black. Use `render_util.render` and `foliage_nodes`.
