class_name SpritePainter
extends RefCounted
## Paints the sprite sets in res://data/sprites/ with a character's colours.
## A set holds label maps (one byte per pixel naming a colour slot: hair0-3, skin0-3, kit0-2,
## trim0-1, ink; 255 = transparent), made from Castro's Roc sheet by tools/sprites/. The head sets
## (head_<id>, 24 Dec) also use hx0-7 and sx0-7: eight steps along the hair and skin ramps, light to dark,
## for the finer shading of Castro's heads.
## Painting at load time lets one body serve every character and every stage kit.

const INK := Color8(26, 16, 16)
## Eye whites in the option 2 heads (24 Dec 2026): fixed, like the ink.
const EYE := Color8(250, 248, 240)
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
		var cls := l.rstrip("0123456789")
		var idx := int(l.substr(cls.length()))
		var c: Color
		if cls == "ink":
			c = INK
		elif cls == "eye":
			c = EYE
		elif cls == "hx" or cls == "sx":
			c = ramp_at(ramps["hair" if cls == "hx" else "skin"], idx / 7.0)
		else:
			c = ramps[cls][idx]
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


## A colour along a ramp (index 0 lightest), f from 0 (first colour) to 1 (last).
static func ramp_at(r: PackedColorArray, f: float) -> Color:
	var pos := clampf(f, 0.0, 1.0) * (r.size() - 1)
	var i := mini(int(floor(pos)), r.size() - 2)
	return r[i].lerp(r[i + 1], pos - i)


## The sunglasses version of a set (Melbourne), if it has one: the head sets (head_<id>) already draw
## Bruce's and Jess's sunglasses, so they are used as they are.
static func with_shades(set_name: String) -> String:
	var shaded := set_name + "_shades"
	return shaded if FileAccess.file_exists("res://data/sprites/%s.json" % shaded) else set_name
