# Shoulder Rest Workbench

Builds, slices and tracks versions of my 3D-printed violin shoulder rest. The geometry comes from the [ShoulderRest](https://github.com/brnzhg/ShoulderRest) library, a git submodule in `ShoulderRest/`. This repository holds the data specific to me: my shoulder scan, every rest version I have tried with its feedback, and my slicer settings.

## Setup

```sh
git clone --recurse-submodules <this repo>
git lfs pull && git -C ShoulderRest lfs pull
uv sync
```

Slicing and printing use the [p1s](https://github.com/brnzhg/p1s) command, installed separately. Everything else works without it.

Run commands with `uv run srw <command>` (or activate `.venv`). `srw --help` lists them.

## Concepts

- **Shoulder** (`shoulders/<name>/`): a scan's STEP casts and `shoulder.toml`, which levels the scan and sets the base point for placement angles.
- **Version** (`versions/vNNN.toml`): one rest design and its placement on the shoulder. A version names a `parent` and stores only what changed, so lineage records what was tried and why. The version id is engraved under the tail, so a printed prototype maps back to its file.
- **Material** (`materials/<name>.toml`): everything that changes with the filament. It sets the slicer profile for each printable part and the leg clearances that depend on how the filament prints. Any version can be built in any material; `workbench.toml` names the default, and `--material` picks another.
- **Slicer profile** (`slicer/<name>.toml`): Bambu Studio presets plus overrides, chosen per part by the material.
- **Build** (`builds/<id>/<material>/`, not committed): STEP and STL exports, renders, slices and a `manifest.json` with every parameter, the material's fit, the rest's pose on the shoulder and the commits that produced it.
- **Print**: a version built and sliced in a material. Its record in the version file keeps the material, its fit values, the slice and the commits.

## Version files

```toml
summary = "Turn the rest 2 deg toward the front about the right leg"
parent = "v001"
created = 2026-11-18

[adjust]                 # move the rest in its own frame, from the parent's placement
rotate = [0, 0, 2]       # degrees about rest x, y, z
shift = [0, 0, -1]       # mm along rest x, y, z
pivot = "right_leg"      # legs_midpoint (default), right_leg, left_leg, head_center, violin_mount, origin, or [x, y, z]

[rest.head.left_cap]     # any WRestParameters field; omitted fields are inherited
angle = 28

[[prints]]               # added by `srw printed`, then filled in by hand
date = 2026-11-19
parts = ["rest"]
feedback = """Head sits well; tail lifts off the collarbone."""
[prints.scores]
comfort = 3
stability = 4
```

The rest frame is the violin outline's: **x** runs along the rest toward the head end (the violin's right side), **y** toward the back edge (the violin's end button), and **z** up toward the violin, with z=0 on the leg-mounting face. Moving the rest moves the violin with it, so `shift = [0, 0, -1]` lowers the rest and violin 1 mm onto the shoulder, and the shoulder cut gets 1 mm deeper. Rotations about **x** tip the front and back edges, about **y** raise one end against the other, and about **z** turn the rest in its own plane.

A root version has an absolute `[placement]` instead: either fitted angles (`angle`, `level`, `roll`, `offset`, from the shoulder's `placement_base`) or a direct `position` and `rotation` of the violin mount frame. A child may also give `[placement]` to start over from an absolute pose.

Design tables mirror the library's parameter dataclasses: `[rest]` is `WRestParameters` (`[rest.path]`, `[rest.head]`, `[rest.head.left_cap]`, `[rest.head.stripes]` or `[rest.head.side_grooves]`, `[rest.tail]`), and `[legs.leg]`, `[legs.cavity]` and `[legs.rod_retention]` are the hinge leg's. Set a cap, stripes, side grooves, rod retention or the engraving to `false` to turn it off. `[rest.head.stripes]` cuts rubber-band grooves across the underside and up the sides, placed in mm from the right leg center (`start_distance`) and back from the head's end (`end_distance`). For a foam pad strapped on with small bands, use `[rest.head.side_grooves]` instead, with `stripes = false`: narrow grooves up the sides only, by default one just past the right leg and one at the head's tail end. Builds check that the first groove clears the right leg's opening. Leave leg clearances to the material: a version's own `[legs]` values override the material's, and `srw info` lists any that do. `srw info vNNN --full` prints every value, including library defaults. See `src/rest_workbench/design.py` for the extra workbench keys.

## Iterating

```sh
srw list                                   # version tree, prints, verdicts, scores
srw new v001 -m "Head 2 deg toward front" --rotate 0,0,2 --pivot right_leg
srw new v002 -m "Steeper left cap" --set rest.head.left_cap.angle=34
srw build v003                             # builds/v003/petg-basic/: rest.stl, fit.png, rest.png, ...
srw compare v002 v003                      # overlay in v002's frame, v002 ghosted
srw diff v002 v003                         # parameter changes and the rest's move
srw slice v003                             # --parts rest,legs; --profile petg-rest
srw print v003                             # start it on the printer (or srw open, then Print)
srw printed v003 --spool "PETG Basic, black"   # record a print started by hand
srw table --varying -o builds/dataset.csv  # every version: parameters, pose, scores
```

`srw render vNNN --views ... --ghost shoulder` renders other views, and `srw view vNNN` opens the fitted scene in the OCP CAD Viewer. Every build, slice and print command takes `--material`.

## Materials and fit coupons

How the leg, rod and rest body fit together depends on the filament as much as on the design, so leg clearances live in material files rather than in versions:

```toml
description = "Bambu PETG Basic on the P1S, 0.4 mm nozzle"

[slicer]                 # slicer profile per part; the coupon uses the rest's unless set
rest = "petg-rest"
legs = "petg-legs"

[fit.legs.cavity]        # the pocket cut into the rest body
clearance = 0.1
rod_slot_clearance = 0.1

[fit.legs.leg]           # the printed leg
rod_bore_clearance = 0.3

[fit.legs.rod_retention] # sizes the bumps; only a version turns them on
interference = 0.10

[[prints]]               # fit-coupon prints, added by srw print / srw printed
coupon_label = "C1"
feedback = """Rod snaps in firmly; leg swings freely."""
```

A build applies library defaults, then the material's fit, then the version's own design. Only `[fit.legs.leg]` (and its `kun` nut slot), `[fit.legs.cavity]` and `[fit.legs.rod_retention]` are allowed.

To tune a material, print fit coupons instead of whole rests. A coupon is a small block with one leg pocket and rod channel, printed with a leg on the same plate in about 20 minutes:

```sh
srw coupon --material petg-basic           # build and slice; uses the latest version's leg design
srw print v003 --part coupon --material petg-basic
srw printed v003 --parts coupon --material petg-basic   # if started by hand
srw materials                              # each material's fit and its last coupon
```

Each coupon is engraved C1, C2, ... in the order its prints are recorded, and its record goes in the material file with the fit values it was built with. Edit the material's fit, print the next coupon, and repeat until the leg seats and swings well and the rod snaps in. Changing a material rebuilds every version built in it.

## Slicing

`srw slice` runs [p1s](https://github.com/brnzhg/p1s), which drives Bambu Studio's command line with the part's profile from `slicer/`, checks that every override took effect, and warns about parts that may tip over. Each slice records the Bambu Studio version that made it. `srw open` shows a slice in Bambu Studio.

## Printing

```sh
p1s status                         # state, progress, temperatures, loaded spools, errors
p1s snapshot                       # camera frame; prints its path
srw print v003 --dry-run           # every check, nothing sent
srw print v003                     # upload, start, record the print in versions/v003.toml
srw watch                          # follow the job; frames in builds/printer/<job>/, latest.jpg
p1s pause|resume|stop
```

`srw print` sends the latest slice of a version, if it matches the current build, through `p1s print`, which checks the printer, nozzle and filament first. `--spool A2` picks a slot instead of matching the filament type. It cannot tell whether the build plate is empty, so check it first; a snapshot can miss a part once the bed has dropped. Printer setup and settings are in the p1s README.

`srw watch` is `p1s watch` with the same exit codes; when the print ends it also writes `outcome` and `ended` on the print's record.

## Changing the library

Edit `ShoulderRest/` in place. It is installed editable, so changes take effect immediately. Follow `ShoulderRest/AGENTS.md`, keep the library generic, and commit there first. Then commit the new submodule pointer here. Builds record both commits.
