#!/usr/bin/env python3
"""Regenerate data/tuning.tres from the defaults in scripts/data/tuning.gd.
Only needed when a new tuning value is added; after that, tune the .tres directly."""
import os, re
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(root, "scripts/data/tuning.gd")).read()
out = ['[gd_resource type="Resource" script_class="Tuning" load_steps=2 format=3]', '',
       '[ext_resource type="Script" path="res://scripts/data/tuning.gd" id="1_tuning"]', '',
       '[resource]', 'script = ExtResource("1_tuning")']
for m in re.finditer(r'@export var (\w+): (float|int) = ([-\d.]+)', src):
    name, typ, val = m.groups()
    if typ == "float" and "." not in val:
        val += ".0"
    out.append(f"{name} = {val}")
open(os.path.join(root, "data/tuning.tres"), "w").write("\n".join(out) + "\n")
print(len(out) - 6, "values written")
