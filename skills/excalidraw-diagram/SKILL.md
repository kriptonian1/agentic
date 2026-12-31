---
name: excalidraw-diagram
description: >-
  Generate Excalidraw diagrams (.excalidraw files) programmatically via a bundled
  Python scaffold — never by hand-authoring JSON. Use whenever the user asks to
  create, produce, draw, update, or regenerate an Excalidraw diagram: architecture
  maps, service/request-flow diagrams, sequence/state visuals, or any .excalidraw
  file. Trigger even when they just say "make a diagram of X", "sketch the flow
  for Y", or "add an Excalidraw for this subsystem" without naming Excalidraw
  explicitly, as long as a .excalidraw file is the intended output. The scaffold
  enforces a consistent hand-drawn house style, auto-sizes every box to its text,
  and refuses to emit a file with overlapping boxes or arrows crossing text —
  turning silent rendering bugs into generation-time errors.
---

# Excalidraw diagrams

Excalidraw files are big JSON blobs: ~25 fields per element, unique ids, a
fractional-index z-order, and — the failure that actually bites — text that
silently overflows its box the moment a line is wider than the box or wraps into
more rows than the box is tall. You cannot eyeball any of this in JSON. So the
rule is simple:

**Generate the `.excalidraw` file with a short throwaway Python script that
imports the bundled scaffold. Never hand-author or hand-edit the JSON.**

The scaffold ([`scripts/excalidraw_gen.py`](scripts/excalidraw_gen.py)) owns
everything mechanical and error-prone; your script only describes *layout*.

## Quickstart

`<skill-dir>` below is the folder that holds this SKILL.md.

1. Read the worked example — [`references/example_generator.py`](references/example_generator.py).
   It is the canonical shape: a lane of boxes with real symbol names, a
   datastore cylinder, arrows, and a plain-English flow panel beside it.
2. Copy it to a throwaway path (e.g. the scratchpad, or a `_gen_<slug>.py` next
   to where the diagram will live), point its `sys.path.insert` at
   `<skill-dir>/scripts`, and rewrite `build()` with your boxes, labels,
   and arrows.
3. Run your copy, writing the `.excalidraw` wherever this repo keeps diagrams:

   ```bash
   python3 _gen_<slug>.py <slug>.excalidraw
   ```

   The script **self-verifies** — if a box is too small, two boxes overlap, or
   an arrow crosses a text box, it raises and writes nothing. Fix the layout and
   re-run until it prints `... fit + no-collision verified`. (To preview the
   scaffold end-to-end first, run the example itself:
   `python3 <skill-dir>/references/example_generator.py /tmp/example.excalidraw`.)
4. Delete the throwaway generator (the guidance is "throwaway script" — the
   `.excalidraw` is the artifact we keep). If the repo indexes its docs, add the
   one-line entry there too. Check the project guide (e.g. `CLAUDE.md`) for where
   diagrams are stored and how they're indexed.

You can sanity-check the smoke demo any time:

```bash
python3 <skill-dir>/scripts/excalidraw_gen.py /tmp/demo.excalidraw
```

## The scaffold API

Full docstrings live in the script; the surface you actually use:

- `Diagram(seed=1)` — accumulator. Output is deterministic for a given seed, so
  re-running produces a byte-identical file and git diffs stay meaningful.
- `d.box(x, y, text, *, font_size=20, pad=16, min_width=0, width=None, height=None, wrap_chars=None, fill="transparent")`
  → `Box`. A rounded rectangle with a centered, bound label, **auto-sized to its
  text**. Pass `wrap_chars` to word-wrap long labels; pass `width`/`height` to
  pin dimensions (e.g. to align a row) — the call then *asserts* the text still
  fits and fails loudly if not.
- `d.cylinder(x, y, text, ...)` → `Box`. A datastore (box + ellipse cap).
- `d.label(x, y, text, *, font_size=20, align="left", obstacle=True)` →
  free-standing text (titles, flow-panel copy). Registered as an obstacle so
  arrows and other text steer around it.
- `d.connect(source, target, source_side="bottom", target_side="top", *, elbow=True)`
  — arrow between two box edges, routed as a crisp orthogonal elbow. It
  auto-excludes its own two boxes from the crossing check.
- `d.arrow(start, end, *, waypoints=None, ignore=None)` — low-level arrow
  through absolute points; `ignore` lists boxes whose borders it may touch.
- `fit_width(texts, font_size=20, pad=16)` — the smallest width fitting the
  widest line across `texts`. Use it to align a row/column instead of guessing a
  number (a later rename then can't silently overflow).
- `d.verify()` — run the checks early; `d.save(path)` — verify, then write and
  re-read to confirm valid JSON.
- Sides are `"top" | "bottom" | "left" | "right"`; `Box` exposes `.cx`, `.cy`,
  `.edge(side)`.

If a diagram needs an element the scaffold doesn't have yet (a diamond, a dashed
line, a coloured accent), **add a small factory method to the scaffold** reusing
`_base(...)` for the field set — don't drop back to hand-writing JSON for that
one element.

## House style

The scaffold already applies all of this; keep to it so every diagram shares one
consistent look:

- Hand-drawn look: `fontFamily: 5` (Excalifont), `roughness: 1`,
  `strokeWidth: 2`, `strokeColor: "#1e1e1e"`.
- **No colour fills** — `backgroundColor: "transparent"`. Rely on layout and
  labels, not colour, to carry meaning.
- Rounded rectangles (`roundness: {"type": 3}`); crisp arrows
  (`roundness: null`, `endArrowhead: "arrow"`, explicit points).
- A DB cylinder is a rectangle with an ellipse sitting on its top edge
  (`d.cylinder`).

If the repo already has `.excalidraw` files, open one in Excalidraw to see the
target aesthetic; otherwise the rules above fully define it.

## What the scaffold guarantees (so you can trust it)

Two things overflow a diagram in practice, and the scaffold makes both a
generation-time failure rather than something you discover on screen:

- **Box fit.** Every box is sized from its pre-wrapped text; a pinned `width`/
  `height` that is too small raises an `AssertionError` naming the box and the
  size it needed. Excalidraw re-wraps long lines into extra rows, so a box that
  looks fine in JSON can overflow visually — pre-wrapping + the assertion is
  what prevents that.
- **No collisions.** `save()` refuses to write if any two text boxes overlap
  (AABB test) or any arrow segment passes through a text box's interior
  (Liang–Barsky segment-vs-rect, with the box slightly inset so an arrow merely
  landing on a border isn't a false positive). Route shared-dependency arrows
  out into empty margins rather than fanning them through inner boxes.

When `save()` fails, it is telling you the layout is wrong — adjust coordinates
or widths, don't suppress the check.

## Content split (for architecture/flow diagrams)

Keep two registers, so the file serves both navigation and comprehension:

- The **architecture map** keeps real symbol names — the actual functions,
  types, and table names from the code (handler, service, repo, the table) — so
  a reader can jump from the picture straight to the source.
- The **flow detail** goes in separate panels written in **plain English for a
  reader with no code context**: lead with what each step does and why, and
  demote internal names to a small `in code:` footer at the bottom of the panel.

The worked example shows both registers side by side.
