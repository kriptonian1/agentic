#!/usr/bin/env python3
"""Worked example: a throwaway generator for one `.excalidraw` diagram.

This is the shape every diagram script should take — it describes *layout only*
and leans on `excalidraw_gen` for field sets, sizing, house style, and the
fit/overlap/crossing checks. Copy it, rename, edit the boxes and arrows, run it.
The names below (Handler/Service/Client/table) are generic placeholders —
replace them with the real symbols from whatever you're diagramming.

    python example_generator.py <out>.excalidraw

Note the deliberate content split the house style asks for:
  * the architecture MAP (left) keeps real symbol names for navigation —
    handler/service/client/repo, the table name;
  * the FLOW PANEL (right) explains the same path in plain English for a reader
    with no code context, demoting internal names to a small `in code:` footer.

Run with no argument to write to a temp path and just prove it verifies.
"""

import os
import sys

# Import the scaffold whether run from the skill root or the references/ dir.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from excalidraw_gen import Diagram, fit_width  # noqa: E402


def build() -> Diagram:
    diagram = Diagram()

    # --- title ---------------------------------------------------------------
    diagram.label(40, 24, "Create request — write path", font_size=30)

    # --- architecture map: one vertical lane of real symbols -----------------
    # Compute ONE width that fits every label, so the lane is a clean aligned
    # column and no future rename can silently overflow. Height auto-sizes.
    handler_text = "Handler.Create\n(transport layer)"
    service_text = "Service.Create\n(business logic)"
    client_text = "Client.Call\n(downstream API)"
    table_text = "primary_table\n(datastore)"
    lane_x = 60
    lane_w = fit_width([handler_text, service_text, client_text, table_text], font_size=20)

    handler = diagram.box(lane_x, 110, handler_text, width=lane_w, font_size=20)
    service = diagram.box(lane_x, 250, service_text, width=lane_w, font_size=20)
    client = diagram.box(lane_x, 390, client_text, width=lane_w, font_size=20)
    table = diagram.cylinder(lane_x, 540, table_text, width=lane_w, font_size=20)

    diagram.connect(handler, service, "bottom", "top")
    diagram.connect(service, client, "bottom", "top")
    diagram.connect(client, table, "bottom", "top")

    # --- flow panel: plain English, no code context needed -------------------
    panel_x = 440
    diagram.label(panel_x, 110,
                  "What happens, step by step", font_size=24)
    steps = [
        "1. The client sends a request. The handler only parses and\n"
        "   validates it, then delegates — no business logic here.",
        "2. The service applies the business rules and writes its changes\n"
        "   inside one transaction, so a failure leaves no partial state.",
        "3. It calls a downstream dependency; a failure rolls the\n"
        "   transaction back, a success lets it commit.",
        "4. The committed result is persisted in the datastore and\n"
        "   returned to the client.",
    ]
    step_y = 160
    for step in steps:
        block = diagram.label(panel_x, step_y, step, font_size=18)
        step_y += block["height"] + 22

    diagram.label(panel_x, step_y + 8,
                  "in code: Handler.Create -> Service.Create ->\n"
                  "Client.Call -> repo.Save (one transaction).",
                  font_size=14)

    return diagram


if __name__ == "__main__":
    if len(sys.argv) > 1:
        out = sys.argv[1]
    else:
        import tempfile
        out = tempfile.mktemp(suffix=".excalidraw")
    build().save(out)
