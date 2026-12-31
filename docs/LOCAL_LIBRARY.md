# Local asset library

Search the [model index](asset-index.csv) first. The 29 December 2026 snapshot covers 1206 entries under `C:/dev/karm-assets`, including 494 inside ZIP files. Review pictures live in the ignored local `qa/` folder.

From PowerShell at the project root, search names and paths together.

```powershell
Import-Csv docs/asset-index.csv | Where-Object { "$($_.name) $($_.pack) $($_.relative_path) $($_.archive_member)" -match 'tank|laundry|clothesline' }
```

Resolve relative paths under the library root. Check archive_member inside the ZIP when populated. Inspect the original folders for alternate LODs, newer downloads, materials and animations. Search the web next. Verify commercial rights and record provenance, edits and SHA-256 in [the manifest](assets.json) before use.

## Where things are

All paths are under `C:/dev/karm-assets`. Folder names stay as they are because the build tools read them. Cleaned on 29 December 2026: unpacked archives, duplicate downloads and old backups removed (about 2.5 GB).

| Need | Look in |
| --- | --- |
| Best finish (target: `qa/reference/aaa-target.jpg`) | `bazaar/` (63 unpacked sets: sacks, ropes, baskets, tables, poles, cloth, food), more inside `fab/bazaar_high.zip` |
| Unfinished building, scaffolds, rubble | `fab/unfinished_building_high.zip`, `slum/` (lashed ladder, rebar stubs, cement stacks, bricks) |
| Junkyard, sheds | `fab/junkyard_mid.zip`, `fab/warehouse_mid.zip` |
| Basti walls, doors, laundry, tin awnings, small house things | `slum/` (124 models, `F05_Guide.pdf`), `charpai/`, `clothesline/`, `water-tank/`, `dish/`, `cooler/` |
| Old street fronts | `fab/historic_pakistan_street_facade_...zip`, `quixel/`, `brick-building/`, `coaching-building/`, `soviet-block/`, `skyline/` |
| House furniture and decoration | `house-sources/polyhaven/` (sofas, lamps, frames, brass, vases, plants) |
| Props, tools, signs of life, ground and wall materials | `polyhaven/` (130 folders, name = content) |
| Cafe things | `people/cafe elements.zip` |
| School and office | `corridor/`, `locker-*`, `file-folder/`, `copier/`, `fan/`, `backpack-*`, `bottle-*`, `news-desk/`, `studio-camera/` |
| Vehicles | `vehicles/` (auto, bicycle, car, handcart, motorcycle, scooter, train, truck); older single files `auto-simple/`, `cycle/`, `motorcycle/`, `scooter-green/`, `train/`, `truck/`, `footbridge/` |
| Skies and light | `hdri/`, `polyhaven/*puresky*` |
| People, full models | `people/mixamo-characters/` (10 .fbx), `people/amber/` (Ira), `people/dido/` (Kabir), `people/Asian+Female.rar` |
| People, converted for the game | `people/mixamo-cast/` (used by `tools/mixamo_cast.py`) |
| Moves | `people/mixamo-animations/` (climb, hard landing, roll, crouch turn, sit and point, guard set), `people/ual/` (Universal Animation Library) |
| Clothes, hair, skin | `people/ira-suit/`, `people/kurta_and_palazzo.glb`, `shirts0*`, `pants02`, `shoes02`, `suits0*`, `dress01`, `hats03`, `hair0*`, `hair-alphas`, `skins*`, `jewelry01`, `glasses01` |
| Weapons, masks | `weapons/`, `people/m1911.blend`, `people/lee_enfield_mkiii.glb`, `people/vendetta_mask.glb` |
| Finished Blender scenes of the game | `places/`, `coaching-building/coaching.blend`, `people/masters/`, `people/portraits/` |

Before use, check the licence: `source.json` in a folder has it. Not cleared: `people/Rat+Low+Poly_FBX.zip`, `people/hoodie-and-skirt.zip`, `people/cafe elements.zip`, `people/Asian+Female.rar` (no licence file beside them).

## Coaching rooftop

The [washing area photo](../qa/places/rooftop-washing.jpg) shows the existing Slum Alley tank and stand. Keep the current arrangement. See the [reuse review](../qa/rooftop-reuse.md) for the lighter tank and individual garment options, including attribution requirements.
