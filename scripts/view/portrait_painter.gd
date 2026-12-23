class_name PortraitPainter
extends RefCounted
## Headshots for the menus (Castro's final grid, 23 Dec 2026), from res://data/portraits/<id>.json
## (tools/portraits/cut_grid.py): 80 x 64 pixels, ear at x 30. Each wears their own kit (Roc and Teo navy,
## the stage players their stage's colours); the tank top is marked so it can be repainted if needed.

const SIZE := Vector2i(80, 64)
static var _data := {}


static func exists(id: String) -> bool:
	return FileAccess.file_exists("res://data/portraits/%s.json" % id)


static func _load(id: String) -> Dictionary:
	if _data.has(id):
		return _data[id]
	var f := FileAccess.open("res://data/portraits/%s.json" % id, FileAccess.READ)
	if f == null:
		return {}
	var d: Dictionary = JSON.parse_string(f.get_as_text())
	var out := {"w": int(d["w"]), "h": int(d["h"]), "rgba": Marshalls.base64_to_raw(d["rgba"]),
		"labels": Marshalls.base64_to_raw(d["labels"])}
	_data[id] = out
	return out


## The headshot in its own colours, or null if missing.
static func texture(id: String) -> ImageTexture:
	var d := _load(id)
	if d.is_empty():
		return null
	return ImageTexture.create_from_image(Image.create_from_data(d["w"], d["h"], false, Image.FORMAT_RGBA8, d["rgba"]))


## kit: 3 colours light to dark; trim (stripes): 2. Returns null if the portrait is missing.
static func paint(id: String, kit: PackedColorArray, trim: PackedColorArray) -> ImageTexture:
	var d := _load(id)
	if d.is_empty():
		return null
	var px: PackedByteArray = (d["rgba"] as PackedByteArray).duplicate()
	var labels: PackedByteArray = d["labels"]
	for i in labels.size():
		var l := labels[i]
		if l == 255:
			continue
		var c: Color = kit[l] if l < 3 else trim[l - 3]
		px[i * 4] = c.r8
		px[i * 4 + 1] = c.g8
		px[i * 4 + 2] = c.b8
	return ImageTexture.create_from_image(Image.create_from_data(d["w"], d["h"], false, Image.FORMAT_RGBA8, px))
