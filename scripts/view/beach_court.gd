extends Node2D
## Match screen. Runs a MatchSim at 60 Hz, feeds it Roc's keys and draws it on the 320 x 240 pixel grid.
## Visual preview (22 Dec): the five stages use stand-in backgrounds made from Castro's concepts, and the
## players are sprites cut from Castro's Roc sheet (one body, each character with their own head and colours).
## Keys 1 to 5 switch stage and restart the match; Tab cycles the opponents' level (Fàcil, Normal, Difícil).
## Phase 3 replaces both with the tournament menus; Phase 4 replaces the stand-in art.

const TUNING: Tuning = preload("res://data/tuning.tres")
const PROFILE_PATHS := [
	"res://data/characters/roc.tres",
	"res://data/characters/teo.tres",
]
## Tournament order (brief, 22 Dec): Puiggròs, El Masnou, Menorca, Barceloneta, then the secret final.
const STAGE_PATHS := [
	"res://data/stages/1_puiggros.tres",
	"res://data/stages/2_masnou.tres",
	"res://data/stages/3_menorca.tres",
	"res://data/stages/4_barceloneta.tres",
	"res://data/stages/5_melbourne.tres",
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
const SHADOW_GRASS := Color(0.04, 0.12, 0.02, 0.42)

var t: Tuning = TUNING
var sim: MatchSim
var profiles: Array = []
var paused := false
var anim_time := 0.0
var banner := ""
var banner_style := "banner"
var banner_time := 0.0
var land_mark_x := -1.0
var land_mark_in := true
## Ball colour, from the stage: El Masnou uses a pink ball.
var ball_color := Color("fbf6e6")
var stages: Array = []
## The moving scenery, drawn behind everything else. If a stage has none, its still picture is drawn.
var scenery: AnimatedBackground
var stage: StageData
## Painted sprite frames per player (same order as sim.players); empty = placeholder drawing.
var sprites: Array = [{}, {}, {}, {}]
## Distance each player has run, to step the run cycle with the feet rather than the clock.
var run_dist := [0.0, 0.0, 0.0, 0.0]
## Opponents' level (Teo always plays at the partner level). Normal is Phase 1's AI, as Castro asked.
const LEVEL_PATHS := ["res://data/difficulty/facil.tres", "res://data/difficulty/normal.tres", "res://data/difficulty/dificil.tres"]
var levels: Array = []
var level_index := 1
var partner_skill: AISkill
## Tournament mode (set by the game controller before the match enters the tree): no developer keys,
## Enter after the result hands back to the tournament through match_finished.
signal match_finished(won: bool)
var tournament := false
var result_sent := false     # the result goes to the game once
## Sounds of moving things in the scenery (tractor, train, cable car, kangaroo).
var stage_sounds: StageSounds
## Match point celebration (Castro, 24 Dec): the team that reaches match point jumps for a high five,
## and two clapping hands cut in at the top of the screen. Either team, so it is neutral.
const CELEBRATE_SECONDS := 1.5
const CLAP_AT := 0.42
var celebrate_team := -1
var celebrate_t := 0.0
var hands_tex: Texture2D = preload("res://assets/ui/hands_clap.png")
var _was_on_ground: Array[bool] = [true, true, true, true]
## Short crouch after landing from a jump (option 2 'land' frame), seconds left per player.
var land_t: Array[float] = [0.0, 0.0, 0.0, 0.0]
const LAND_SECONDS := 0.12
var _was_diving: Array[bool] = [false, false, false, false]
var config := {}     ## {"stage": index, "level": index, "partner": character id}


func _ready() -> void:
	profiles.clear()
	stages.clear()
	levels.clear()
	for path in LEVEL_PATHS:
		levels.append(load(path))
	partner_skill = load("res://data/difficulty/partner.tres")
	for path in PROFILE_PATHS:
		profiles.append(load(path))
	for path in STAGE_PATHS:
		stages.append(load(path))
	if not config.is_empty():
		tournament = true
		level_index = int(config.get("level", 0))
		profiles[1] = load("res://data/characters/%s.tres" % config.get("partner", "teo"))
		set_stage(int(config.get("stage", 0)))
		return
	var first := 0
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--stage="):
			first = clampi(int(a.get_slice("=", 1)) - 1, 0, stages.size() - 1)
	set_stage(first)


## Switches stage: background, ball colour and the opponents' kit, then starts a new match.
func set_stage(index: int) -> void:
	stage = stages[index]
	ball_color = stage.ball_color
	_set_scenery(stage.id)
	if stage_sounds == null:
		stage_sounds = StageSounds.new()
		add_child(stage_sounds)
	stage_sounds.setup(scenery, stage.id)
	profiles.resize(2)
	for opp: CharacterProfile in [stage.opponent_1, stage.opponent_2]:
		profiles.append(_stand_in(opp) if opp.id == profiles[1].id else opp)
	for i in profiles.size():
		var prof: CharacterProfile = profiles[i]
		var opponent := i >= 2
		var set_name := prof.sprite_set
		if opponent and stage.opponent_sunglasses:
			set_name = SpritePainter.with_shades(set_name)
		sprites[i] = SpritePainter.paint(set_name, {
			"hair": prof.hair_ramp, "skin": prof.skin_ramp,
			"kit": stage.opponent_kit if opponent else prof.kit_ramp,
			"trim": stage.opponent_trim if opponent else prof.trim_ramp})
	new_match()


## Castro's rule (23 Dec 2026): if Roc's partner is one of this stage's opponents, Teo plays in their
## place, with their attributes (and the stage kit), so the stage is as hard as before.
func _stand_in(replaced: CharacterProfile) -> CharacterProfile:
	var teo: CharacterProfile = (load("res://data/characters/teo.tres") as CharacterProfile).duplicate()
	teo.velocitat = replaced.velocitat
	teo.salt = replaced.salt
	teo.potencia = replaced.potencia
	teo.defensa = replaced.defensa
	return teo


func _set_scenery(id: String) -> void:
	if scenery == null:
		scenery = AnimatedBackground.new()
		scenery.position = Vector2(-16, 0)
		scenery.show_behind_parent = true
		add_child(scenery)
	scenery.time = 0.0
	scenery.load_stage(id)


func new_match() -> void:
	result_sent = false
	# Developer flags after "--": --demo lets the AI play Roc too; --seed=N fixes the random seed.
	var args := OS.get_cmdline_user_args()
	var demo := "--demo" in args
	var seed_value := int(Time.get_ticks_usec() % 100000)
	for a in args:
		if a.begins_with("--seed="):
			seed_value = int(a.get_slice("=", 1))
	# --short: first to 3, to check the result screen quickly.
	var tn := t
	if "--short" in args:
		tn = t.duplicate()
		tn.points_to_win = 3
	sim = MatchSim.new(tn, profiles, not demo, seed_value)
	var opp_skill: AISkill = levels[level_index].improved(stage.ai_step)
	sim.set_skills(opp_skill if demo else partner_skill, opp_skill)
	sim.point_awarded.connect(_on_point)
	sim.contact_made.connect(_on_contact)
	sim.serve_waiting.connect(_on_serve_waiting)
	sim.ball_event.connect(_on_ball_event)
	sim.match_over.connect(_on_match_over)
	paused = false
	celebrate_team = -1
	_start_stage_audio()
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
		Sound.sfx("sfx_pause")
		Sound.set_paused(paused)
		stage_sounds.set_paused(paused)
	elif event.is_action_pressed("confirm") and sim.state == MatchSim.State.OVER:
		if tournament:
			# Mark the key press as used before leaving, or the same Enter also reaches the game's menus
			# and skips the next screen (Castro's bug, 23 Dec: no champions page after winning the final).
			get_viewport().set_input_as_handled()
			if not result_sent:
				result_sent = true
				match_finished.emit(sim.winner == 0)
		else:
			new_match()
	elif tournament:
		return
	elif event.is_action_pressed("level"):
		level_index = (level_index + 1) % levels.size()
		new_match()
	else:
		for i in stages.size():
			if event.is_action_pressed("stage_%d" % (i + 1)):
				set_stage(i)


func _process(delta: float) -> void:
	scenery.running = not paused
	if not paused:
		anim_time += delta
		for i in sim.players.size():
			run_dist[i] += absf(sim.players[i].vx) * delta
		banner_time = maxf(banner_time - delta, 0.0)
		_movement_sounds()
		for k in land_t.size():
			land_t[k] = maxf(land_t[k] - delta, 0.0)
		if celebrate_team >= 0:
			var before := celebrate_t
			celebrate_t += delta
			if before < CLAP_AT and celebrate_t >= CLAP_AT:
				Sound.sfx("sfx_high_five")
			if celebrate_t >= CELEBRATE_SECONDS:
				celebrate_team = -1
	queue_redraw()


func _start_stage_audio() -> void:
	var st: Dictionary = Sound.cfg.get("stages", {}).get(stage.id, {})
	Sound.play_music(st.get("music", "music_" + stage.id))
	Sound.ambience(st.get("ambience", "amb_" + stage.id))


## Jumps, landings and dives, heard from where the player is.
func _movement_sounds() -> void:
	for i in sim.players.size():
		var p := sim.players[i]
		if _was_on_ground[i] and not p.on_ground:
			Sound.sfx("sfx_jump", p.x)
		elif not _was_on_ground[i] and p.on_ground:
			Sound.sfx("sfx_land", p.x)
			land_t[i] = LAND_SECONDS
		var diving := p.is_diving()
		if diving and not _was_diving[i]:
			Sound.sfx("sfx_dive", p.x)
		_was_on_ground[i] = p.on_ground
		_was_diving[i] = diving


const SHOT_SOUNDS := {"serve": "sfx_serve_safe", "pass": "sfx_bump", "return": "sfx_bump", "set": "sfx_set",
	"smash": "sfx_spike", "block": "sfx_block", "body": "sfx_bump"}


func _on_ball_event(kind: String) -> void:
	if kind == "sand":
		Sound.sfx("sfx_ball_grass" if stage.surface == "grass" else "sfx_ball_sand", sim.ball.pos.x)
	else:
		Sound.sfx("sfx_ball_net", sim.ball.pos.x, -3.0 if kind == "tape" else 0.0)


func _on_match_over(winner: int) -> void:
	celebrate_team = -1
	if winner == 0:
		Sound.jingle("jingle_match_win")
		Sound.sfx("sfx_applause")
	else:
		Sound.jingle("jingle_match_lose")


## True when this team needs one more point to win the match (and hasn't won yet).
func has_match_point(team: int) -> bool:
	var sc := sim.rules.score
	var need := sim.t.points_to_win
	return sim.rules.match_winner() < 0 and sc[team] >= need - 1 and sc[team] > sc[1 - team]


func _on_point(team: int, reason: String, land_x: float) -> void:
	land_mark_x = land_x
	land_mark_in = reason == VolleyballRules.REASON_IN
	var landed_on_hitter_side := sim.rules.possession_team >= 0 and sim.is_on_side(land_x, sim.rules.possession_team)
	if reason in [VolleyballRules.REASON_DOUBLE, VolleyballRules.REASON_FOUR, VolleyballRules.REASON_NET_TOUCH, VolleyballRules.REASON_SERVE]:
		banner = Txt.get_text("call_" + reason)
	elif reason == VolleyballRules.REASON_OUT:
		banner = Txt.get_text("out")
	elif sim.touched_net_since_contact and landed_on_hitter_side:
		banner = Txt.get_text("net")
	else:
		banner = Txt.get_text("point")
	banner_style = "banner" if team == 0 else "banner_rival"
	banner_time = t.point_pause
	if reason in [VolleyballRules.REASON_DOUBLE, VolleyballRules.REASON_FOUR, VolleyballRules.REASON_NET_TOUCH, VolleyballRules.REASON_SERVE]:
		Sound.sfx("sfx_whistle")
	elif reason == VolleyballRules.REASON_OUT:
		Sound.sfx("sfx_out", clampf(land_x, 0.0, 320.0))
	if sim.rules.match_winner() < 0:
		Sound.sfx("sfx_point_won" if team == 0 else "sfx_point_lost")
	if has_match_point(team):
		celebrate_team = team
		celebrate_t = 0.0
		Sound.sting("jingle_match_point")


func _on_contact(p: PlayerBody, shot: String, _q: float) -> void:
	var name: String = SHOT_SOUNDS.get(shot, "sfx_bump")
	if shot == "serve" and sim.last_serve_power:
		name = "sfx_serve_power"
	Sound.sfx(name, p.x, -6.0 if shot == "body" else 0.0)
	if shot == "block":
		banner = Txt.get_text("call_bloqueig")
		banner_style = "banner_cool"
		banner_time = 0.8


func _on_serve_waiting(_server: PlayerBody) -> void:
	land_mark_x = -1.0


# ================================================================= drawing

func _draw() -> void:
	_draw_background()
	_draw_court()
	for p in sim.players:
		_draw_shadow(p.x + celebration_offset(p).x, p.h, 14.0)
	_draw_shadow(sim.ball.pos.x, sim.ball.pos.y - t.ball_radius, 9.0)
	_draw_net_half(false)     # far half of the net, behind the players
	for p in sim.players:
		_draw_player(p)
	_draw_ball()
	_draw_net_half(true)      # near half, in front
	_draw_hands_cut_in()
	_draw_hud()


func _r(x: float, y: float, w: float, h: float, c: Color) -> void:
	draw_rect(Rect2(floorf(x), floorf(y), w, h), c)


func _sy(h: float) -> float:
	return floorf(t.ground_y - h)


## Placeholder scenery, laid out as the Phase 4 art will be: sky to y 67, horizon at 88,
## sea to 109, upper beach to 131, then the sand and court.
const HORIZON := 88.0
const SAND_TOP := 110.0


func _draw_background() -> void:
	if scenery != null and scenery.is_loaded():
		return
	if stage != null and stage.background != null:
		draw_texture(stage.background, Vector2(-16, 0))
		return
	var y := 20
	var band_h := [7, 8, 9, 10, 11, 12, 11]
	for i in band_h.size():
		_r(0, y, 320, band_h[i], SKY[mini(i, SKY.size() - 1)])
		y += band_h[i]
	# Placeholder skyline: a low hill and a few towers on the horizon.
	_r(0, HORIZON - 8, 320, 8, Color("8f9ccf"))
	var towers := [[18, 16, 8], [40, 11, 10], [96, 20, 6], [104, 14, 9], [214, 17, 10], [236, 26, 7], [268, 12, 12]]
	for tw in towers:
		_r(tw[0], HORIZON - tw[1], tw[2], tw[1], Color("7d89c0"))
	_r(0, HORIZON, 320, 7, SEA[0])
	_r(0, HORIZON + 7, 320, 7, SEA[1])
	_r(0, HORIZON + 14, 320, 8, SEA[2])
	var shift := int(anim_time * 6.0) % 16
	for row in 3:
		for k in 22:
			var wx := (k * 16 + shift + row * 7) % 336 - 8
			_r(wx, HORIZON + 2 + row * 7, 5, 1, Color(1, 1, 1, 0.35))
	_r(0, SAND_TOP, 320, 2, Color(1, 1, 1, 0.6))
	_r(0, SAND_TOP + 2, 320, 20, SAND_LIGHT)
	_r(0, SAND_TOP + 22, 320, 240 - SAND_TOP - 22, SAND)
	# Sand texture: fixed dither so it doesn't shimmer.
	for i in 180:
		var sx := (i * 73) % 320
		var syy := int(SAND_TOP) + 4 + (i * 37) % int(236 - SAND_TOP)
		_r(sx, syy, 1, 1, SAND_DARK)


## Court drawing in perspective. depth runs from -1 (far side) through 0 (the line the players
## stand on) to +1 (near side). Gameplay only uses depth 0.
func _cx(x: float, depth: float) -> float:
	return t.net_x + (x - t.net_x) * (1.0 + t.court_perspective * depth) - t.net_skew * depth


func _gy(depth: float) -> float:
	return t.ground_y + t.court_depth * depth


func _draw_court() -> void:
	var far_y := _gy(-1.0)
	var near_y := _gy(1.0)
	var fl := Vector2(_cx(t.court_left, -1.0), far_y)
	var fr := Vector2(_cx(t.court_right, -1.0), far_y)
	var nl := Vector2(_cx(t.court_left, 1.0), near_y)
	var nr := Vector2(_cx(t.court_right, 1.0), near_y)
	draw_line(fl, fr, LINE)
	draw_line(nl, nr, LINE)
	draw_line(fl, nl, LINE)
	draw_line(fr, nr, LINE)
	if land_mark_x >= 0.0:
		var c := Color("ff3b30") if not land_mark_in else Color("30d158")
		var mx := floorf(land_mark_x)
		var my := t.ground_y
		_r(mx - 3, my, 7, 1, c)
		_r(mx, my - 1, 1, 3, c)


func _draw_shadow(x: float, h: float, width: float) -> void:
	var w := floorf(clampf(width - h / 8.0, 4.0, width))
	var a := clampf(1.0 - h / 260.0, 0.45, 1.0)
	var base := SHADOW_GRASS if stage != null and stage.surface == "grass" else SHADOW
	var c := Color(base.r, base.g, base.b, base.a * a)
	var x0 := floorf(x - w / 2.0)
	_r(x0, t.ground_y, w, 1, c)
	_r(x0 + 2, t.ground_y - 1, w - 4, 1, c)
	_r(x0 + 2, t.ground_y + 1, w - 4, 1, c)


## One half of the net, from the players' line to the far post (behind) or the near post (in front).
## The net is solid down to the sand, as in the physics.
func _draw_net_half(front: bool) -> void:
	var d0 := 0.0 if front else -1.0
	var d1 := 1.0 if front else 0.0
	var a := Vector2(_cx(t.net_x, d0), _gy(d0))
	var b := Vector2(_cx(t.net_x, d1), _gy(d1))
	var up := Vector2(0, -t.net_height)
	var mesh := Color(0.1, 0.1, 0.16, 0.5)
	draw_colored_polygon(PackedVector2Array([a + up, b + up, b, a]), Color(0.08, 0.08, 0.14, 0.2))
	# Mesh: rows along the net's length every 5 px of height, strings across it every 5 px of depth.
	var h := 5.0
	while h < t.net_height:
		_px_line(a + Vector2(0, -h), b + Vector2(0, -h), mesh, 1)
		h += 5.0
	var steps := int(t.court_depth / 5.0)
	for i in range(1, steps):
		var p := a.lerp(b, float(i) / steps)
		_r(p.x, p.y - t.net_height, 1, t.net_height, mesh)
	_px_line(a + up, b + up, Color.WHITE, 2)                     # tape
	var post := b if front else a
	var w := 3.0 if front else 2.0
	_r(post.x - floorf(w / 2.0), post.y - t.net_height - 4.0, w, t.net_height + 6.0, Color("c8c8d0") if front else Color("9a9aa8"))


func _draw_ball() -> void:
	var b := sim.ball
	var cx := floorf(b.pos.x)
	var cy := _sy(b.pos.y)
	# 1 px dark outline so the ball reads against clouds and pale buildings.
	var ring := [4, 2, 1, 1, 0, 0, 0, 0, 1, 1, 2, 4]   # left inset of each row of a 12 px disc
	for i in ring.size():
		_r(cx - 6 + ring[i], cy - 6 + i, 12 - 2 * ring[i], 1, INK)
	var rows := [3, 1, 1, 0, 0, 0, 0, 1, 1, 3]   # left inset of each row of a 10 px disc
	for i in rows.size():
		_r(cx - 5 + rows[i], cy - 5 + i, 10 - 2 * rows[i], 1, ball_color)
	_r(cx - 5 + 3, cy - 5, 4, 1, ball_color.darkened(0.2))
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
	if sim.state == MatchSim.State.OVER and p.team == sim.winner:
		return "celebrate"
	if sim.state == MatchSim.State.OVER:
		return "lose"
	if p.action == "dive" and not p.is_diving() and p.recovery > 0.0 and p.recovery < 0.22:
		return "land"                       # getting up at the end of a dive
	if p.is_diving() or (p.action == "dive" and p.recovery > 0.0):
		return "dive"
	if p.is_blocking() and p.action_time >= 0.25:
		return "block"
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
	var i := sim.players.find(p)
	if i >= 0 and land_t[i] > 0.0:
		return "land"
	return "idle"


## Sprite frame for each pose. Run steps through the 8-frame cycle every 8 px of ground covered.
func _frame_for(p: PlayerBody, i: int, pose: String) -> String:
	match pose:
		"run":
			return "run%d" % (int(run_dist[i] / 8.0) % 8)
		"bump":
			return "bump"
		"set":
			return "set"
		"block":
			return "block"
		"hold":
			return "serve"
		"land":
			return "land"
		"lose":
			return "lose"
		"dive":
			return "dive"
		"celebrate":
			return "celebrate"
		"smash":
			return "spike"
		"jump":
			return "jump_hit"
	return "idle"


func _draw_player(p: PlayerBody) -> void:
	var i := sim.players.find(p)
	var frames: Dictionary = sprites[i] if i >= 0 else {}
	if frames.is_empty():
		_draw_player_placeholder(p)
		return
	var pose := _pose(p)
	var fr: Dictionary = frames.get(_frame_for(p, i, pose), frames["idle"])
	# Sprites face right. Players face the net, but turn to run away from it.
	var face := p.facing
	if pose == "run":
		face = 1 if p.vx > 0.0 else -1
	elif pose == "dive" and p.dive_dir != 0:
		face = p.dive_dir
	var bx := floorf(p.x)
	var by := _sy(p.h)
	var lift := celebration_offset(p)
	if lift != Vector2.ZERO:
		bx = floorf(p.x + lift.x)
		by += lift.y
		pose = "celebrate"
		fr = frames.get(_frame_for(p, i, pose), frames["idle"])
		face = 1 if lift.x > 0.0 else -1
	draw_set_transform(Vector2(bx, 0), 0, Vector2(float(face), 1))
	draw_texture(fr["tex"], Vector2(-float(fr["ax"]), by - 1.0 - float(fr["ay"])))
	draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)


## Match point high five: the two players of the celebrating team jump towards each other and meet in the
## air (drawing only; the match itself has them standing still during the point pause).
func celebration_offset(p: PlayerBody) -> Vector2:
	if celebrate_team != p.team or celebrate_t >= CELEBRATE_SECONDS:
		return Vector2.ZERO
	var mate: PlayerBody = null
	for q in sim.players:
		if q != p and q.team == p.team:
			mate = q
	if mate == null:
		return Vector2.ZERO
	var u := celebrate_t / CELEBRATE_SECONDS
	var k := smoothstep(0.0, 0.25, u) * (1.0 - smoothstep(0.8, 1.0, u))
	var side := signf(p.x - mate.x) if p.x != mate.x else (1.0 if p.slot == 0 else -1.0)
	var mid := (p.x + mate.x) * 0.5 + side * 10.0
	var jump := sin(PI * clampf((celebrate_t - 0.1) / 0.65, 0.0, 1.0)) * 26.0
	return Vector2((mid - p.x) * k, -jump)


## Two hands meeting at the top of the screen while the team celebrates.
func _draw_hands_cut_in() -> void:
	if celebrate_team < 0:
		return
	var f := 0 if celebrate_t < CLAP_AT - 0.14 else 1 if celebrate_t < CLAP_AT else 2
	var w := hands_tex.get_width() / 3
	var h := hands_tex.get_height()
	var alpha := clampf((CELEBRATE_SECONDS - celebrate_t) / 0.3, 0.0, 1.0) * clampf(celebrate_t / 0.08, 0.0, 1.0)
	draw_texture_rect_region(hands_tex, Rect2(Vector2(160 - w / 2, 22), Vector2(w, h)), Rect2(w * f, 0, w, h), Color(1, 1, 1, alpha))


## Phase 1 placeholder figure, kept as a fallback if a sprite set is missing.
func _draw_player_placeholder(p: PlayerBody) -> void:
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

func _text(pos: Vector2, s: String, style: String = "hud", scale: int = 1, align: int = HORIZONTAL_ALIGNMENT_LEFT, modulate: Color = Color.WHITE) -> void:
	PixelText.draw(self, pos, s, style, scale, align, modulate)


## Match won or lost: the result, the final score and who played. Placeholder look until Phase 4.
func _draw_result() -> void:
	var won := sim.winner == 0
	var accent := GOLD if won else Color("ff7060")
	_r(40, 62, 240, 84, Color(0.03, 0.05, 0.12, 0.82))
	_r(40, 62, 240, 1, accent)
	_r(40, 145, 240, 1, accent)
	_text(Vector2(160, 90), Txt.get_text("victory" if won else "defeat"), "banner" if won else "banner_rival", 2, HORIZONTAL_ALIGNMENT_CENTER)
	var left := Txt.get_text("team_vs", {"a": profiles[0].display_name, "b": profiles[1].display_name})
	var right := Txt.get_text("team_vs", {"a": profiles[2].display_name, "b": profiles[3].display_name})
	_text(Vector2(152, 107), left, "hud", 1, HORIZONTAL_ALIGNMENT_RIGHT)
	_text(Vector2(160, 107), "-", "hud", 1, HORIZONTAL_ALIGNMENT_CENTER)
	_text(Vector2(168, 107), right)
	_text(Vector2(160, 128), "%d - %d" % [sim.rules.score[0], sim.rules.score[1]], "score", 2, HORIZONTAL_ALIGNMENT_CENTER)
	_text(Vector2(160, 141), Txt.get_text("hint_continue" if tournament else "restart_prompt"), "hud_sel", 1, HORIZONTAL_ALIGNMENT_CENTER)


func _draw_hud() -> void:
	var rules := sim.rules
	_r(0, 0, 320, 20, HUD_BG)
	_r(0, 20, 320, 1, GOLD)
	var left_name := Txt.get_text("team_vs", {"a": profiles[0].display_name, "b": profiles[1].display_name})
	var right_name := Txt.get_text("team_vs", {"a": profiles[2].display_name, "b": profiles[3].display_name})
	_text(Vector2(6, 17), left_name)
	_text(Vector2(314, 17), right_name, "hud", 1, HORIZONTAL_ALIGNMENT_RIGHT)
	var score := "%02d - %02d" % [rules.score[0], rules.score[1]]
	_text(Vector2(160, 19), score, "score", 2, HORIZONTAL_ALIGNMENT_CENTER)
	# Serving team: a small ball beside its score.
	var half := floorf(PixelText.width(score) * 2 / 2.0)
	var bx := 160.0 - half - 9.0 if rules.serving_team == 0 else 160.0 + half + 5.0
	_r(bx, 10, 4, 4, Color.WHITE)
	_r(bx + 1, 11, 2, 2, Color("2858c8"))

	_text(Vector2(6, 35), Txt.get_text(stage.location_key))
	# Developer keys (stage, level), only when the match screen is run on its own; the tournament uses the menus.
	if not tournament:
		var dim := Color(1, 1, 1, 0.75)
		_text(Vector2(314, 225), Txt.get_text("prototype"), "hud", 1, HORIZONTAL_ALIGNMENT_RIGHT, dim)
		_text(Vector2(314, 236), Txt.get_text("level_hint", {"nivell": Txt.get_text(levels[level_index].name_key)}), "hud", 1, HORIZONTAL_ALIGNMENT_RIGHT, dim)

	if sim.state == MatchSim.State.SERVE:
		_text(Vector2(160, 48), Txt.get_text("serve", {"name": sim.server.profile.display_name}), "hud", 1, HORIZONTAL_ALIGNMENT_CENTER)
		if sim.server.is_human:
			_text(Vector2(160, 60), Txt.get_text("serve_prompt"), "hud_sel", 1, HORIZONTAL_ALIGNMENT_CENTER)
	if banner_time > 0.0 and banner != "":
		_text(Vector2(160, 92), banner, banner_style, 2, HORIZONTAL_ALIGNMENT_CENTER)
	if sim.state == MatchSim.State.OVER:
		_draw_result()
	if paused:
		_r(0, 21, 320, 219, Color(0, 0, 0, 0.5))
		_text(Vector2(160, 110), Txt.get_text("pause"), "banner", 2, HORIZONTAL_ALIGNMENT_CENTER)
		_text(Vector2(160, 128), Txt.get_text("pause_prompt"), "hud_sel", 1, HORIZONTAL_ALIGNMENT_CENTER)
