class_name SpritePainter
extends RefCounted
## Paints the sprite sets in res://data/sprites/ with a character's colours.
## A set holds label maps (one byte per pixel naming a colour slot: hair0-3, skin0-3, kit0-2,
## trim0-1, ink; 255 = transparent), made from Castro's Roc sheet by tools/sprites/.
## Painting at load time lets one body serve every character and every stage kit.

const INK := Color8(26, 16, 16)
## Frames every set must have (the poses the match screen draws).
const REQUIRED_FRAMES := ["idle", "run0", "run1", "run2", "run3", "run4", "run5", "run6", "run7",
	"bump", "set", "jump_hit", "spike", "dive", "celebrate"]

static var _sets := {}


static func load_set(set_name: String) -> Dictionary:
	if _sets.has(set_name):
		return _sets[set_name]
	var f := FileAccess.open("res://data/sprites/%s.json" % set_name, FileAccess.READ)
	if f == null:
		push_error("Sprite set missing: " + set_name)
		return {}
	var d: Dictionary = JSON.parse_string(f.get_as_text())
	var frames := {}
	for n in d["frames"]:
		var fr: Dictionary = d["frames"][n]
		frames[n] = {"w": int(fr["w"]), "h": int(fr["h"]), "ax": int(fr["ax"]), "ay": int(fr["ay"]),
			"data": Marshalls.base64_to_raw(fr["data"])}
	var s := {"labels": d["labels"], "frames": frames}
	_sets[set_name] = s
	return s


## ramps: {"hair": 4 colours, "skin": 4, "kit": 3, "trim": 2}.
## Returns {frame name: {"tex": ImageTexture, "ax": foot x, "ay": foot row}}.
static func paint(set_name: String, ramps: Dictionary) -> Dictionary:
	var s := load_set(set_name)
	if s.is_empty():
		return {}
	var lut := PackedByteArray()
	lut.resize(256 * 4)
	var labels: Array = s["labels"]
	for i in labels.size():
		var l: String = labels[i]
		var cls := l.rstrip("0123")
		var c: Color = INK if cls == "ink" else ramps[cls][int(l.right(1))]
		lut[i * 4] = c.r8
		lut[i * 4 + 1] = c.g8
		lut[i * 4 + 2] = c.b8
		lut[i * 4 + 3] = 255
	var out := {}
	for n in s["frames"]:
		var fr: Dictionary = s["frames"][n]
		var src: PackedByteArray = fr["data"]
		var px := PackedByteArray()
		px.resize(src.size() * 4)
		for k in src.size():
			var v := src[k] * 4
			px[k * 4] = lut[v]
			px[k * 4 + 1] = lut[v + 1]
			px[k * 4 + 2] = lut[v + 2]
			px[k * 4 + 3] = lut[v + 3]
		var img := Image.create_from_data(fr["w"], fr["h"], false, Image.FORMAT_RGBA8, px)
		out[n] = {"tex": ImageTexture.create_from_image(img), "ax": fr["ax"], "ay": fr["ay"]}
	return out
