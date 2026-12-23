class_name PixelText
extends RefCounted
## ROC N' BALL lettering. Original bold capitals (7 px cap height, 2 px strokes, rounded corners) in the
## "Platja" style Castro chose on 23 Dec 2026: cream face, orange lower band, brown outline, blue shadow.
##
## Glyphs come from data/fonts/caps7.json (tools/fonts/caps7/make_glyph_data.py). Each string is rendered
## once per style and scale into a small texture and cached. Rendering at the target scale (rather than
## scaling a 1x font) keeps the outline 1 px wide on big text, as on the approved sheet.
## Lower case is drawn as capitals, arcade style.

const DATA_PATH := "res://data/fonts/caps7.json"
const SHADOW_OFF := 1          # shadow offset in 1x pixels (scaled with the text)

const CREAM := Color("fff4d6")
const ORANGE := Color("ffb45a")
const BROWN := Color("462414")
const SEA_SHADOW := Color("1e5aaa")
const SELECTED := Color("ffc86e")
const CORAL := Color("f06450")
const SKY := Color("96c8ff")

## face: one colour for the whole letter; bands: colours top to bottom across the 7 cap rows (rows above the
## caps take the first colour, the cedilla the last); outline and shadow are optional.
const STYLES := {
	"hud": {"face": CREAM, "outline": BROWN},
	"hud_sel": {"face": SELECTED, "outline": BROWN},
	"score": {"bands": [CREAM, CREAM, CREAM, CREAM, ORANGE, ORANGE, ORANGE], "outline": BROWN},
	"banner": {"bands": [CREAM, CREAM, CREAM, CREAM, ORANGE, ORANGE, ORANGE], "outline": BROWN, "shadow": SEA_SHADOW},
	"banner_rival": {"bands": [CREAM, CREAM, CREAM, CREAM, CORAL, CORAL, CORAL], "outline": BROWN, "shadow": SEA_SHADOW},
	"banner_cool": {"bands": [CREAM, CREAM, CREAM, CREAM, SKY, SKY, SKY], "outline": BROWN, "shadow": SEA_SHADOW},
	"title": {"bands": [Color("fffae6"), Color("fffae6"), Color("fffae6"), Color("ffc86e"), Color("ffc86e"), Color("f08c3c"), Color("f08c3c")],
		"outline": BROWN, "shadow": SEA_SHADOW},
	"menu": {"face": CREAM, "outline": BROWN},
	"menu_sel": {"face": SELECTED, "outline": BROWN},
}

static var _rows := 11
static var _cap_top := 2
static var _cap_h := 7
static var _spacing := 1
static var _glyphs: Dictionary = {}      # char -> {"w": int, "bits": PackedByteArray (rows * w)}
static var _alias: Dictionary = {}       # char -> char
static var _cache: Dictionary = {}       # "style|scale|text" -> ImageTexture
const CACHE_MAX := 160


static func _load() -> void:
	if not _glyphs.is_empty():
		return
	var f := FileAccess.open(DATA_PATH, FileAccess.READ)
	if f == null:
		push_error("PixelText: cannot open " + DATA_PATH)
		return
	var d: Dictionary = JSON.parse_string(f.get_as_text())
	_rows = int(d["rows"])
	_cap_top = int(d["cap_top"])
	_cap_h = int(d["cap_h"])
	_spacing = int(d["spacing"])
	for ch in d["glyphs"]:
		var g: Dictionary = d["glyphs"][ch]
		var w := int(g["w"])
		var bits := PackedByteArray()
		bits.resize(_rows * w)
		var rows: Array = g["rows"]
		for r in _rows:
			var line: String = rows[r]
			for c in w:
				bits[r * w + c] = 1 if line[c] == "1" else 0
		_glyphs[ch] = {"w": w, "bits": bits}
	_alias = d["alias"]


static func has_char(ch: String) -> bool:
	_load()
	return _glyphs.has(ch) or _alias.has(ch)


static func glyph_count() -> int:
	_load()
	return _glyphs.size()


static func _glyph(ch: String) -> Dictionary:
	if _glyphs.has(ch):
		return _glyphs[ch]
	if _alias.has(ch):
		return _glyphs[_alias[ch]]
	return _glyphs["?"]


## Width of the letters in pixels at scale 1 (no outline or shadow).
static func width(s: String) -> int:
	_load()
	if s.is_empty():
		return 0
	var w := 0
	for ch in s:
		w += int(_glyph(ch)["w"])
	return w + _spacing * (s.length() - 1)


## Cap height in pixels at the given scale.
static func cap_height(scale: int = 1) -> int:
	_load()
	return _cap_h * scale


## Padding around the letters in a rendered image: room for the outline and the shadow.
static func pad(scale: int) -> int:
	return 2 + SHADOW_OFF * scale


## The 1x mask of a string: rows * width bytes, 1 = ink.
static func _mask(s: String) -> PackedByteArray:
	var w := width(s)
	var m := PackedByteArray()
	m.resize(_rows * w)
	var x := 0
	for ch in s:
		var g: Dictionary = _glyph(ch)
		var gw: int = g["w"]
		var bits: PackedByteArray = g["bits"]
		for r in _rows:
			for c in gw:
				if bits[r * gw + c]:
					m[r * w + x + c] = 1
		x += gw + _spacing
	return m


static func _dilate(m: PackedByteArray, w: int, h: int) -> PackedByteArray:
	var o := m.duplicate()
	for y in h:
		for x in w:
			if m[y * w + x]:
				continue
			var hit := false
			for dy in [-1, 0, 1]:
				var yy: int = y + dy
				if yy < 0 or yy >= h:
					continue
				for dx in [-1, 0, 1]:
					var xx: int = x + dx
					if xx >= 0 and xx < w and m[yy * w + xx]:
						hit = true
						break
				if hit:
					break
			if hit:
				o[y * w + x] = 1
	return o


static func _paint(data: PackedByteArray, m: PackedByteArray, c: Color) -> void:
	var r := c.r8
	var g := c.g8
	var b := c.b8
	for i in m.size():
		if m[i]:
			data[i * 4] = r
			data[i * 4 + 1] = g
			data[i * 4 + 2] = b
			data[i * 4 + 3] = 255


## Renders a string into an RGBA image: letters at (pad, pad), each 1x pixel as a scale x scale block.
static func render_image(s: String, style: String = "hud", scale: int = 1) -> Image:
	_load()
	var st: Dictionary = STYLES.get(style, STYLES["hud"])
	var tw := width(s)
	var tm := _mask(s)
	var p := pad(scale)
	var w := maxi(tw * scale + 2 * p, 1)
	var h := _rows * scale + 2 * p
	var m := PackedByteArray()
	m.resize(w * h)
	for y in _rows * scale:
		var src_row := (y / scale) * tw
		for x in tw * scale:
			if tm[src_row + x / scale]:
				m[(y + p) * w + x + p] = 1
	var data := PackedByteArray()
	data.resize(w * h * 4)
	if st.has("shadow"):
		var o := SHADOW_OFF * scale
		var sm := PackedByteArray()
		sm.resize(w * h)
		for y in range(o, h):
			for x in range(o, w):
				sm[y * w + x] = m[(y - o) * w + x - o]
		if st.has("outline"):
			sm = _dilate(sm, w, h)
		_paint(data, sm, st["shadow"])
	if st.has("outline"):
		_paint(data, _dilate(m, w, h), st["outline"])
	var bands: Array = st.get("bands", [])
	if bands.is_empty():
		_paint(data, m, st.get("face", CREAM))
	else:
		var cap_top := p + _cap_top * scale
		var cap_px := _cap_h * scale
		var n := bands.size()
		for y in h:
			var idx := clampi(floori(float((y - cap_top) * n) / cap_px), 0, n - 1)
			var c: Color = bands[idx]
			for x in w:
				var i := y * w + x
				if m[i]:
					data[i * 4] = c.r8
					data[i * 4 + 1] = c.g8
					data[i * 4 + 2] = c.b8
					data[i * 4 + 3] = 255
	return Image.create_from_data(w, h, false, Image.FORMAT_RGBA8, data)


static func texture(s: String, style: String = "hud", scale: int = 1) -> ImageTexture:
	var key := "%s|%d|%s" % [style, scale, s]
	if _cache.has(key):
		return _cache[key]
	if _cache.size() >= CACHE_MAX:
		_cache.clear()
	var tex := ImageTexture.create_from_image(render_image(s, style, scale))
	_cache[key] = tex
	return tex


## Draws a string with its baseline (bottom of the capitals) at pos.y. align: HORIZONTAL_ALIGNMENT_LEFT,
## _CENTER or _RIGHT about pos.x.
static func draw(ci: CanvasItem, pos: Vector2, s: String, style: String = "hud", scale: int = 1,
		align: int = HORIZONTAL_ALIGNMENT_LEFT, modulate: Color = Color.WHITE) -> void:
	if s.is_empty():
		return
	var w := width(s) * scale
	var x := floorf(pos.x)
	if align == HORIZONTAL_ALIGNMENT_CENTER:
		x -= floorf(w / 2.0)
	elif align == HORIZONTAL_ALIGNMENT_RIGHT:
		x -= w
	var p := pad(scale)
	var top := floorf(pos.y) - (_cap_top + _cap_h) * scale - p
	ci.draw_texture(texture(s, style, scale), Vector2(x - p, top), modulate)
