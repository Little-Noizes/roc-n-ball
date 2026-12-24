class_name MenuScreens
extends Node2D
## The game's menus and static pages at 320 x 240, in the Platja lettering.
## Mock-up stage (23 Dec 2026): Castro reviews stills of every screen before they are wired into the
## game flow. Preview: tools/screens/preview.tscn -- --screen=partner --partner=7
##
## Screens: title, menu, level, partner, route, vs, controls, credits, defeat, unlock, champions.
## The intro is Castro's own 30 s video (black until he sends it); Esc skips to the menu.

const STAGE_PATHS := ["res://data/stages/1_puiggros.tres", "res://data/stages/2_masnou.tres",
	"res://data/stages/3_menorca.tres", "res://data/stages/4_barceloneta.tres", "res://data/stages/5_melbourne.tres"]
const CHARACTERS := ["roc", "teo", "laia", "pau", "riba", "laura", "bep", "aina", "pol", "marta", "bruce", "jess"]
const LEVEL_IDS := ["facil", "normal", "dificil"]
const MENU_KEYS := ["menu_torneig", "menu_controls", "menu_sound", "menu_credits"]

const RAY_A := Color("10143c")
const RAY_B := Color("1a225c")
const PANEL := Color(0.03, 0.05, 0.14, 0.78)
const PORTRAIT_TOP := Color("b8dcf6")     # behind the headshots: light sky blue, so the faces stand out
const PORTRAIT_BOTTOM := Color("86b9e6")  # (Castro, 23 Dec: "the background should be clearer")
const SHOWN_BONUS := 2                    # skill bars on the partner screen show 2 more squares (display only)
const DIM := Color(1, 1, 1, 0.6)
const PIP_ON := Color("ffb45a")
const PIP_OFF := Color("8a93d0")     # empty pips: light enough to read on the rays (Castro, 23 Dec)
const PIP_BACK := Color("1c1430")    # dark strip behind the pips, like the letters' outline
const CARD_W := 88
const CARD_H := 36
## Tournament route: cards snake left to right, then down and back (Melbourne last).
const CARD_POS := [Vector2(12, 46), Vector2(116, 46), Vector2(220, 46), Vector2(220, 134), Vector2(116, 134)]

var screen := "title"
var cursor := 0          ## highlighted item on menu, level and partner screens
var level := 0           ## chosen level: 0 Fàcil (the default), 1 Normal, 2 Difícil
var partner_id := "teo"
var stage_index := 0     ## next stage to play, 0 to 4
var won := 0             ## stages won in this tournament
var time := 0.0

var stages: Array = []
var chars: Dictionary = {}
var partners: Array = []
var cards: Dictionary = {}
var title_roc: Texture2D
var title_ball: Texture2D
var scenery: AnimatedBackground
var _sprites: Dictionary = {}


func _ready() -> void:
	setup()


## Loads the data once (also callable before the node is in the tree, as the tests do).
func setup() -> void:
	if not stages.is_empty():
		return
	for p in STAGE_PATHS:
		stages.append(load(p))
	for id in CHARACTERS:
		chars[id] = load("res://data/characters/%s.tres" % id)
		if chars[id].partner_selectable:
			partners.append(id)
	for st: StageData in stages:
		cards[st.id] = load("res://assets/ui/cards/%s.png" % st.id)
	title_roc = load("res://assets/ui/title/roc.png")      # tools/ui/make_title.py
	title_ball = load("res://assets/ui/title/ball.png")
	scenery = AnimatedBackground.new()
	scenery.position = Vector2(-16, 0)
	scenery.show_behind_parent = true
	scenery.visible = false
	add_child(scenery)


func show_screen(name: String) -> void:
	setup()
	screen = name
	scenery.visible = false
	if name == "vs" or name == "unlock":
		var st: StageData = stages[4] if name == "unlock" else stages[stage_index]
		scenery.time = 0.0
		scenery.visible = scenery.load_stage(st.id)
	queue_redraw()


func _process(delta: float) -> void:
	time += delta
	queue_redraw()


func _draw() -> void:
	match screen:
		"title": _draw_title()
		"menu": _draw_menu()
		"level": _draw_level()
		"partner": _draw_partner()
		"route": _draw_route()
		"vs": _draw_vs()
		"controls": _draw_controls()
		"credits": _draw_credits()
		"defeat": _draw_defeat()
		"unlock": _draw_unlock()
		"champions": _draw_champions()
		_: draw_rect(Rect2(0, 0, 320, 240), Color.BLACK)     # intro: black until Castro's video


# ----------------------------------------------------------------- helpers

func _t(x: float, y: float, s: String, style: String = "hud", scale: int = 1,
		align: int = HORIZONTAL_ALIGNMENT_CENTER, modulate: Color = Color.WHITE) -> void:
	PixelText.draw(self, Vector2(x, y), s, style, scale, align, modulate)


func _blink() -> bool:
	return fmod(time, 1.0) < 0.65


func _rays(centre: Vector2 = Vector2(160, 80)) -> void:
	draw_rect(Rect2(0, 0, 320, 240), RAY_A)
	for i in 18:
		var a := deg_to_rad(i * 20.0 + time * 2.0)
		var b := a + deg_to_rad(10.0)
		draw_colored_polygon(PackedVector2Array([centre, centre + Vector2.from_angle(a) * 500.0,
			centre + Vector2.from_angle(b) * 500.0]), RAY_B)


func _frames(id: String, kit: PackedColorArray = PackedColorArray(), trim: PackedColorArray = PackedColorArray(),
		shades := false) -> Dictionary:
	var prof: CharacterProfile = chars[id]
	var key := "%s|%s|%s" % [id, str(kit), shades]
	if not _sprites.has(key):
		var set_name := SpritePainter.with_shades(prof.sprite_set) if shades else prof.sprite_set
		_sprites[key] = SpritePainter.paint(set_name, {"hair": prof.hair_ramp, "skin": prof.skin_ramp,
			"kit": kit if not kit.is_empty() else prof.kit_ramp, "trim": trim if not trim.is_empty() else prof.trim_ramp})
	return _sprites[key]


## Draws a sprite standing with its feet at (x, feet_y); face 1 looks right, -1 left.
func _sprite(frames: Dictionary, frame: String, x: float, feet_y: float, face: int = 1,
		modulate: Color = Color.WHITE, scale: int = 1) -> void:
	if frames.is_empty():
		return
	var fr: Dictionary = frames.get(frame, frames["idle"])
	draw_set_transform(Vector2(floorf(x), floorf(feet_y)), 0, Vector2(float(face * scale), float(scale)))
	draw_texture(fr["tex"], Vector2(-float(fr["ax"]), -1.0 - float(fr["ay"])), modulate)
	draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)


func _shadow(x: float, feet_y: float, scale: int = 1) -> void:
	draw_rect(Rect2(x - 7 * scale, feet_y, 14 * scale, 2 * scale), Color(0, 0, 0, 0.35))


func _stage_name(st: StageData) -> String:
	return Txt.get_text("name_" + st.id)


## The stage's opponents, with Teo in place of whoever is Roc's partner (Castro's rule, 23 Dec 2026).
func _opponents(st: StageData) -> Array:
	var out := []
	for prof: CharacterProfile in [st.opponent_1, st.opponent_2]:
		out.append(chars["teo"] if prof.id == partner_id else prof)
	return out


func _pair(st: StageData) -> String:
	var o := _opponents(st)
	return Txt.get_text("pair", {"a": o[0].display_name, "b": o[1].display_name})


## "D'EN POL" or "DE LA MARTA".
func _of_name(prof: CharacterProfile) -> String:
	return ("D'EN " if prof.article == "EN" else "DE LA ") + prof.display_name


## The stage where a character is an opponent, or null (Teo, Roc).
func _home_stage(id: String) -> StageData:
	for st: StageData in stages:
		if st.opponent_1.id == id or st.opponent_2.id == id:
			return st
	return null


func _menu_list(keys: Array, y0: float, step: float, selected: int) -> void:
	for i in keys.size():
		var s := Txt.get_text(keys[i])
		if keys[i] == "menu_sound":
			var snd := get_node_or_null("/root/Sound")    # ← → or Enter change it
			s = "%s: %s" % [s, Txt.get_text(snd.mode_key() if snd else "sound_all")]
		var y := y0 + i * step
		if i == selected:
			_t(160, y, s, "menu_sel", 2)
			var w := PixelText.width(s) * 2
			_t(160 - w / 2 - 22, y, "→", "menu_sel", 2, HORIZONTAL_ALIGNMENT_LEFT)
		else:
			_t(160, y, s, "menu", 2)


# ----------------------------------------------------------------- screens

func _draw_title() -> void:
	# Castro, 23 Dec: "Roc and ball": his headshot from the final grid, big, and a spinning volleyball
	# that bobs on the right; the rays turn around the ball.
	var bob := sin(time * 2.4) * 4.0
	var ball_c := Vector2(250, 146 + bob)
	_rays(Vector2(250, 146))
	draw_texture(title_roc, Vector2(6, 240 - title_roc.get_height()))
	var n := int(title_ball.get_height() / title_ball.get_width())
	var bw := title_ball.get_width()
	var f := int(time * 10.0) % n
	draw_texture_rect_region(title_ball, Rect2(ball_c - Vector2(bw, bw) * 0.5, Vector2(bw, bw)), Rect2(0, f * bw, bw, bw))
	_t(160, 40, Txt.get_text("title"), "title", 4)
	_t(160, 64, Txt.get_text("subtitle"), "menu", 2)
	if _blink():
		_t(250, 206, Txt.get_text("press_enter"), "hud_sel")
	_t(250, 226, Txt.get_text("year"), "hud", 1, HORIZONTAL_ALIGNMENT_CENTER, DIM)


func _draw_menu() -> void:
	_rays()
	_t(160, 62, Txt.get_text("title"), "title", 3)
	_menu_list(MENU_KEYS, 110, 26, cursor)
	_t(160, 232, Txt.get_text("hint_updown"), "hud", 1, HORIZONTAL_ALIGNMENT_CENTER, DIM)


func _draw_level() -> void:
	_rays()
	_t(160, 48, Txt.get_text("level_title"), "banner", 2)
	var keys := []
	for id in LEVEL_IDS:
		keys.append("level_" + id)
	_menu_list(keys, 100, 28, cursor)
	_t(160, 232, Txt.get_text("hint_updown"), "hud", 1, HORIZONTAL_ALIGNMENT_CENTER, DIM)


## Street Fighter style (Castro, 23 Dec): a strip of headshots to swipe through with ← →, Roc's portrait
## on the left, the highlighted partner's on the right facing him, both names, and their attributes
## side by side. Portraits: Castro's headshots (data/portraits/<id>.json, PortraitPainter), each in their
## own kit as he drew them; the older recoloured-Roc portrait (data/sprites/portrait_roc.json) is the fallback.
const PORTRAIT_CROP := Rect2(12, 7, 54, 56)    ## part of the 80 x 64 headshot shown in the big panels (x2): face to kit
const ICON_CROP := Rect2(35, 13, 26, 26)       ## part shown in the strip (x1): the face


func _portrait(id: String) -> Texture2D:
	var key := "portrait|" + id
	if not _sprites.has(key) and PortraitPainter.exists(id):
		_sprites[key] = PortraitPainter.texture(id)
	if not _sprites.has(key):
		var prof: CharacterProfile = chars[id]
		var set_name := "portrait_" + id
		if not FileAccess.file_exists("res://data/sprites/%s.json" % set_name):
			set_name = "portrait_roc"
		var fr := SpritePainter.paint(set_name, {"hair": prof.hair_ramp, "skin": prof.skin_ramp,
			"kit": chars["roc"].kit_ramp, "trim": chars["roc"].trim_ramp})
		_sprites[key] = fr["portrait"]["tex"] if fr.has("portrait") else null
	return _sprites[key]


func _sky(r: Rect2, modulate := Color.WHITE) -> void:
	var a := PORTRAIT_TOP * modulate
	var b := PORTRAIT_BOTTOM * modulate
	draw_polygon(PackedVector2Array([r.position, r.position + Vector2(r.size.x, 0), r.end, r.position + Vector2(0, r.size.y)]),
		PackedColorArray([a, a, b, b]))


func _portrait_panel(id: String, x: float, y: float, face: int) -> void:
	var size := PORTRAIT_CROP.size * 2.0
	draw_rect(Rect2(x - 1, y - 1, size.x + 2, size.y + 2), PixelText.BROWN)
	_sky(Rect2(x, y, size.x, size.y))
	# Castro chose option B (24 Dec): the panel at twice the detail, 108 x 112 game pixels at 1x, from the
	# full-size roster (tools/portraits/make_hi_portraits.py); the 80 x 64 headshot doubled is the fallback.
	var hi := _hi_portrait(id)
	var tex: Texture2D = hi if hi != null else _portrait(id)
	if tex == null:
		return
	var src := Rect2(Vector2.ZERO, size) if hi != null else PORTRAIT_CROP
	if face > 0:
		draw_texture_rect_region(tex, Rect2(x, y, size.x, size.y), src)
	else:
		draw_set_transform(Vector2(x + size.x, y), 0, Vector2(-1, 1))
		draw_texture_rect_region(tex, Rect2(0, 0, size.x, size.y), src)
		draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)


var _hi: Dictionary = {}


func _hi_portrait(id: String) -> Texture2D:
	if not _hi.has(id):
		var path := "res://assets/portraits/hi/%s.png" % id
		var tex: Texture2D = null
		if ResourceLoader.exists(path):
			# Through an Image: a texture first loaded inside _draw() came out blank (white) here.
			tex = ImageTexture.create_from_image((load(path) as Texture2D).get_image())
		_hi[id] = tex
	return _hi[id]


func _pips(cx: float, y: float, value: int) -> void:
	draw_rect(Rect2(cx - 31, y - 6, 61, 6), PIP_BACK)
	for p in 10:
		draw_rect(Rect2(cx - 30 + p * 6, y - 5, 5, 4), PIP_ON if p < value else PIP_OFF)


## Splits text into lines no wider than max_w pixels (scale 1).
func _wrap(text: String, max_w: int) -> Array:
	var lines := []
	var cur := ""
	for word in text.split(" "):
		var t := word if cur == "" else cur + " " + word
		if PixelText.width(t) <= max_w or cur == "":
			cur = t
		else:
			lines.append(cur)
			cur = word
	if cur != "":
		lines.append(cur)
	return lines


func _draw_partner() -> void:
	_rays()
	_t(160, 20, Txt.get_text("partner_title"), "banner", 2)
	var sel: String = partners[cursor]
	var n := partners.size()
	# Strip of headshots.
	var x0 := 160.0 - (n * 28 - 2) / 2.0
	for i in n:
		var x := x0 + i * 28
		draw_rect(Rect2(x - 1, 23, 28, 28), PixelText.BROWN)
		var dim := Color.WHITE if i == cursor else Color(0.5, 0.5, 0.62)
		_sky(Rect2(x, 24, 26, 26), dim)
		var tex := _portrait(partners[i])
		if tex != null:
			draw_texture_rect_region(tex, Rect2(x, 24, 26, 26), ICON_CROP, dim)
	var sx := x0 + cursor * 28
	if _blink():
		draw_rect(Rect2(sx - 2, 22, 30, 30), PixelText.SELECTED, false, 2.0)
	_t(x0 - 8, 41, "←", "hud_sel", 1, HORIZONTAL_ALIGNMENT_RIGHT)
	_t(x0 + n * 28 + 6, 41, "→", "hud_sel", 1, HORIZONTAL_ALIGNMENT_LEFT)
	# Big portraits: Roc on the left facing right, the partner on the right facing him.
	_portrait_panel("roc", 4, 64, 1)
	_portrait_panel(sel, 208, 64, -1)
	_t(58, 60, Txt.get_text("partner_player"), "hud", 1, HORIZONTAL_ALIGNMENT_CENTER, DIM)
	_t(262, 60, Txt.get_text("partner_mate"), "hud", 1, HORIZONTAL_ALIGNMENT_CENTER, DIM)
	_t(58, 192, "ROC", "menu", 2)
	_t(262, 192, chars[sel].display_name, "menu_sel", 2)
	# Middle: only the + (Castro, 24 Dec: no text between the two headshots).
	var prof: CharacterProfile = chars[sel]
	_t(160, 128, "+", "banner", 3)
	# Attributes side by side: Roc's pips left, the partner's right, names of the attributes between.
	var roc: CharacterProfile = chars["roc"]
	var rows := [["attr_velocitat", roc.velocitat, prof.velocitat], ["attr_salt", roc.salt, prof.salt],
		["attr_potencia", roc.potencia, prof.potencia], ["attr_defensa", roc.defensa, prof.defensa]]
	for k in rows.size():
		var y := 204.0 + k * 10.0
		_t(160, y, Txt.get_text(rows[k][0]), "hud")
		_pips(58, y, mini(rows[k][1] + SHOWN_BONUS, 10))
		_pips(262, y, mini(rows[k][2] + SHOWN_BONUS, 10))


func _draw_card(i: int) -> void:
	var st: StageData = stages[i]
	var p: Vector2 = CARD_POS[i]
	var locked := i == 4 and won < 4
	draw_rect(Rect2(p - Vector2(1, 1), Vector2(CARD_W + 2, CARD_H + 2)), PixelText.BROWN)
	if locked:
		draw_texture(cards[st.id], p, Color(0.12, 0.12, 0.2))
		_t(p.x + CARD_W / 2, p.y + 28, "?", "banner", 3)
	elif i > stage_index and i >= won:
		draw_texture(_grey_card(st.id), p)      # still to come: you can see it, not too well
	else:
		draw_texture(cards[st.id], p)
	var cx := p.x + CARD_W / 2
	_t(cx, p.y + CARD_H + 11, Txt.get_text("route_locked") if locked else _stage_name(st), "hud")
	_t(cx, p.y + CARD_H + 21, "???" if locked else _pair(st), "hud", 1, HORIZONTAL_ALIGNMENT_CENTER, DIM)
	if i < won:
		draw_rect(Rect2(p.x, p.y + 11, CARD_W, 14), Color(0, 0, 0, 0.55))
		_t(cx, p.y + 22, Txt.get_text("route_won"), "banner")
	elif i == stage_index and _blink():
		draw_rect(Rect2(p - Vector2(2, 2), Vector2(CARD_W + 4, CARD_H + 4)), PixelText.SELECTED, false, 2.0)


## Castro (24 Dec, option B): stages still to come drawn 80% grey at 70% brightness.
const GREY_AMOUNT := 0.8
const GREY_BRIGHTNESS := 0.7


func _grey_card(id: String) -> Texture2D:
	var key := "grey|" + id
	if not _sprites.has(key):
		_sprites[key] = ImageTexture.create_from_image(grey_image((cards[id] as Texture2D).get_image()))
	return _sprites[key]


static func grey_image(src: Image) -> Image:
	var img := src.duplicate() as Image
	img.decompress()
	img.convert(Image.FORMAT_RGBA8)
	for y in img.get_height():
		for x in img.get_width():
			var c := img.get_pixel(x, y)
			var g := c.r * 0.299 + c.g * 0.587 + c.b * 0.114
			var m := Color(lerpf(c.r, g, GREY_AMOUNT), lerpf(c.g, g, GREY_AMOUNT), lerpf(c.b, g, GREY_AMOUNT)) * GREY_BRIGHTNESS
			m.a = c.a
			img.set_pixel(x, y, m)
	return img


func _dots(a: Vector2, b: Vector2) -> void:
	var n := int(a.distance_to(b) / 4.0)
	for k in n + 1:
		var q := a.lerp(b, float(k) / maxf(n, 1))
		draw_rect(Rect2(q.floor() - Vector2(1, 1), Vector2(2, 2)), PixelText.CREAM)


func _draw_route() -> void:
	_rays()
	_t(160, 30, Txt.get_text("route_title"), "banner", 2)
	var c := CARD_POS
	_dots(Vector2(c[0].x + CARD_W + 3, c[0].y + 18), Vector2(c[1].x - 4, c[1].y + 18))
	_dots(Vector2(c[1].x + CARD_W + 3, c[1].y + 18), Vector2(c[2].x - 4, c[2].y + 18))
	_dots(Vector2(c[2].x + CARD_W / 2, c[2].y + CARD_H + 26), Vector2(c[3].x + CARD_W / 2, c[3].y - 5))
	_dots(Vector2(c[3].x - 4, c[3].y + 18), Vector2(c[4].x + CARD_W + 3, c[4].y + 18))
	for i in 5:
		_draw_card(i)
	_t(12, 150, Txt.get_text("label_level"), "hud_sel", 1, HORIZONTAL_ALIGNMENT_LEFT)
	_t(12, 160, Txt.get_text("level_" + LEVEL_IDS[level]), "hud", 1, HORIZONTAL_ALIGNMENT_LEFT)
	_t(12, 176, Txt.get_text("label_partner"), "hud_sel", 1, HORIZONTAL_ALIGNMENT_LEFT)
	_t(12, 186, chars[partner_id].display_name, "hud", 1, HORIZONTAL_ALIGNMENT_LEFT)
	_t(160, 232, Txt.get_text("hint_play"), "hud", 1, HORIZONTAL_ALIGNMENT_CENTER, DIM)


func _draw_vs() -> void:
	var st: StageData = stages[stage_index]
	draw_rect(Rect2(0, 0, 320, 240), Color(0, 0, 0, 0.45))
	_t(160, 34, Txt.get_text(st.location_key), "hud")
	var feet := 156.0
	for k in 2:
		var id: String = "roc" if k == 0 else partner_id
		_shadow(52 + k * 32, feet)
		_sprite(_frames(id), "idle", 52 + k * 32, feet, 1)
	var opp := _opponents(st)
	for k in 2:
		var prof: CharacterProfile = opp[k]
		_shadow(236 + k * 32, feet)
		_sprite(_frames(prof.id, st.opponent_kit, st.opponent_trim, st.opponent_sunglasses), "idle", 236 + k * 32, feet, -1)
	_t(68, 172, Txt.get_text("team_vs", {"a": "ROC", "b": chars[partner_id].display_name}), "hud")
	_t(252, 172, Txt.get_text("team_vs", {"a": opp[0].display_name, "b": opp[1].display_name}), "hud")
	_t(160, 128, Txt.get_text("vs"), "banner", 4)
	_t(160, 198, Txt.get_text("route_level", {"nivell": Txt.get_text("level_" + LEVEL_IDS[level])}), "hud")
	if _blink():
		_t(160, 224, Txt.get_text("press_enter"), "hud_sel")


func _draw_controls() -> void:
	_rays()
	_t(160, 34, Txt.get_text("controls_title"), "banner", 2)
	var rows := [["ctl_move", ["ctl_move_d"]], ["ctl_jump", ["ctl_jump_d"]], ["ctl_z", ["ctl_z_d1", "ctl_z_d2", "ctl_z_d3"]],
		["ctl_x", ["ctl_x_d1", "ctl_x_d2"]], ["ctl_esc", ["ctl_esc_d"]], ["ctl_f11", ["ctl_f11_d"]]]
	var y := 60.0
	for r in rows:
		_t(18, y, Txt.get_text(r[0]), "hud_sel", 1, HORIZONTAL_ALIGNMENT_LEFT)
		for d in r[1]:
			_t(70, y, Txt.get_text(d), "hud", 1, HORIZONTAL_ALIGNMENT_LEFT)
			y += 11.0
		y += 4.0
	_t(160, 206, Txt.get_text("ctl_rules"), "hud", 1, HORIZONTAL_ALIGNMENT_CENTER, DIM)
	_t(160, 232, Txt.get_text("hint_back"), "hud", 1, HORIZONTAL_ALIGNMENT_CENTER, DIM)


func _draw_credits() -> void:
	_rays()
	_t(160, 34, Txt.get_text("credits_title"), "banner", 2)
	var y := 56.0
	for k in ["cr_idea", "cr_qa", "cr_code", "cr_music", "cr_flag"]:
		_t(160, y, Txt.get_text(k), "hud_sel")
		_t(160, y + 10, Txt.get_text(k + "_n"), "hud")
		y += 25.0
	_t(160, y + 2, Txt.get_text("cr_engine"), "hud", 1, HORIZONTAL_ALIGNMENT_CENTER, DIM)
	_t(160, y + 24, Txt.get_text("cr_dedication"), "menu_sel", 1)
	_t(160, 232, Txt.get_text("hint_back"), "hud", 1, HORIZONTAL_ALIGNMENT_CENTER, DIM)


func _draw_defeat() -> void:
	_rays()
	_t(160, 70, Txt.get_text("defeat"), "banner_rival", 3)
	_t(160, 102, Txt.get_text("defeat_1"), "hud")
	_t(160, 126, Txt.get_text("at_puiggros"), "menu", 2)
	var p := Vector2(116, 142)
	draw_rect(Rect2(p - Vector2(1, 1), Vector2(CARD_W + 2, CARD_H + 2)), PixelText.BROWN)
	draw_texture(cards["puiggros"], p)
	_t(160, 230, Txt.get_text("hint_continue"), "hud", 1, HORIZONTAL_ALIGNMENT_CENTER, DIM)


func _draw_unlock() -> void:
	var st: StageData = stages[4]
	draw_rect(Rect2(0, 0, 320, 240), Color(0, 0, 0, 0.35))
	_t(160, 46, Txt.get_text("unlock_title"), "title", 3)
	_t(160, 72, _stage_name(st), "menu_sel", 2)
	var feet := 176.0
	var opp := [st.opponent_1, st.opponent_2]
	for k in 2:
		var prof: CharacterProfile = opp[k]
		_shadow(146 + k * 30, feet)
		_sprite(_frames(prof.id, st.opponent_kit, st.opponent_trim, st.opponent_sunglasses), "idle", 146 + k * 30, feet, 1 if k == 0 else -1)
	draw_rect(Rect2(0, 184, 320, 30), PANEL)
	_t(160, 197, Txt.get_text("unlock_1"), "hud")
	_t(160, 208, Txt.get_text("unlock_2"), "hud")
	_t(160, 232, Txt.get_text("hint_continue"), "hud", 1, HORIZONTAL_ALIGNMENT_CENTER, DIM)


func _draw_champions() -> void:
	_rays(Vector2(160, 150))
	_t(160, 62, Txt.get_text("champions"), "title", 4)
	var feet := 172.0
	_shadow(136, feet, 2)
	_shadow(186, feet, 2)
	_sprite(_frames("roc"), "celebrate", 136, feet, 1, Color.WHITE, 2)
	_sprite(_frames(partner_id), "celebrate", 186, feet, -1, Color.WHITE, 2)
	_t(160, 196, Txt.get_text("team_vs", {"a": "ROC", "b": chars[partner_id].display_name}), "menu", 2)
	_t(160, 209, Txt.get_text("champions_1"), "hud")
	_t(160, 220, Txt.get_text("champions_2"), "hud_sel")
	_t(160, 234, Txt.get_text("hint_menu"), "hud", 1, HORIZONTAL_ALIGNMENT_CENTER, DIM)
