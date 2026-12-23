# Project context

This workbench iterates on one player's violin shoulder rest. Read [README.md](README.md) for concepts, the version file format and the rest frame. Geometry comes from the `ShoulderRest/` submodule; read `ShoulderRest/README.md` and `ShoulderRest/AGENTS.md` before changing it. Code lives in `src/rest_workbench/`, and the `srw` CLI (`uv run srw --help`) is the entry point.

## Iterating on feedback

The usual loop: the player prints a version, tries it, and reports back. You record the feedback, make the next version, build and inspect it, and slice it.

1. **Record feedback** on the printed version's `[[prints]]` entry: `feedback` in the player's words, and `[prints.scores]` on a 1 to 5 scale. Reuse existing score names (`srw table` shows them), such as `comfort`, `stability`, `head_fit`, `tail_fit`. Add `verdict = "keeper"` or `"rejected"` at the top level when the player gives one. If `srw printed` was not run for the print, run it first.
2. **Make the next version** with `srw new <parent> -m "<intent>"`. Prefer one idea per version so the comparison stays readable. State the intent and the feedback behind it in `summary`; put longer reasoning in `notes`.
   - Placement feedback ("dig in at the front", "slides toward my neck", "sits too high") becomes `--shift`, `--rotate` and `--pivot` in the rest frame. Pick the pivot the player would hold still, such as the leg that already feels right.
   - Shape feedback becomes `--set` overrides of rest parameters, such as cap angles, head widths and outline strokes.
   - Fit feedback on the legs ("rod won't snap in", "leg wobbles in its pocket", "nut won't go in") is about the material, not the version. See "Tuning a material" below.
   - Small steps: about 1 to 3 mm and 1 to 3 degrees, unless the player asks for more.
3. **Build and inspect.** Run `srw build`, then look at `builds/<id>/<material>/fit.png` and `rest.png` and run `srw compare <parent> <id>`. Check that the change reads as intended and nothing else moved. When fillets, caps or stripes fail at a new pose, adjust them in the same version and say so in `notes`. Never loosen a library validation to make a version build.
4. **Slice** with `srw slice <id>` (add `--parts legs` only when the player wants new legs). Report print time and grams.
5. **Print** only when the player asked for this version to be printed, or said that you may print what you make. See "Printing" below.
6. **Commit** the version file, and any feedback edits, as you go.

To find where to look next, use `srw table --varying` (one row per version: parameters, rest pose on the shoulder, scores) and `srw diff`. Lineage matters: compare a version with its parent before comparing it with distant relatives.

## Tuning a material

Leg clearances live in `materials/<name>.toml` under `[fit]`, apart from versions, so that fitting the rest to the player and fitting parts to a filament stay separate.

1. Record the player's fit feedback on the coupon's `[[prints]]` entry in the material file, or on the rest print's entry when it came from a full rest.
2. Change the material's `[fit]` values in small steps, about 0.05 mm, one concern at a time: the leg's pocket (`cavity.clearance`, `bottom_clearance`), the rod channel (`rod_slot_clearance`, `rod_retention.interference`), the leg's bore (`leg.rod_bore_clearance`) or the nut slot (`leg.kun`). Explain the change in the material's `notes`.
3. `srw coupon --material <name>` builds and slices the next coupon. Look at `coupon.png` in its build. Print it the same way as a rest (see "Printing"), with `--part coupon`.
4. Never put clearances in a version to fix a fit problem. Commit the material file with its print records.

A new filament gets a new material file, copied from the closest existing one, and a coupon before any rest is printed in it.

## Printing

The printer may be unattended, so check before starting, then follow the print.

1. `p1s status`: the printer is idle with no errors.
2. `p1s snapshot`, then look at the image. Print only if the build plate is on the bed and empty. A previous print, scraps or tools on the plate mean stop and tell the player. After a print the bed drops and a part can be below the camera's view, so also ask unless the player has said the plate is clear.
3. `srw print <id> --dry-run`, then `srw print <id>`. If a check fails, report it. Do not work around it with `--spool` unless the player named a spool.
4. Run `srw watch` in the background and look at the frames it names as they arrive. Check most closely around the first layer, about 10 minutes in, and near the end of tall parts. Spaghetti, a part loose or knocked over, an empty plate partway through, or a blob growing on the nozzle are failures. Then run `p1s pause` and tell the player. Run `p1s stop` only when the player says so, or when the print is plainly ruined and continuing risks the printer.
5. When the watch exits, report the outcome. It is already written on the print record; add what you saw in `notes`.

Never send raw G-code, change temperatures or move axes, and never change the printer's settings or firmware. Those need someone at the printer.

## Changing code

- Slicing and printer code is in [p1s](https://github.com/brnzhg/p1s) (`~/Projects/p1s`); `slicing.py` here only calls it. Fix slicer and printer problems there.
- Workbench code adapts library interfaces to version files, builds and slicing. It holds no geometry. Geometry changes belong in the library, generalized so that another player could use them.
- Library changes happen in `ShoulderRest/` on a branch. Run its checks, commit there, then commit the submodule pointer here in a separate commit. Player data (scans, fitted placements, tuned parameters) stays in this repository.
- Shoulder scans live in `shoulders/<name>/` and are tracked with Git LFS. Never edit a scan in place. Add a new directory instead, because existing versions reference the old one by name.
- Keep the version file format backward compatible. Old versions must still resolve and build. When a format change is unavoidable, migrate every file under `versions/` in the same commit.
- Slicer profiles use Bambu Studio setting keys. Slicing fails on any override the sliced project does not carry, which catches misspellings.

## Validation

Run `uv run python -m unittest discover -s tests`, `uv run mypy src tests` and `uv run ruff check .`. After changing the library or the build code, also build a recent version with `srw build <id> --force` and look at its renders.

## Files

- `versions/`, `materials/`, `shoulders/`, `slicer/`, `workbench.toml`: tracked data and settings.
- `builds/`: generated output, ignored. Rebuild it rather than committing it.
- `ShoulderRest/`: the library submodule.
