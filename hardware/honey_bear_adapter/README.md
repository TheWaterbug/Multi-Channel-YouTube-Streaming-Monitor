# Honey-bear jar transfer adapter

A 3D-printable **double-female threaded coupler** that mates two 8 oz honey-bear
bottle necks mouth-to-mouth, so you can invert one into the other and transfer
honey with **zero leakage**.

![preview](preview.png)

## How it seals

Screw threads always weep slightly along the helix, so this part does **not**
rely on them for the seal. It has a solid **central flange** midway along its
length. As each bottle is tightened, the flat top rim (lip) of its neck is
pressed against the flange face — a flat **face-seal**, which is what actually
stops leaks. A central bore through the flange lets honey flow through when the
assembly is inverted. Honey's viscosity makes the face-seal very forgiving.

```
   bottle A neck  ─┐        ┌─ bottle B neck
                   ▼        ▼
        ╔══════════╗        ╔══════════╗
   ═════╣ female   ║ flange ║ female   ╠═════   <- one printed part
        ║ thread   ║  (seal ║ thread   ║
   ═════╣          ║  + bore)║         ╠═════
        ╚══════════╝        ╚══════════╝
```

## Files

| file | purpose |
|------|---------|
| `honey_bear_adapter_38-400.step` | **send this to your slicer** (Bambu Studio, etc.) |
| `honey_bear_adapter_38-400.stl`  | mesh, if you prefer STL |
| `honey_bear_adapter.py`          | parametric generator (edit + re-run to change fit) |
| `preview.png`                    | render of the part and a cutaway |

## Default dimensions (SPI/GPI **38-400** neck finish)

- Thread OD 37.85 mm, root 35.20 mm, 6 TPI (4.23 mm pitch), single start
- 0.25 mm radial clearance (threads by hand on an FDM print)
- Central flange: 3 mm thick, 30 mm flow bore
- Overall: ~47 mm across (hex grip), 21 mm tall

## If the fit isn't right

Honey-bear necks vary between suppliers. If it's loose, tight, or the wrong
size, measure your bottle with calipers and edit the constants at the top of
`honey_bear_adapter.py`, then re-run:

```bash
pip install cadquery
python honey_bear_adapter.py
```

Key knobs:

- `THREAD_MAJOR_D` / `THREAD_MINOR_D` — thread outside & root diameters
- `PITCH` (or `TPI`) — distance between adjacent thread crests
- `CLEAR_RAD` — increase if it binds, decrease if it's sloppy
- `FLANGE_BORE_D` — flow-hole diameter (keep it smaller than the neck opening
  so the flange face still overlaps the bottle lip)

## Printing notes

- Print with the axis **vertical** (threads horizontal) for the cleanest thread.
- No supports needed; the lead-in chamfers self-start the bottle.
- For honey contact, use a food-safe filament (e.g. natural PLA/PETG) and be
  aware FDM layer lines aren't truly food-safe long-term — fine for occasional
  transfers, rinse and dry between uses.
