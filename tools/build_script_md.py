#!/usr/bin/env python3
"""Regenerate docs/SCRIPT.md from data/script.json (lines are stored in play order)."""
import json, os
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
d = json.load(open(os.path.join(root, "data", "script.json")))
SEC = {"intro": "Opening", "a": "Day One: the hall", "d1": "Day One: dinner", "n1": "Night One", "d2": "Day Two", "c": "Day Two: the search",
       "f1": "Flashback: the story everyone knows", "h": "Day Two: her hair", "m": "Night Two", "r": "Day Three: her room", "d3": "Day Three",
       "p": "Day Three: the phone call", "k": "Night Three: the kitchen table", "f2": "Flashback: what happened", "d4": "Day Four",
       "n4": "Night Four", "end": "Ending: the light", "den": "Ending: the door"}
out = ["# Count to a Thousand: script", "", "Generated from `data/script.json` by `tools/build_script_md.py`. Italics are Lisa's thoughts (voice-over); the rest is spoken aloud.", "Sections follow play order, so some days appear in several parts."]
cur = None
for lid, (who, text) in d["lines"].items():
    key = lid.split("_")[1]
    key = "intro" if key.startswith("intro") else key
    title = SEC[key]
    if title != cur: out += ["", f"## {title}", ""]; cur = title
    out.append(f"*{text}*  " if d["speakers"][who].get("inner") else f"**{d['speakers'][who]['name']}:** {text}  ")
open(os.path.join(root, "docs", "SCRIPT.md"), "w").write("\n".join(out) + "\n")
