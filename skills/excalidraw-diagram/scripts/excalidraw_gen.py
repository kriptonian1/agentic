"""Reusable scaffold for generating `.excalidraw` diagrams.

Why this exists
---------------
Excalidraw files are large JSON blobs where every element needs ~25 fields, ids
must be unique, z-order is a fractional-index string, and — the real killer —
text silently overflows its box whenever a line is wider than the box or wraps
into more rows than the box is tall. Hand-authoring that JSON is hopeless, and
re-deriving the geometry math for every diagram is how bugs get reshipped.

So this module owns the mechanical parts once:

  * element factories that emit the full field set with the hand-drawn house
    style already applied (no colour fills, crisp arrow elbows);
  * `Diagram.box()` auto-sizes a labelled box from its text and *asserts it
    fits*, so a too-small box fails generation instead of shipping broken;
  * `Diagram.save()` refuses to write unless no two text boxes overlap and no
    arrow segment plows through a text box (Liang–Barsky segment-vs-rect), then
    re-reads the file to confirm it is valid JSON.

A per-diagram generator is then a short, readable script that only describes
*layout* (which boxes, where, which arrows) and imports this for the rest. See
`references/example_generator.py` for a worked example, and run this file
directly (`python excalidraw_gen.py`) for a self-test / smoke demo.

Deterministic on purpose: seeds, nonces and the `updated` stamp come from a
seeded PRNG and a fixed epoch, so re-running the same generator produces a
byte-identical file and git diffs stay meaningful.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass

# --- house style (hand-drawn look; documented in SKILL.md) --------------------
STROKE = "#1e1e1e"
FONT_FAMILY = 5          # Excalifont — the hand-drawn face
ROUGHNESS = 1            # hand-drawn, not CAD-precise
LINE_HEIGHT = 1.3        # Excalidraw's Excalifont line-height (see template)
CHAR_WIDTH_RATIO = 0.6   # average glyph advance as a fraction of font size
FIXED_UPDATED = 1_700_000_000_000  # fixed ms stamp -> reproducible diffs

# Excalidraw z-order uses fractional-index strings from this base-62 alphabet
# (the `fractional-indexing` lib). Sequential keys are exactly what Excalidraw
# would assign to freshly created elements: a0..az, then b00..bzz, then c000...
_BASE62 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def _fractional_index(position: int) -> str:
    """Return the `position`-th sequential Excalidraw fractional index.

    Strictly increasing in `position`, so array order == visual z-order and
    Excalidraw keeps the indices instead of regenerating them on import.
    """
    header = 0
    capacity = 62
    while position >= capacity:
        position -= capacity
        header += 1
        capacity *= 62
    digits = []
    for _ in range(header + 1):
        digits.append(_BASE62[position % 62])
        position //= 62
    return _BASE62[36 + header] + "".join(reversed(digits))


def wrap(text: str, max_chars: int) -> str:
    """Greedy word-wrap to `max_chars` per line, preserving explicit newlines.

    Pre-wrapping yourself (rather than letting Excalidraw reflow) is what makes
    box height predictable — the box is sized for exactly these lines.
    """
    out_lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        current = ""
        for word in words:
            candidate = word if not current else current + " " + word
            if len(candidate) > max_chars and current:
                out_lines.append(current)
                current = word
            else:
                current = candidate
        out_lines.append(current)
    return "\n".join(out_lines)


def _measure(text: str, font_size: int) -> tuple[float, float]:
    """Return the (width, height) the text occupies at this font size."""
    lines = text.split("\n")
    # Capitals and '_' run wider than the average glyph (SCREAMING_CASE clips otherwise).
    longest = max((len(line) + 0.25 * sum(c.isupper() or c == "_" for c in line) for line in lines), default=0)
    width = longest * font_size * CHAR_WIDTH_RATIO
    height = len(lines) * font_size * LINE_HEIGHT
    return width, height


def fit_width(texts: list[str], font_size: int = 20, pad: int = 16) -> float:
    """Smallest box width that fits the widest line across all `texts`.

    Aligning a row or column to one width is the most common layout need; use
    this instead of guessing a number, so a later text change can't silently
    make the pinned width too small (it would just be recomputed).
    """
    widest = max((_measure(one, font_size)[0] for one in texts), default=0)
    return widest + 2 * pad


@dataclass
class _Obstacle:
    """A rectangle that holds text — the thing arrows must not cross and that
    must not overlap another. `box_id` ties it back to its rectangle so an
    arrow can be told to ignore its own endpoints; `label` is for error text."""

    x: float
    y: float
    width: float
    height: float
    label: str
    box_id: str | None


@dataclass
class Box:
    """Handle returned by `Diagram.box()` / `.cylinder()`. Carries the geometry
    later calls (`connect`, manual arrows) need to find edges."""

    id: str
    x: float
    y: float
    width: float
    height: float

    @property
    def cx(self) -> float:
        return self.x + self.width / 2

    @property
    def cy(self) -> float:
        return self.y + self.height / 2

    def edge(self, side: str) -> tuple[float, float]:
        """Midpoint of one side: 'top' | 'bottom' | 'left' | 'right'."""
        mids = {
            "top": (self.cx, self.y),
            "bottom": (self.cx, self.y + self.height),
            "left": (self.x, self.cy),
            "right": (self.x + self.width, self.cy),
        }
        return mids[side]


class Diagram:
    """Accumulates elements, enforces fit + no-collision, then writes the file.

    Typical use::

        d = Diagram()
        api = d.box(40, 40, "API\\ncontroller", min_width=200)
        svc = d.box(40, 200, "service", min_width=200)
        d.connect(api, svc, "bottom", "top")
        d.save("my_flow.excalidraw")
    """

    def __init__(self, seed: int = 1):
        self._rng = random.Random(seed)
        self._z = 0
        self._id_counter = 0
        self.elements: list[dict] = []
        self._obstacles: list[_Obstacle] = []

    # -- id / field-set plumbing ---------------------------------------------
    def _next_z(self) -> str:
        index = _fractional_index(self._z)
        self._z += 1
        return index

    def _base(self, kind: str, x: float, y: float, w: float, h: float) -> dict:
        """The field set Excalidraw requires on every element."""
        element_id = f"el{self._id_counter}"
        self._id_counter += 1
        return {
            "id": element_id,
            "type": kind,
            "x": x,
            "y": y,
            "width": w,
            "height": h,
            "angle": 0,
            "strokeColor": STROKE,
            "backgroundColor": "transparent",
            "fillStyle": "solid",
            "strokeWidth": 2,
            "strokeStyle": "solid",
            "roughness": ROUGHNESS,
            "opacity": 100,
            "groupIds": [],
            "frameId": None,
            "roundness": None,
            "seed": self._rng.randint(1, 2**31),
            "version": 1,
            "versionNonce": self._rng.randint(1, 2**31),
            "isDeleted": False,
            "boundElements": [],
            "updated": FIXED_UPDATED,
            "link": None,
            "locked": False,
            "index": self._next_z(),
        }

    def _text_element(
        self,
        text: str,
        x: float,
        y: float,
        font_size: int,
        align: str,
        container_id: str | None,
    ) -> dict:
        width, height = _measure(text, font_size)
        element = self._base("text", x, y, width, height)
        element.update(
            {
                "strokeWidth": 1,
                "text": text,
                "originalText": text,
                "fontSize": font_size,
                "fontFamily": FONT_FAMILY,
                "textAlign": align,
                "verticalAlign": "middle" if container_id else "top",
                "containerId": container_id,
                "autoResize": True,
                "lineHeight": LINE_HEIGHT,
                "baseline": round(font_size * 0.8),
            }
        )
        return element

    # -- nodes ----------------------------------------------------------------
    def box(
        self,
        x: float,
        y: float,
        text: str,
        *,
        font_size: int = 20,
        pad: int = 16,
        min_width: float = 0,
        width: float | None = None,
        height: float | None = None,
        wrap_chars: int | None = None,
        fill: str = "transparent",
    ) -> Box:
        """A rounded rectangle with a centered, bound label. Auto-sizes to fit.

        Pass `width`/`height` to pin dimensions (e.g. to align a row of boxes);
        the call then *asserts* the text still fits and fails loudly if not —
        that assertion is the whole point, it turns "text overflowed the box"
        from a silent rendering bug into a generation-time error.
        """
        if wrap_chars is not None:
            text = wrap(text, wrap_chars)
        content_w, content_h = _measure(text, font_size)
        need_w = max(min_width, content_w + 2 * pad)
        need_h = content_h + 2 * pad
        box_w = width if width is not None else need_w
        box_h = height if height is not None else need_h

        assert box_w >= content_w + 2 * pad - 0.5, (
            f"box at ({x},{y}) too NARROW for text {text!r}: "
            f"need >= {content_w + 2 * pad:.0f}px, got {box_w:.0f}px"
        )
        assert box_h >= content_h + 2 * pad - 0.5, (
            f"box at ({x},{y}) too SHORT for text {text!r}: "
            f"need >= {content_h + 2 * pad:.0f}px, got {box_h:.0f}px"
        )

        rect = self._base("rectangle", x, y, box_w, box_h)
        rect["roundness"] = {"type": 3}
        rect["backgroundColor"] = fill
        text_x = x + pad
        text_y = y + (box_h - content_h) / 2
        label = self._text_element(text, text_x, text_y, font_size, "center", rect["id"])
        rect["boundElements"] = [{"type": "text", "id": label["id"]}]

        self.elements.append(rect)
        self.elements.append(label)
        self._obstacles.append(
            _Obstacle(x, y, box_w, box_h, text.replace("\n", " "), rect["id"])
        )
        return Box(rect["id"], x, y, box_w, box_h)

    def cylinder(self, x: float, y: float, text: str, **kwargs) -> Box:
        """A datastore: a box with an ellipse sitting on its top edge."""
        box = self.box(x, y, text, **kwargs)
        cap_h = 22
        ellipse = self._base("ellipse", box.x, box.y - cap_h / 2, box.width, cap_h)
        self.elements.append(ellipse)
        return box

    def label(
        self,
        x: float,
        y: float,
        text: str,
        *,
        font_size: int = 20,
        align: str = "left",
        obstacle: bool = True,
    ) -> dict:
        """Free-standing text (titles, panel copy). Registered as an obstacle
        by default so arrows and other text steer around it."""
        element = self._text_element(text, x, y, font_size, align, None)
        self.elements.append(element)
        if obstacle:
            self._obstacles.append(
                _Obstacle(
                    x, y, element["width"], element["height"],
                    text.replace("\n", " "), None,
                )
            )
        return element

    # -- arrows ---------------------------------------------------------------
    def arrow(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        *,
        waypoints: list[tuple[float, float]] | None = None,
        ignore: list[Box] | None = None,
    ) -> dict:
        """Crisp elbow arrow through absolute points. `waypoints` are the
        interior bends. `ignore` lists boxes whose interiors this arrow is
        allowed to touch (its own endpoints), so connecting to a box border
        isn't flagged as crossing it."""
        points_abs = [start, *(waypoints or []), end]
        base_x, base_y = points_abs[0]
        rel = [[px - base_x, py - base_y] for px, py in points_abs]
        xs = [p[0] for p in rel]
        ys = [p[1] for p in rel]
        element = self._base(
            "arrow", base_x, base_y, max(xs) - min(xs), max(ys) - min(ys)
        )
        element.update(
            {
                "points": rel,
                "startArrowhead": None,
                "endArrowhead": "arrow",
                "startBinding": None,
                "endBinding": None,
                "lastCommittedPoint": None,
            }
        )
        # `_ignore_ids` is stripped before writing (leading underscore).
        element["_ignore_ids"] = [b.id for b in (ignore or [])]
        self.elements.append(element)
        return element

    def connect(
        self,
        source: Box,
        target: Box,
        source_side: str = "bottom",
        target_side: str = "top",
        *,
        elbow: bool = True,
    ) -> dict:
        """Arrow from one box's edge to another's. Auto-excludes both boxes
        from the crossing check (their borders are the intended endpoints).
        With `elbow`, routes as an orthogonal L through the midpoint."""
        start = source.edge(source_side)
        end = target.edge(target_side)
        waypoints = None
        if elbow and start[0] != end[0] and start[1] != end[1]:
            if source_side in ("top", "bottom"):
                mid_y = (start[1] + end[1]) / 2
                waypoints = [(start[0], mid_y), (end[0], mid_y)]
            else:
                mid_x = (start[0] + end[0]) / 2
                waypoints = [(mid_x, start[1]), (mid_x, end[1])]
        return self.arrow(start, end, waypoints=waypoints, ignore=[source, target])

    # -- verification ---------------------------------------------------------
    @staticmethod
    def _aabb_overlap(a: _Obstacle, b: _Obstacle, gap: float = 2) -> bool:
        return not (
            a.x + a.width + gap <= b.x
            or b.x + b.width + gap <= a.x
            or a.y + a.height + gap <= b.y
            or b.y + b.height + gap <= a.y
        )

    @staticmethod
    def _segment_hits_rect(
        p1: tuple[float, float],
        p2: tuple[float, float],
        rect: _Obstacle,
        inset: float = 6,
    ) -> bool:
        """Liang–Barsky: does the open segment cross the rect interior?

        The rect is inset a little so a segment that merely grazes the border
        (an arrow endpoint landing on a box edge) does not count as a crossing.
        """
        x_min = rect.x + inset
        y_min = rect.y + inset
        x_max = rect.x + rect.width - inset
        y_max = rect.y + rect.height - inset
        if x_max <= x_min or y_max <= y_min:
            return False
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        t0, t1 = 0.0, 1.0
        for edge_p, edge_q in (
            (-dx, p1[0] - x_min),
            (dx, x_max - p1[0]),
            (-dy, p1[1] - y_min),
            (dy, y_max - p1[1]),
        ):
            if edge_p == 0:
                if edge_q < 0:
                    return False  # parallel to this slab and outside it
                continue
            t = edge_q / edge_p
            if edge_p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
        return True

    def verify(self) -> None:
        """Raise AssertionError on the first overlap or arrow crossing.

        Called automatically by `save()`; call it directly if you want to fail
        early mid-build.
        """
        for first in range(len(self._obstacles)):
            for second in range(first + 1, len(self._obstacles)):
                box_a, box_b = self._obstacles[first], self._obstacles[second]
                assert not self._aabb_overlap(box_a, box_b), (
                    f"text boxes overlap: {box_a.label!r} and {box_b.label!r}"
                )
        for element in self.elements:
            if element["type"] != "arrow":
                continue
            ignore_ids = set(element.get("_ignore_ids", []))
            base_x, base_y = element["x"], element["y"]
            abs_points = [(base_x + px, base_y + py) for px, py in element["points"]]
            for seg_start, seg_end in zip(abs_points, abs_points[1:]):
                for rect in self._obstacles:
                    if rect.box_id in ignore_ids:
                        continue
                    assert not self._segment_hits_rect(seg_start, seg_end, rect), (
                        f"arrow segment {seg_start}->{seg_end} crosses text box "
                        f"{rect.label!r}"
                    )

    def save(self, path: str) -> None:
        """Verify, then write the file and confirm it re-reads as valid JSON."""
        self.verify()
        payload = {
            "type": "excalidraw",
            "version": 2,
            "source": "https://excalidraw.com",
            "elements": [
                {key: value for key, value in element.items() if not key.startswith("_")}
                for element in self.elements
            ],
            "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None},
            "files": {},
        }
        with open(path, "w") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False)
        with open(path) as handle:
            json.load(handle)  # fail here rather than in Excalidraw
        print(
            f"wrote {path}: {len(payload['elements'])} elements, "
            f"{len(self._obstacles)} text boxes — fit + no-collision verified"
        )


def _demo(path: str) -> None:
    """Smoke test: build a tiny valid diagram exercising every helper."""
    diagram = Diagram()
    diagram.label(40, 20, "Demo — request flow", font_size=28)
    handler = diagram.box(40, 100, "handler", min_width=220)
    service = diagram.box(40, 240, "service", min_width=220)
    store = diagram.cylinder(40, 400, "datastore", min_width=220)
    worker = diagram.box(360, 240, "background\nworker", min_width=180, wrap_chars=18)
    diagram.connect(handler, service, "bottom", "top")
    diagram.connect(service, store, "bottom", "top")
    diagram.connect(service, worker, "right", "left")
    diagram.save(path)


if __name__ == "__main__":
    import sys
    import tempfile

    out = sys.argv[1] if len(sys.argv) > 1 else tempfile.mktemp(suffix=".excalidraw")
    _demo(out)
