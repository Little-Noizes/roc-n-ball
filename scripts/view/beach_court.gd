extends Node2D
## Phase 1 match screen. Runs a MatchSim at 60 Hz, feeds it Roc's keys and draws everything
## with placeholder shapes on the 320 x 240 pixel grid. Phase 4 replaces the drawing with sprites.

const TUNING: Tuning = preload("res://data/tuning.tres")
const FONT: Font = preload("res://assets/fonts/roc_font.fnt")
const PROFILE_PATHS := [
	"res://data/characters/roc.tres",
	"res://data/characters/parella.tres",
	"res://data/characters/barceloneta_1.tres",
	"res://data/characters/barceloneta_2.tres",
]

const SKY := [Color("2f63c4"), Color("3b74d0"), Color("4b86da"), Color("619ae2"), Color("7cb0ea"), Color("98c4f0")]
const SEA := [Color("1f4fa0"), Color("2560b0"), Color("2d70bf")]
const SAND := Color("e7c487")
const SAND_DARK := Color("d6ad6e")
const SAND_LIGHT := Color("f0d39c")
const LINE := Color("fff4dc")
const INK := Color("1a1420")
const HUD_BG := Color("0e1630")
const GOLD := Color("f8d030")
const SHADOW := Color(0.25, 0.15, 0.05, 0.38)

var t: Tuning = TUNING
var sim: MatchSim
var profiles: Array = []
var paused := false
var anim_time := 0.0
var banner := ""
var banner_color := Color.WHITE
var banner_time := 0.0
var land_mark_x := -1.0
var land_mark_in := true


func _ready() -> void:
	for path in PROFILE_PATHS:
		profiles.append(load(path))
	new_match()


func new_match() -> void:
	# Developer flags after "--": --demo lets the AI play Roc too; --seed=N fixes the random seed.
	var args := OS.get_cmdline_user_args()
	var demo := "--demo" in args
	var seed_value := int(Time.get_ticks_usec() % 100000)
	for a in args:
		if a.begins_with("--seed="):
			seed_value = int(a.get_slice("=", 1))
	sim = MatchSim.new(t, profiles, not demo, seed_value)
	sim.point_awarded.connect(_on_point)
	sim.serve_waiting.connect(_on_serve_waiting)
	paused = false
	banner = ""
	land_mark_x = -1.0


func _physics_process(_delta: float) -> void:
	if paused or sim == null:
		return
	var roc := sim.players[0]
	roc.in_move = int(Input.is_action_pressed("move_right")) - int(Input.is_action_pressed("move_left"))
	roc.in_jump = Input.is_action_just_pressed("jump")
	roc.in_z = Input.is_action_just_pressed("hit_z")
	roc.in_x = Input.is_action_just_pressed("hit_x")
	sim.step(MatchSim.DT)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("pause") and sim.state != MatchSim.State.OVER:
		paused = not paused
	elif event.is_action_pressed("confirm") and sim.state == MatchSim.State.OVER:
		new_match()


func _process(delta: float) -> void:
	if not paused:
		anim_time += delta
		banner_time = maxf(banner_time - delta, 0.0)
	queue_redraw()


func _on_point(team: int, reason: String, land_x: float) -> void:
	land_mark_x = land_x
	land_mark_in = reason == VolleyballRules.REASON_IN
	var landed_on_hitter_side := sim.rules.possession_team >= 0 and sim.is_on_side(land_x, sim.rules.possession_team)
	if reason == VolleyballRules.REASON_OUT:
		banner = Txt.get_text("out")
	elif sim.touched_net_since_contact and landed_on_hitter_side:
		banner = Txt.get_text("net")
	else:
		banner = Txt.get_text("point")
	banner_color = GOLD if team == 0 else Color("ff7060")
	banner_time = t.point_pause


func _on_serve_waiting(_server: PlayerBody) -> void:
	land_mark_x = -1.0


# ================================================================= drawing

func _draw() -> void:
	_draw_background()
	_draw_court()
	for p in sim.players:
		_draw_shadow(p.x, p.h, 14.0)
	_draw_shadow(sim.ball.pos.x, sim.ball.pos.y - t.ball_radius, 9.0)
	_draw_net()
	for p in sim.players:
		_draw_player(p)
	_draw_ball()
	_draw_hud()


func _r(x: float, y: float, w: float, h: float, c: Color) -> void:
	draw_rect(Rect2(floorf(x), floorf(y), w, h), c)


func _sy(h: float) -> float:
	return floorf(t.ground_y - h)


func _draw_background() -> void:
	var y := 20
	var band_h := [10, 12, 14, 16, 18, 20]
	for i in SKY.size():
		_r(0, y, 320, band_h[i], SKY[i])
		y += band_h[i]
	# Placeholder skyline: a low hill and a few towers on the horizon.
	var horizon := 116.0
	_r(0, horizon - 10, 320, 10, Color("8f9ccf"))
	var towers := [[18, 20, 8], [40, 14, 10], [96, 26, 6], [104, 18, 9], [214, 22, 10], [236, 34, 7], [268, 16, 12]]
	for tw in towers:
		_r(tw[0], horizon - tw[1], tw[2], tw[1], Color("7d89c0"))
	_r(0, horizon, 320, 10, SEA[0])
	_r(0, horizon + 10, 320, 10, SEA[1])
	_r(0, horizon + 20, 320, 10, SEA[2])
	var shift := int(anim_time * 6.0) % 16
	for row in 3:
		for k in 22:
			var wx := (k * 16 + shift + row * 7) % 336 - 8
			_r(wx, horizon + 3 + row * 10, 5, 1, Color(1, 1, 1, 0.35))
	_r(0, horizon + 30, 320, 2, SAND_LIGHT)
	_r(0, horizon + 32, 320, 240 - horizon - 32, SAND)
	# Sand texture: fixed dither so it doesn't shimmer.
	for i in 140:
		var sx := (i * 73) % 320
		var syy := 150 + (i * 37) % 90
		_r(sx, syy, 1, 1, SAND_DARK)


func _draw_court() -> void:
	var far_y := t.ground_y - 14.0
	var near_y := t.ground_y + 16.0
	var slope := 16.0 / 30.0
	var fl := t.court_left + 14.0 * slope
	var nl := t.court_left - 16.0 * slope
	var fr := t.court_right - 14.0 * slope
	var nr := t.court_right + 16.0 * slope
	draw_line(Vector2(fl, far_y), Vector2(fr, far_y), LINE)
	draw_line(Vector2(nl, near_y), Vector2(nr, near_y), LINE)
	draw_line(Vector2(fl, far_y), Vector2(nl, near_y), LINE)
	draw_line(Vector2(fr, far_y), Vector2(nr, near_y), LINE)
	if land_mark_x >= 0.0:
		var c := Color("ff3b30") if not land_mark_in else Color("30d158")
		var mx := floorf(land_mark_x)
		var my := t.ground_y
		_r(mx - 3, my, 7, 1, c)
		_r(mx, my - 1, 1, 3, c)


func _draw_shadow(x: float, h: float, width: float) -> void:
	var w := floorf(clampf(width - h / 8.0, 4.0, width))
	var a := clampf(1.0 - h / 260.0, 0.45, 1.0)
	var c := Color(SHADOW.r, SHADOW.g, SHADOW.b, SHADOW.a * a)
	var x0 := floorf(x - w / 2.0)
	_r(x0, t.ground_y, w, 1, c)
	_r(x0 + 2, t.ground_y - 1, w - 4, 1, c)
	_r(x0 + 2, t.ground_y + 1, w - 4, 1, c)


func _draw_net() -> void:
	var nx := t.net_x
	var top := _sy(t.net_height)
	_r(nx - 1, top - 4, 2, t.ground_y + 12 - (top - 4), Color("c8c8d0"))    # post
	for yy in range(int(top) + 2, int(t.ground_y) - 2):
		for xx in range(-2, 2):
			if (xx + yy) % 2 == 0:
				_r(nx + xx, yy, 1, 1, Color(0.1, 0.1, 0.15, 0.7))
	_r(nx - 3, top, 6, 2, Color.WHITE)                                         # tape
	_r(nx - 2, t.ground_y + 10, 4, 3, Color("8a8a96"))


func _draw_ball() -> void:
	var b := sim.ball
	var cx := floorf(b.pos.x)
	var cy := _sy(b.pos.y)
	var rows := [3, 1, 1, 0, 0, 0, 0, 1, 1, 3]   # left inset of each row of a 10 px disc
	for i in rows.size():
		_r(cx - 5 + rows[i], cy - 5 + i, 10 - 2 * rows[i], 1, Color("fbf6e6"))
	_r(cx - 5 + 3, cy - 5, 4, 1, Color("c9c0a8"))
	var d := Vector2(cos(b.angle), sin(b.angle))
	for s in range(-4, 5):
		var p := Vector2(cx, cy) + d * s
		_r(p.x, p.y, 1, 1, Color("2858c8"))
	var d2 := Vector2(-d.y, d.x)
	for s in range(-2, 3):
		var p := Vector2(cx, cy) + d * 2.0 + d2 * s
		_r(p.x, p.y, 1, 1, Color("f0b820"))


func _px_line(a: Vector2, b: Vector2, c: Color, thick: int = 2) -> void:
	var n := int(maxf(absf(b.x - a.x), absf(b.y - a.y)))
	for i in n + 1:
		var p := a.lerp(b, float(i) / maxf(n, 1))
		_r(p.x, p.y, thick, thick, c)


func _pose(p: PlayerBody) -> String:
	if p.action_time < 0.25:
		match p.action:
			"set":
				return "set"
			"pass", "return":
				return "bump"
			"smash", "serve", "swing_x":
				return "smash"
			"swing_z":
				return "set" if sim.ball.pos.y - p.h > 46.0 else "bump"
	if not p.on_ground:
		return "jump"
	if sim.state == MatchSim.State.SERVE and p == sim.server:
		return "hold"
	if absf(p.vx) > 12.0:
		return "run"
	return "idle"


func _draw_player(p: PlayerBody) -> void:
	var prof: CharacterProfile = p.profile
	var bx := floorf(p.x)
	var by := _sy(p.h)
	var f := p.facing
	var kit := prof.kit_color
	var skin := prof.skin_color
	var pose := _pose(p)
	var frame := int(anim_time * 10.0) % 2

	# Legs.
	if pose == "jump" or (not p.on_ground):
		_r(bx - 3, by - 11, 2, 9, skin)
		_r(bx + 1, by - 12, 2, 8, skin)
	else:
		var stride := (1 if frame == 1 else -1) if pose == "run" else 0
		_r(bx - 3 - stride, by - 12, 2, 12, skin)
		_r(bx + 1 + stride, by - 12, 2, 12, skin)
	# Shorts with side stripe, tank top.
	_r(bx - 4, by - 19, 8, 7, kit)
	_r(bx + (2 if f > 0 else -3), by - 19, 1, 7, prof.kit_trim)
	_r(bx - 4, by - 32, 8, 13, kit)
	_r(bx - 4, by - 32, 8, 1, kit.lightened(0.15))
	_r(bx + (3 if f > 0 else -4), by - 31, 1, 11, prof.kit_trim)
	# Head and hair.
	_r(bx - 3, by - 41, 7, 8, skin)
	_r(bx - 3, by - 43, 7, 3, prof.hair_color)
	var back := bx - 4 if f > 0 else bx + 2
	if prof.long_hair:
		_r(bx - 4, by - 44, 9, 3, prof.hair_color)
		_r(back - (1 if f > 0 else -1), by - 43, 3, 11, prof.hair_color)
		_r(back, by - 36, 1, 1, prof.hair_color.darkened(0.3))
		_r(back + 1, by - 39, 1, 1, prof.hair_color.darkened(0.3))
	else:
		_r(back, by - 41, 2, 4, prof.hair_color)
	if prof.sunglasses:
		_r(bx - 1 + (1 if f > 0 else -2), by - 38, 4, 1, INK)
	else:
		_r(bx + f * 2, by - 38, 1, 1, INK)

	# Arms.
	var sh_front := Vector2(bx + (3 if f > 0 else -5), by - 31)
	var sh_back := Vector2(bx + (-5 if f > 0 else 3), by - 31)
	match pose:
		"bump":
			_px_line(sh_front, Vector2(bx + f * 9, by - 22), skin)
			_px_line(sh_back, Vector2(bx + f * 8, by - 23), skin.darkened(0.15))
		"set", "jump":
			_px_line(sh_front, Vector2(bx + f * 3, by - 46), skin)
			_px_line(sh_back, Vector2(bx - f * 2, by - 46), skin.darkened(0.15))
		"smash":
			_px_line(sh_front, Vector2(bx + f * 6, by - 49), skin)
			_px_line(sh_back, Vector2(bx + f * 6, by - 24), skin.darkened(0.15))
		"hold":
			_px_line(sh_front, Vector2(bx + f * 6, by - 25), skin)
			_r(sh_back.x, sh_back.y, 2, 10, skin.darkened(0.15))
		_:
			var swing := (frame * 2 - 1) if pose == "run" else 0
			_r(sh_front.x, sh_front.y + swing, 2, 10, skin)
			_r(sh_back.x, sh_back.y - swing, 2, 10, skin.darkened(0.15))


# ----------------------------------------------------------------- HUD and text

func _text(pos: Vector2, s: String, c: Color, size: int = 12, align: int = HORIZONTAL_ALIGNMENT_LEFT) -> void:
	var x := pos.x
	if align != HORIZONTAL_ALIGNMENT_LEFT:
		var w := FONT.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
		x -= w if align == HORIZONTAL_ALIGNMENT_RIGHT else floorf(w / 2.0)
	var step := size / 12
	draw_string(FONT, Vector2(floorf(x) + step, floorf(pos.y) + step), s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(0, 0, 0, 0.6))
	draw_string(FONT, Vector2(floorf(x), floorf(pos.y)), s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, c)


func _draw_hud() -> void:
	var rules := sim.rules
	_r(0, 0, 320, 20, HUD_BG)
	_r(0, 20, 320, 1, GOLD)
	var left_name := Txt.get_text("team_vs", {"a": profiles[0].display_name, "b": profiles[1].display_name})
	var right_name := Txt.get_text("team_vs", {"a": profiles[2].display_name, "b": profiles[3].display_name})
	_text(Vector2(4, 13), left_name, Color("a8c0ff"))
	_text(Vector2(316, 13), right_name, Color("ffb0a8"), 12, HORIZONTAL_ALIGNMENT_RIGHT)
	var s0 := "%02d" % rules.score[0]
	var s1 := "%02d" % rules.score[1]
	_text(Vector2(152, 17), s0, GOLD, 24, HORIZONTAL_ALIGNMENT_RIGHT)
	_text(Vector2(160, 15), "-", Color.WHITE, 12, HORIZONTAL_ALIGNMENT_CENTER)
	_text(Vector2(168, 17), s1, GOLD, 24)
	# Serving team: a small ball beside its score.
	var bx := 120.0 if rules.serving_team == 0 else 196.0
	_r(bx, 8, 4, 4, Color.WHITE)
	_r(bx + 1, 9, 2, 2, Color("2858c8"))

	_text(Vector2(316, 32), Txt.get_text("prototype"), Color(1, 1, 1, 0.55), 12, HORIZONTAL_ALIGNMENT_RIGHT)
	_text(Vector2(160, 239), Txt.get_text("location_barceloneta"), Color("6b4a22"), 12, HORIZONTAL_ALIGNMENT_CENTER)

	if sim.state == MatchSim.State.SERVE:
		_text(Vector2(160, 46), Txt.get_text("serve", {"name": sim.server.profile.display_name}), Color.WHITE, 12, HORIZONTAL_ALIGNMENT_CENTER)
		if sim.server.is_human:
			_text(Vector2(160, 58), Txt.get_text("serve_prompt"), GOLD, 12, HORIZONTAL_ALIGNMENT_CENTER)
	if banner_time > 0.0 and banner != "":
		_text(Vector2(160, 92), banner, banner_color, 24, HORIZONTAL_ALIGNMENT_CENTER)
	if sim.state == MatchSim.State.OVER:
		var won := sim.winner == 0
		_r(0, 70, 320, 50, Color(0, 0, 0, 0.55))
		_text(Vector2(160, 96), Txt.get_text("victory" if won else "defeat"), GOLD if won else Color("ff7060"), 24, HORIZONTAL_ALIGNMENT_CENTER)
		_text(Vector2(160, 112), Txt.get_text("restart_prompt"), Color.WHITE, 12, HORIZONTAL_ALIGNMENT_CENTER)
	if paused:
		_r(0, 21, 320, 219, Color(0, 0, 0, 0.5))
		_text(Vector2(160, 110), Txt.get_text("pause"), Color.WHITE, 24, HORIZONTAL_ALIGNMENT_CENTER)
		_text(Vector2(160, 128), Txt.get_text("pause_prompt"), GOLD, 12, HORIZONTAL_ALIGNMENT_CENTER)
