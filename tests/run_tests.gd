extends SceneTree
## Headless test suite for ROC N' BALL.
## Run:  godot --headless --path . --script res://tests/run_tests.gd
## Exit code 0 when everything passes. Prints a short report with the AI match statistics.

const DT := 1.0 / 60.0
## Equal attributes on both sides, so the AI matches test the rules and the AI, not the line-up.
const PROFILE_IDS := ["roc", "roc", "roc", "roc"]
const ALL_CHARACTERS := ["roc", "teo", "laia", "pau", "riba", "laura", "bep", "aina", "pol", "marta", "bruce", "jess"]
const AI_MATCHES := 24

var t: Tuning
var profiles: Array = []
var passed := 0
var failed := 0
var report: Array[String] = []


## Rules, physics and AI tests use a neutral Roc (5 in every attribute), so they keep testing the
## tuning rather than the character values Castro sets. test_roster checks the real values.
func _load_profiles() -> void:
	for id in PROFILE_IDS:
		var prof: CharacterProfile = (load("res://data/characters/%s.tres" % id) as CharacterProfile).duplicate()
		prof.velocitat = 5
		prof.salt = 5
		prof.potencia = 5
		prof.defensa = 5
		profiles.append(prof)


func _initialize() -> void:
	t = load("res://data/tuning.tres")
	_load_profiles()
	var tests := [
		"test_assets_load",
		"test_solver_hits_target",
		"test_solver_apex",
		"test_net_blocks_ball",
		"test_fast_ball_no_tunnel",
		"test_ball_clears_net",
		"test_tape_never_traps_ball",
		"test_landing_in_and_out",
		"test_line_ball_is_in",
		"test_rally_winner_serves_and_rotation",
		"test_win_by_two",
		"test_player_movement_and_jump",
		"test_players_cannot_cross_net",
		"test_contact_quality_and_window",
		"test_human_safe_serve_to_point",
		"test_human_power_serve",
		"test_human_bump_returns_ball",
		"test_human_attack_loop",
		"test_faults",
		"test_net_touch",
		"test_block",
		"test_dive",
		"test_teo_plays_balls_in_reach",
		"test_ball_back_at_last_hitter",
		"test_jump_heights_by_level",
		"test_ai_matches",
		"test_ai_levels",
		"test_roster",
		"test_catalan_text_renders",
		"test_lettering_renders",
		"test_stages_and_sprites",
		"test_animated_backgrounds",
		"test_game_flow",
		"test_result_enter_keys",
		"test_title_art",
		"test_portraits",
		"test_audio_files",
		"test_audio_flow",
		"test_match_sounds",
		"test_stage_sounds",
		"test_stage_ai_step",
		"test_hi_portraits",
		"test_option2_sprites",
		"test_sound_switch",
		"test_route_grey",
	]
	for name in tests:
		var before := failed
		await call(name)      # a test may wait for frames (real key presses need the tree running)
		print(("PASS  " if failed == before else "FAIL  ") + name)
	print("")
	for line in report:
		print(line)
	print("\n%d checks passed, %d failed" % [passed, failed])
	quit(1 if failed > 0 else 0)


func check(cond: bool, msg: String) -> void:
	if cond:
		passed += 1
	else:
		failed += 1
		print("      FAILED: " + msg)


## A match as the game plays it: opponents at Normal; with a human Roc, his partner at the partner level.
func new_sim(human: bool, seed_value: int) -> MatchSim:
	var sim := MatchSim.new(t, profiles, human, seed_value)
	var normal: AISkill = load("res://data/difficulty/normal.tres")
	sim.set_skills(load("res://data/difficulty/partner.tres") if human else normal, normal)
	return sim


# ------------------------------------------------------------------ assets

func test_assets_load() -> void:
	check(t != null and t.net_height > 0.0, "tuning.tres loads")
	for p in profiles:
		check(p is CharacterProfile and p.display_name != "", "character profile loads")
	check(PixelText.glyph_count() >= 60, "lettering glyph data loads (%d glyphs)" % PixelText.glyph_count())
	var scene = load("res://scenes/beach_court.tscn")
	check(scene is PackedScene, "match scene loads")
	if scene is PackedScene:
		var inst: Node = scene.instantiate()
		check(inst != null, "match scene instantiates")
		inst.free()


# ------------------------------------------------------------------ ball physics

func test_solver_hits_target() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var worst := 0.0
	for i in 200:
		var p0 := Vector2(rng.randf_range(10, 140), rng.randf_range(10, 90))
		var p1 := Vector2(rng.randf_range(10, 140), rng.randf_range(6, 90))
		var ticks := rng.randi_range(30, 120)
		var b := BallBody.new(t)
		b.pos = p0
		b.vel = BallBody.velocity_for_time(t, p0, p1, ticks * DT)
		var ok := true
		for k in ticks:
			var ev := b.step(DT)
			if ev != 0:
				ok = false    # hit sand or net on the way: skip this sample
				break
		if ok:
			worst = maxf(worst, b.pos.distance_to(p1))
	check(worst < 0.5, "impulse solver lands within 0.5 px of the target (worst %.3f)" % worst)


func test_solver_apex() -> void:
	var worst := 0.0
	for apex in [80.0, 110.0, 140.0]:
		var p0 := Vector2(40, 30)
		var p1 := Vector2(130, 40)
		var b := BallBody.new(t)
		b.pos = p0
		b.vel = BallBody.velocity_for_apex(t, p0, p1, apex)
		var top := 0.0
		for k in 400:
			b.step(DT)
			top = maxf(top, b.pos.y)
			if b.vel.y < 0.0 and b.pos.y < 40.0:
				break
		worst = maxf(worst, absf(top - apex))
	check(worst < 1.0, "apex solver reaches the requested height within 1 px (worst %.2f)" % worst)
	# Awkward aims: target above the contact, apex squeezed below the target, long distances.
	var fastest := 0.0
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var falling_onto_target := true
	for i in 300:
		# The range of aims the game makes: on screen, apex at least 20 px above both ends.
		var p0 := Vector2(rng.randf_range(20, 300), rng.randf_range(4, 90))
		var p1 := Vector2(rng.randf_range(20, 300), rng.randf_range(4, 100))
		var apex := maxf(p0.y, p1.y) + rng.randf_range(20, 120)
		var ft := BallBody.time_for_apex(t, p0, p1, apex)
		var v := BallBody.velocity_for_time(t, p0, p1, ft)
		fastest = maxf(fastest, v.length())
		if BallBody.apex_time(t, v) > ft + 0.01:
			falling_onto_target = false
	check(fastest < t.max_ball_speed, "apex solver stays under the speed limit for game aims (fastest %.0f px/s)" % fastest)
	check(falling_onto_target, "apex solver always brings the ball down onto its target")


func test_net_blocks_ball() -> void:
	var b := BallBody.new(t)
	b.pos = Vector2(120, 30)
	b.vel = Vector2(200, 40)
	var hit := false
	for k in 300:
		var ev := b.step(DT)
		hit = hit or (ev & BallBody.EV_NET) != 0
		if b.pos.x > t.net_x:
			check(false, "ball below the tape stays on its side of the net")
		if b.resting:
			break
	check(hit, "ball fired into the mesh registers a net hit")
	check(b.pos.x < t.net_x, "ball fired into the mesh ends on the hitter's side")


func test_fast_ball_no_tunnel() -> void:
	for speed in [400.0, 800.0, 1500.0]:
		var b := BallBody.new(t)
		b.pos = Vector2(100, 35)
		b.vel = Vector2(speed, 0)
		var crossed := false
		for k in 120:
			b.step(DT)
			if b.pos.x > t.net_x:
				crossed = true
		check(not crossed, "ball at %d px/s does not tunnel through the net" % speed)


func test_ball_clears_net() -> void:
	var p0 := Vector2(100, 50)
	var p1 := Vector2(230, t.ball_radius)
	var b := BallBody.new(t)
	b.pos = p0
	b.vel = BallBody.velocity_for_apex(t, p0, p1, 120.0)
	for k in 600:
		if b.step(DT) & BallBody.EV_GROUND:
			break
	check(absf(b.pos.x - p1.x) < 2.0, "high ball sails over the net and lands on target (x=%.1f)" % b.pos.x)


func test_tape_never_traps_ball() -> void:
	# Drop balls onto and around the tape; every one must reach the sand within a few seconds.
	for dx in [-3.0, -1.0, 0.0, 0.5, 2.0, 4.0]:
		var b := BallBody.new(t)
		b.pos = Vector2(t.net_x + dx, t.net_height + 40.0)
		b.vel = Vector2.ZERO
		var landed := false
		for k in 600:
			if b.step(DT) & BallBody.EV_GROUND:
				landed = true
				break
		check(landed, "ball dropped on the tape (dx=%.1f) falls to the sand" % dx)


# ------------------------------------------------------------------ rules

func test_landing_in_and_out() -> void:
	var r := VolleyballRules.new(t, 0)
	var p_left := PlayerBody.new(t, profiles[0], 0, 0)
	var p_right := PlayerBody.new(t, profiles[2], 1, 0)
	r.start_rally()
	r.on_serve(p_left)
	r.on_ball_landed(220.0)        # in, right side
	check(r.score == [1, 0], "ball in on the right: point to the left team")
	r.start_rally()
	r.on_serve(p_left)
	r.on_touch(p_right)
	r.on_ball_landed(100.0)        # right team's shot lands in on the left
	check(r.score == [1, 1], "ball in on the left: point to the right team")
	r.start_rally()
	r.on_serve(p_right)
	r.on_ball_landed(2.0)          # right team's serve lands out
	check(r.score == [2, 1], "ball out after the right team touched it: point to the left team")
	r.start_rally()
	r.on_serve(p_left)
	r.on_touch(p_right)
	r.on_touch(PlayerBody.new(t, profiles[3], 1, 1))
	r.on_ball_landed(310.0)        # right team plays it out on its own side
	check(r.score == [3, 1], "right team plays it out on its own side: point to the left team")
	r.start_rally()
	r.on_serve(p_left)
	r.on_ball_landed(t.net_x - 10.0)   # serve into the net, drops on the server's side
	check(r.score == [3, 2], "serve into the net that drops on the server's side: point to the receivers")


func test_line_ball_is_in() -> void:
	var r := VolleyballRules.new(t, 0)
	check(r.is_in(t.court_left), "ball centre on the left line is in")
	check(r.is_in(t.court_right + t.ball_radius - 0.1), "ball touching the right line is in")
	check(not r.is_in(t.court_left - t.ball_radius - 0.5), "ball clear of the left line is out")
	check(not r.is_in(t.court_right + t.ball_radius + 0.5), "ball clear of the right line is out")


func test_rally_winner_serves_and_rotation() -> void:
	var r := VolleyballRules.new(t, 0)
	check(r.serving_team == 0 and r.current_server_slot() == 0, "Roc's team serves first, Roc serves")
	r.start_rally(); r.award(0, "in")
	check(r.serving_team == 0 and r.current_server_slot() == 0, "serving team wins: same server again")
	r.start_rally(); r.award(1, "in")
	check(r.serving_team == 1 and r.current_server_slot() == 0, "side-out: other team serves, its first player")
	r.start_rally(); r.award(1, "in")
	check(r.serving_team == 1 and r.current_server_slot() == 0, "team keeps serving with the same player")
	r.start_rally(); r.award(0, "in")
	check(r.serving_team == 0 and r.current_server_slot() == 1, "Roc's team wins back the serve: the teammate serves")
	r.start_rally(); r.award(1, "in")
	check(r.serving_team == 1 and r.current_server_slot() == 1, "right team wins back the serve: its second player serves")
	r.start_rally(); r.award(0, "in")
	check(r.serving_team == 0 and r.current_server_slot() == 0, "rotation comes back round to Roc")


func test_win_by_two() -> void:
	var r := VolleyballRules.new(t, 0)
	var cases := [[[11, 9], 0], [[11, 10], -1], [[12, 10], 0], [[10, 12], 1], [[15, 14], -1], [[21, 23], 1], [[11, 0], 0], [[10, 8], -1]]
	for c in cases:
		r.score = [c[0][0], c[0][1]]
		check(r.match_winner() == c[1], "score %s gives winner %d" % [str(c[0]), c[1]])


# ------------------------------------------------------------------ players

func test_player_movement_and_jump() -> void:
	var p := PlayerBody.new(t, profiles[0], 0, 0)
	p.place(60.0)
	for k in 60:
		p.in_move = 1
		p.step(DT)
	check(absf(p.vx - t.run_speed) < 0.01, "player reaches run speed")
	check(p.x > 100.0, "player runs right")
	for k in 30:
		p.step(DT)
	check(absf(p.vx) < 0.01, "player stops when the key is released")
	p.in_jump = true
	p.step(DT)
	var top := 0.0
	var air_ticks := 0
	for k in 120:
		p.step(DT)
		top = maxf(top, p.h)
		if p.on_ground:
			break
		air_ticks += 1
	var expected := t.jump_speed * t.jump_speed / (2.0 * t.player_gravity)
	check(absf(top - expected) < 3.0, "jump height %.1f is close to %.1f" % [top, expected])
	check(p.on_ground and p.h == 0.0, "player lands")
	check(air_ticks > 20 and air_ticks < 45, "air time %d ticks is reasonable" % air_ticks)


func test_players_cannot_cross_net() -> void:
	var a := PlayerBody.new(t, profiles[0], 0, 0)
	var b := PlayerBody.new(t, profiles[2], 1, 0)
	a.place(150.0)
	b.place(170.0)
	for k in 120:
		a.in_move = 1
		b.in_move = -1
		a.step(DT)
		b.step(DT)
	check(a.x < t.net_x, "left player stops at the net (x=%.1f)" % a.x)
	check(b.x > t.net_x, "right player stops at the net (x=%.1f)" % b.x)
	for k in 200:
		a.in_move = -1
		b.in_move = 1
		a.step(DT)
		b.step(DT)
	check(a.x >= t.world_left and b.x <= t.world_right, "players stay on screen")


func test_contact_quality_and_window() -> void:
	var p := PlayerBody.new(t, profiles[0], 0, 0)
	p.place(80.0)
	var sweet := p.sweet_spot(PlayerBody.Swing.Z)
	check(p.contact_quality(sweet, PlayerBody.Swing.Z).x > 0.99, "ball on the sweet spot gives a perfect contact")
	var off := p.contact_quality(sweet + Vector2(10, 0), PlayerBody.Swing.Z)
	check(off.x < 0.5 and off.y > 0.0, "ball too far in front gives a worse contact, flagged as in front")
	var late := p.contact_quality(sweet + Vector2(0, -12), PlayerBody.Swing.Z)
	check(late.z < 0.0, "ball below the sweet spot is flagged as late")
	# A poor contact sends the ball off target; a perfect one doesn't.
	var sim := new_sim(true, 3)
	var e_good := sim.contact_error(Vector3(1.0, 0.0, 0.0))
	var e_bad := sim.contact_error(Vector3(0.2, -0.8, 0.5))
	check(absf(e_good.x) < 0.001, "perfect contact has no target error")
	check(e_bad.x > 10.0, "early contact behind the body goes long (%.1f px)" % e_bad.x)


# ------------------------------------------------------------------ flow with Roc as the human

func _run_until_point(sim: MatchSim, max_ticks: int, roc_script: Callable = Callable()) -> bool:
	for k in max_ticks:
		if roc_script.is_valid():
			roc_script.call(sim, k)
		var before := sim.rules.score.duplicate()
		sim.step()
		if sim.rules.score != before:
			return true
	return false


func test_human_safe_serve_to_point() -> void:
	var sim := new_sim(true, 5)
	check(sim.state == MatchSim.State.SERVE and sim.server == sim.players[0], "match opens with Roc to serve")
	for k in 120:
		sim.step()
	check(sim.state == MatchSim.State.SERVE, "the game waits for Roc to serve")
	sim.players[0].in_z = true
	sim.step()
	check(sim.state == MatchSim.State.RALLY, "Z serves")
	var crossed := false
	var scored := false
	for k in 60 * 30:
		var before := sim.rules.score.duplicate()
		sim.step()
		if sim.ball.pos.x > t.net_x:
			crossed = true
		if sim.rules.score != before:
			scored = true
			break
	check(crossed, "the safe serve crosses the net")
	check(scored, "a rally that starts with Roc's serve ends in a point")


func test_human_power_serve() -> void:
	var in_count := 0
	var net_or_out := 0
	for s in 40:
		var sim := new_sim(true, 100 + s)
		sim.step()
		sim.players[0].in_x = true
		sim.step()
		# Watch only the serve itself: where it first lands or whether the receivers touch it.
		var st := {"touched": false}     # lambdas copy captured locals, so use a dictionary
		sim.contact_made.connect(func(p, _shot, _q): if p.team == 1: st.touched = true)
		for k in 400:
			sim.step()
			if st.touched or sim.state != MatchSim.State.RALLY:
				break
		if st.touched or (sim.rules.score[0] == 1 and sim.rules.is_in(sim.land_x)):
			in_count += 1
		else:
			net_or_out += 1
	check(in_count >= 24, "most power serves go in (%d of 40)" % in_count)
	check(net_or_out >= 1, "power serves are risky: some fail (%d of 40)" % net_or_out)
	report.append("Power serve: %d of 40 in, %d net or out" % [in_count, net_or_out])


## Roc stands still, waits for the opponents' serve and bumps it when it reaches him.
func test_human_bump_returns_ball() -> void:
	var touched := 0
	var trials := 0
	for s in 20:
		var sim := new_sim(true, 300 + s)
		sim.rules.award(1, "in")       # give the serve to the opponents
		sim.setup_point()
		var roc := sim.players[0]
		var st := {"got": false}
		sim.contact_made.connect(func(p, shot, _q): if p == roc and shot == "pass": st.got = true)
		var script := func(m: MatchSim, _k: int) -> void:
			if m.state != MatchSim.State.RALLY or m.rules.possession_team == 0:
				return
			# Move under the predicted ball like a player watching the shadow, then press Z.
			var i := m.path.size() - 1
			for j in range(m.path_now(), m.path.size()):
				if m.path[j].x < t.net_x and m.path[j].y <= t.sweet_height_z:
					i = j
					break
			var want := m.path[i].x - t.sweet_forward_z
			roc.in_move = int(signf(want - roc.x)) if absf(want - roc.x) > 2.0 else 0
			if roc.ball_in_reach(m.ball.pos) and m.ball.pos.y - roc.h <= t.sweet_height_z + 10.0:
				roc.in_z = true
		_run_until_point(sim, 60 * 20, script)
		trials += 1
		if st.got:
			touched += 1
	check(touched >= 16, "a scripted Roc can receive serves with Z (%d of %d)" % [touched, trials])


## The core loop for the player: Roc passes the serve, the AI teammate sets, Roc jumps and smashes.
## Roc is driven by a script that does what a competent player would: watch the ball, get under it,
## press Z for the pass, then run in, jump and press X.
func test_human_attack_loop() -> void:
	var sets_for_roc := 0
	var smashes := 0
	var smashes_over := 0
	var trials := 30
	for s in trials:
		var sim := new_sim(true, 500 + s)
		sim.rules.award(1, "in")
		sim.setup_point()
		var roc := sim.players[0]
		var st := {"set_for_roc": false, "smashed": false, "jumped": false, "crossed": false}
		sim.contact_made.connect(func(p, shot, _q):
			if p == sim.players[1] and shot == "set":
				st.set_for_roc = true
			if p == roc and shot == "smash":
				st.smashed = true
			if st.smashed and p.team == 1:
				st.crossed = true
		)
		sim.ball_event.connect(func(kind):
			if kind == "sand" and st.smashed and sim.ball.pos.x > t.net_x:
				st.crossed = true
		)
		var jump_h := t.jump_speed * t.jump_speed / (2.0 * t.player_gravity)
		var t_up := int(round(t.jump_speed / t.player_gravity / DT))
		var script := func(m: MatchSim, _k: int) -> void:
			if m.state != MatchSim.State.RALLY:
				return
			var r := m.rules
			if r.possession_team != 0:
				# Receive: get under the ball, press Z as it comes down to chest height.
				for j in range(m.path_now(), m.path.size()):
					if m.path[j].x < t.net_x and m.path[j].y <= t.sweet_height_z:
						var want: float = m.path[j].x - t.sweet_forward_z
						roc.in_move = int(signf(want - roc.x)) if absf(want - roc.x) > 2.0 else 0
						break
				if roc.ball_in_reach(m.ball.pos) and m.ball.pos.y - roc.h <= t.sweet_height_z + 12.0:
					roc.in_z = true
			elif r.touches == 1 and r.last_toucher == roc:
				# Teammate is setting: wait back from the net, out of the way.
				var want := t.net_x - 50.0
				roc.in_move = int(signf(want - roc.x)) if absf(want - roc.x) > 2.0 else 0
			elif r.touches == 2 and r.last_toucher == m.players[1] and m.path_now() > 15:
				# Attack the set: find where it comes down through hitting height, run, jump, hit.
				for j in range(m.path_now(), m.path.size()):
					if m.path[j].x < t.net_x and m.path[j].y <= jump_h + t.sweet_height_x and m.path[j].y < m.path[j - 1].y:
						var want: float = m.path[j].x - t.sweet_forward_x
						roc.in_move = int(signf(want - roc.x)) if absf(want - roc.x) > 2.0 else 0
						if j - m.path_now() <= t_up and roc.on_ground and not st.jumped:
							roc.in_jump = true
							st.jumped = true
						break
				if not roc.on_ground and roc.ball_in_reach(m.ball.pos) and m.ball.pos.y - roc.h <= t.sweet_height_x + 10.0:
					roc.in_x = true
		_run_until_point(sim, 60 * 20, script)
		if st.set_for_roc:
			sets_for_roc += 1
		if st.smashed:
			smashes += 1
			if st.crossed:
				smashes_over += 1
	check(sets_for_roc >= trials * 0.7, "the AI teammate sets for Roc after his pass (%d of %d)" % [sets_for_roc, trials])
	check(smashes >= sets_for_roc * 0.7, "Roc can jump and smash the set (%d smashes from %d sets)" % [smashes, sets_for_roc])
	check(smashes_over >= smashes * 0.8, "Roc's smashes go over the net (%d of %d)" % [smashes_over, smashes])
	report.append("Human loop: %d of %d serves received and set for Roc, %d smashes, %d crossed the net"
		% [sets_for_roc, trials, smashes, smashes_over])


# ------------------------------------------------------------------ AI matches

func test_ai_matches() -> void:
	var points := 0
	var contacts := 0
	var body_contacts := 0
	var rallies_with_attack := 0
	var max_point_time := 0.0
	var stuck := 0
	var own_body := 0
	var finished := 0
	var crossings_below_tape := 0
	var player_net_violations := 0
	var overlap_ticks := 0
	var rally_ticks := 0
	var long_overlaps := 0
	var wins := [0, 0]
	var shot_counts := {}
	var reasons := {}
	for m in AI_MATCHES:
		var sim := new_sim(false, 1000 + m * 7)
		var overlap_run := [0, 0]
		var st := {"point_time": 0.0, "had_attack": false, "prev_team": -1}
		sim.contact_made.connect(func(p, shot, _q):
			st.contacts = st.get("contacts", 0) + 1
			shot_counts[shot] = shot_counts.get(shot, 0) + 1
			if shot == "smash":
				st.had_attack = true
			if shot == "body" and st.prev_team == p.team:
				st.own_body = st.get("own_body", 0) + 1
			st.prev_team = p.team
		)
		sim.point_awarded.connect(func(_team, reason, _x):
			reasons[reason] = reasons.get(reason, 0) + 1
			st.points = st.get("points", 0) + 1
			st.max_time = maxf(st.get("max_time", 0.0), st.point_time)
			st.point_time = 0.0
			if st.had_attack:
				st.attacks = st.get("attacks", 0) + 1
			st.had_attack = false
		)
		var prev_ball := sim.ball.pos
		for k in 60 * 60 * 15:
			sim.step()
			if sim.state == MatchSim.State.RALLY:
				st.point_time += DT
				if sim.flight_time > MatchSim.MAX_FLIGHT_TIME - DT:
					stuck += 1
				rally_ticks += 1
				var b := sim.ball.pos
				if (prev_ball.x - t.net_x) * (b.x - t.net_x) < 0.0:
					var s := (t.net_x - prev_ball.x) / (b.x - prev_ball.x)
					if lerpf(prev_ball.y, b.y, s) < t.net_height:
						crossings_below_tape += 1
				for team in 2:
					var a := sim.player(team, 0)
					var c := sim.player(team, 1)
					var standing := absf(a.vx) < 20.0 and absf(c.vx) < 20.0
					if absf(a.x - c.x) < 6.0 and a.on_ground and c.on_ground and standing:
						overlap_ticks += 1
						overlap_run[team] += 1
						if overlap_run[team] == 60:
							long_overlaps += 1
							report.append("  long overlap: roles %s / %s at x=%.0f, ball (%.0f,%.0f)" % [sim.ais[team * 2].role, sim.ais[team * 2 + 1].role, a.x, sim.ball.pos.x, sim.ball.pos.y])
					else:
						overlap_run[team] = 0
			prev_ball = sim.ball.pos
			for p in sim.players:
				if (p.team == 0 and p.x >= t.net_x) or (p.team == 1 and p.x <= t.net_x):
					player_net_violations += 1
			if sim.state == MatchSim.State.OVER:
				finished += 1
				wins[sim.winner] += 1
				break
		points += st.get("points", 0)
		contacts += st.get("contacts", 0)
		own_body += st.get("own_body", 0)
		rallies_with_attack += st.get("attacks", 0)
		max_point_time = maxf(max_point_time, st.get("max_time", 0.0))
	body_contacts = shot_counts.get("body", 0)
	check(finished == AI_MATCHES, "all %d AI matches finish (%d did)" % [AI_MATCHES, finished])
	check(stuck == 0, "no rally gets stuck: the ball always lands (%d stuck)" % stuck)
	check(crossings_below_tape == 0, "the ball never passes through the net (%d times)" % crossings_below_tape)
	check(player_net_violations == 0, "no player crosses the net (%d ticks)" % player_net_violations)
	var avg_contacts := float(contacts) / maxf(points, 1)
	check(avg_contacts >= 3.0, "rallies happen: %.1f contacts per point" % avg_contacts)
	var attack_share := float(rallies_with_attack) / maxf(points, 1)
	check(attack_share >= 0.4, "pass-set-attack happens: %.0f%% of points include a smash" % (attack_share * 100))
	var body_share := float(body_contacts) / maxf(contacts, 1)
	var own_body_share := float(own_body) / maxf(contacts, 1)
	check(own_body_share < 0.10, "players rarely get hit by their own team's ball (%.1f%% of contacts)" % (own_body_share * 100))
	var overlap_share := float(overlap_ticks) / maxf(rally_ticks * 2, 1)
	check(overlap_share < 0.02, "teammates rarely stand on top of each other (%.1f%% of rally time)" % (overlap_share * 100))
	check(long_overlaps == 0, "teammates never stand overlapped for a second (%d times)" % long_overlaps)
	# Same AI on both sides: neither side should be favoured by the code (left/right symmetry).
	check(mini(wins[0], wins[1]) >= AI_MATCHES / 4, "identical AIs win about equally on either side (%d-%d)" % [wins[0], wins[1]])
	report.append("AI matches: %d played, %d points, wins %d-%d" % [AI_MATCHES, points, wins[0], wins[1]])
	report.append("  contacts per point %.1f, points with a smash %.0f%%, longest rally %.1f s"
		% [avg_contacts, attack_share * 100, max_point_time])
	report.append("  body contacts %.0f%% of contacts (%.1f%% from the player's own team)"
		% [body_share * 100, own_body_share * 100])
	report.append("  shots: %s" % str(shot_counts))
	report.append("  points by reason: %s" % str(reasons))
	var pts := maxf(points, 1)
	check(reasons.get(VolleyballRules.REASON_NET_TOUCH, 0) / pts < 0.03, "AI rarely touches the net (%d of %d points)" % [reasons.get(VolleyballRules.REASON_NET_TOUCH, 0), points])
	var handling: int = reasons.get(VolleyballRules.REASON_DOUBLE, 0) + reasons.get(VolleyballRules.REASON_FOUR, 0)
	check(handling / pts < 0.03, "AI rarely makes double or four-touch faults (%d of %d points)" % [handling, points])
	check(reasons.get(VolleyballRules.REASON_SERVE, 0) / pts < 0.12, "serve faults are rare (%d of %d points)" % [reasons.get(VolleyballRules.REASON_SERVE, 0), points])


# ------------------------------------------------------------------ faults, block, dive (Phase 2)

func test_faults() -> void:
	var roc := PlayerBody.new(t, profiles[0], 0, 0)
	var teo := PlayerBody.new(t, profiles[1], 0, 1)
	var opp := PlayerBody.new(t, profiles[2], 1, 0)
	var opp2 := PlayerBody.new(t, profiles[3], 1, 1)
	var r := VolleyballRules.new(t, 1)
	r.start_rally()
	r.on_serve(opp)
	check(r.on_touch(roc) == "" and r.on_touch(roc) == VolleyballRules.REASON_DOUBLE and r.score == [0, 1],
		"same player twice in a row: DOBLES, point to the other team")
	r.start_rally()
	r.on_serve(roc)
	r.on_touch(opp, true)
	check(r.on_touch(opp) == "" and r.touches == 2, "after a block the blocker may play the next ball (block counts as a touch)")
	r.start_rally()
	r.on_serve(roc)
	r.on_touch(opp, false, true)
	check(r.on_touch(opp) == "" and r.touches == 1, "a body bounce and the same player's touch are one action")
	r.start_rally()
	r.on_serve(roc)
	r.on_touch(opp)
	r.on_touch(opp2)
	r.on_touch(opp)
	var before: Array = r.score.duplicate()
	check(r.on_touch(opp2) == VolleyballRules.REASON_FOUR and r.score[0] == before[0] + 1, "a fourth touch: QUATRE TOCS, point to the other team")
	r.start_rally()
	r.on_serve(roc)
	before = r.score.duplicate()
	r.on_ball_landed(t.court_right + 20.0)
	check(r.score[1] == before[1] + 1, "serve lands out: point to the receivers")
	var reasons := []
	r.point_scored.connect(func(_team, reason): reasons.append(reason))
	r.start_rally()
	r.on_serve(roc)
	r.on_ball_landed(t.net_x - 6.0)
	r.start_rally()
	r.on_serve(opp)
	r.on_touch(opp2)
	r.start_rally()
	r.on_serve(roc)
	r.on_ball_landed(t.net_x + 40.0)
	check(reasons == [VolleyballRules.REASON_SERVE, VolleyballRules.REASON_SERVE, VolleyballRules.REASON_IN],
		"serve into the net or touched by the server's partner is FALTA DE SERVEI; a serve landing in is an ace (%s)" % [reasons])
	# Every call has its Catalan text.
	for reason in [VolleyballRules.REASON_DOUBLE, VolleyballRules.REASON_FOUR, VolleyballRules.REASON_NET_TOUCH, VolleyballRules.REASON_SERVE, "bloqueig"]:
		check(Txt.get_text("call_" + reason) != "call_" + reason, "call text for %s" % reason)


## Puts a sim into a rally with the ball last played by `team`, AIs off, so a test can stage a moment.
func _staged_sim(team: int) -> MatchSim:
	var sim := new_sim(true, 5)
	sim.ais = [null, null, null, null]
	sim.server = sim.player(team, 0)
	sim.serve(false)
	sim.rules.serve_in_flight = false
	sim.rules.possession_team = team
	sim.rules.touches = 1
	sim.rules.last_toucher = sim.player(team, 1)
	return sim


func test_net_touch() -> void:
	var sim := _staged_sim(1)
	var roc := sim.player(0, 0)
	roc.place(roc.max_x() - 4.0)
	var reasons := []
	sim.point_awarded.connect(func(_team, reason, _x): reasons.append(reason))
	for k in 20:
		roc.in_move = 1
		sim.step()
	check(reasons == [VolleyballRules.REASON_NET_TOUCH] and sim.rules.score[1] == 1, "running into the net: TOC DE XARXA (%s)" % [reasons])
	sim = _staged_sim(1)
	roc = sim.player(0, 0)
	roc.place(roc.max_x() - 30.0)
	reasons.clear()
	sim.point_awarded.connect(func(_team, reason, _x): reasons.append(reason))
	for k in 40:
		roc.in_move = 1 if roc.max_x() - roc.x > 12.0 else 0
		sim.step()
	check(reasons.is_empty(), "stopping short of the net is fine")


func test_block() -> void:
	for case in ["stuff", "tip"]:
		var sim := _staged_sim(1)
		var roc := sim.player(0, 0)
		roc.place(t.net_x - 8.0)
		roc.on_ground = false
		roc.h = 30.0
		var top := roc.h + t.player_height + t.block_reach
		sim.ball.pos = Vector2(t.net_x + 20.0, top - 14.0 if case == "stuff" else top - 1.0)
		sim.ball.vel = Vector2(-320.0, -40.0)
		sim._recompute_path()
		var shots := []
		sim.contact_made.connect(func(p, shot, _q): shots.append([p, shot]))
		for k in 6:
			roc.vh = 0.0
			sim.step()
		var blocked: bool = shots.size() == 1 and shots[0][0] == roc and shots[0][1] == "block"
		check(blocked and sim.rules.possession_team == 0 and sim.rules.touches == 1 and sim.rules.last_was_block,
			"%s block: Roc's hands at the net block the smash, counting as a touch" % case)
		if case == "stuff":
			check(sim.ball.vel.x > 0.0 and sim.ball.vel.y < 0.0, "stuff block sends the ball back down on the attackers' side")
		else:
			check(sim.ball.vel.x < 0.0 and sim.ball.vel.y > 0.0, "fingertip block pops the ball up on Roc's side")


func test_dive() -> void:
	var sim := _staged_sim(1)
	var roc := sim.player(0, 0)
	roc.place(100.0)
	sim.ball.pos = Vector2(100.0 - t.reach_x - 14.0, 26.0)
	sim.ball.vel = Vector2(-10.0, -60.0)
	sim._recompute_path()
	var shots := []
	sim.contact_made.connect(func(p, shot, _q): shots.append([p, shot]))
	roc.in_z = true
	var dived := false
	for k in 30:
		sim.step()
		dived = dived or roc.is_diving()
		if not shots.is_empty():
			break
	check(dived and shots.size() == 1 and shots[0][0] == roc and shots[0][1] == "pass", "Z on a low ball out of reach: Roc dives and digs it")
	for k in 30:
		sim.step()
	check(roc.recovery > 0.0 or roc.action == "land" or not roc.is_diving(), "after the dive Roc needs a moment to get up")
	var sim2 := _staged_sim(1)
	var roc2 := sim2.player(0, 0)
	roc2.place(100.0)
	sim2.ball.pos = Vector2(100.0 - t.reach_x - 14.0, 80.0)
	sim2.ball.vel = Vector2(0.0, -10.0)
	roc2.in_z = true
	sim2.step()
	check(not roc2.is_diving(), "no dive for a high ball")


func test_teo_plays_balls_in_reach() -> void:
	# Castro's bug (22 Dec): Teo stood still under balls he could play, leaving them to Roc.
	# Roc (human) plays only balls that come into his reach; count lost points where the ball
	# passed through Teo's reach first while he was allowed to play it.
	var teo_prof: CharacterProfile = load("res://data/characters/teo.tres")
	var missed := 0
	var lost := 0
	for seed_value in range(1, 7):
		var profs := [profiles[0], teo_prof, profiles[2], profiles[3]]
		var sim := MatchSim.new(t, profs, true, seed_value, 1)
		sim.set_skills(load("res://data/difficulty/partner.tres"), load("res://data/difficulty/normal.tres"))
		var teo := sim.players[1]
		var roc := sim.players[0]
		var st := {"inreach": 0}
		sim.contact_made.connect(func(_p, _s, _q): st.inreach = 0)
		sim.point_awarded.connect(func(team, _r, _x):
			if team == 1:
				st.lost = st.get("lost", 0) + 1
				if st.inreach >= 3:
					st.missed = st.get("missed", 0) + 1
			st.inreach = 0)
		for i in 60 * 90:
			roc.clear_intents()
			if sim.state == MatchSim.State.RALLY and roc.ball_in_reach(sim.ball.pos) and sim.ball.vel.y < 0.0:
				roc.in_z = true
			if sim.state == MatchSim.State.SERVE and sim.server == roc and sim.state_time > 0.5:
				roc.in_z = true
			sim.step()
			if sim.state == MatchSim.State.RALLY:
				var r := sim.rules
				var allowed := r.last_toucher != teo and (r.possession_team != 0 or r.touches < 3)
				if allowed and sim.ball.pos.x < t.net_x and teo.ball_in_reach(sim.ball.pos) and teo.ignore_ball <= 0.0:
					st.inreach += 1
			if sim.state == MatchSim.State.OVER:
				break
		missed += st.get("missed", 0)
		lost += st.get("lost", 0)
	# Before the fix: 22 of about 90 lost points in this setup.
	check(missed <= 3, "Teo plays the balls that come into his reach (%d of %d lost points had the ball pass him)" % [missed, lost])


func test_ai_levels() -> void:
	# The brief: higher levels must beat lower ones over many matches, so levels really differ.
	var lv := {}
	for n in ["facil", "normal", "dificil", "partner"]:
		lv[n] = load("res://data/difficulty/%s.tres" % n)
		check(lv[n] is AISkill and Txt.get_text(lv[n].name_key) != lv[n].name_key, "level %s loads and has a name" % n)
	for pr in [["normal", "facil"], ["dificil", "normal"]]:
		var wins := 0
		var n := 6
		for m in n:
			var sim := MatchSim.new(t, profiles, false, 700 + m * 17)
			var hi_left := m % 2 == 0
			sim.set_skills(lv[pr[0]] if hi_left else lv[pr[1]], lv[pr[1]] if hi_left else lv[pr[0]])
			for k in 60 * 60 * 15:
				sim.step()
				if sim.state == MatchSim.State.OVER:
					break
			if sim.winner == (0 if hi_left else 1):
				wins += 1
		check(wins >= n - 1, "%s beats %s (%d of %d matches, sides swapped)" % [pr[0], pr[1], wins, n])
		report.append("Levels: %s beat %s in %d of %d" % [pr[0], pr[1], wins, n])


func test_ball_back_at_last_hitter() -> void:
	# Castro's bug (22 Dec): a ball off an opponent's head that went out counted against the hitter.
	# Cause: a player who had just played the ball was see-through to it for half a second.
	for case in ["fresh", "just played"]:
		var sim := _staged_sim(1)
		var opp := sim.player(1, 0)
		opp.place(250.0)
		# The opponent sends it over; Roc plays it straight back at him.
		sim.rules.last_toucher = opp
		opp.ignore_ball = t.hitter_ignore_time if case == "just played" else 0.0
		var roc := sim.player(0, 0)
		sim._apply_contact(roc, Vector3(1.0, 0.0, 0.0))
		sim.ball.pos = Vector2(opp.x - 14.0, opp.h + t.player_height - 3.0)
		sim.ball.vel = Vector2(320.0, 30.0)
		sim._recompute_path()
		var shots := []
		var result := []
		sim.contact_made.connect(func(p, shot, _q): shots.append([p, shot]))
		sim.point_awarded.connect(func(team, reason, _x): result.append([team, reason]))
		for k in 400:
			sim.step()
			if not result.is_empty():
				break
		var hit: bool = shots.size() >= 1 and shots[0][0] == opp
		check(hit and result.size() == 1 and result[0][0] == 0,
			"ball off the head of an opponent who %s goes out: point to the hitter (%s)" % ["hadn't touched it" if case == "fresh" else "had just played it", result])


func test_jump_heights_by_level() -> void:
	# Castro (22 Dec): Roc and Teo jump a little above the net; on Fàcil the opponents keep the lower jump,
	# on Normal and Difícil everyone jumps the same.
	var peak := func(p: PlayerBody) -> float:
		var top := 0.0
		p.place(80.0)
		p.in_jump = true
		for k in 120:
			p.step(MatchSim.DT)
			p.in_jump = false
			top = maxf(top, p.h)
		return top
	var heights := {}
	for lv in ["facil", "normal", "dificil"]:
		var sim := MatchSim.new(t, profiles, true, 3)
		sim.set_skills(load("res://data/difficulty/partner.tres"), load("res://data/difficulty/%s.tres" % lv))
		heights[lv] = [peak.call(sim.player(0, 0)), peak.call(sim.player(0, 1)), peak.call(sim.player(1, 0))]
	var roc_h: float = heights["normal"][0]
	check(roc_h >= 38.0 and roc_h <= 42.0, "Roc's jump peaks about 40 px up, waist above the tape (%.1f px)" % roc_h)
	check(absf(heights["facil"][1] - roc_h) < 0.5 and absf(heights["facil"][2] - 31.4) < 1.0,
		"Fàcil: Teo jumps like Roc, opponents keep the Phase 1 jump, about 31 px (%s)" % [heights["facil"]])
	check(absf(heights["normal"][2] - roc_h) < 0.5 and absf(heights["dificil"][2] - roc_h) < 0.5,
		"Normal and Difícil: opponents jump as high as Roc (%s, %s)" % [heights["normal"], heights["dificil"]])


func test_roster() -> void:
	# Castro's worksheet, 23 Dec 2026.
	var c := {}
	for id in ALL_CHARACTERS:
		c[id] = load("res://data/characters/%s.tres" % id)
	var roc: CharacterProfile = c["roc"]
	check([roc.velocitat, roc.salt, roc.potencia, roc.defensa] == [8, 8, 7, 7], "Roc is 8/8/7/7")
	var total := func(p: CharacterProfile) -> int: return p.velocitat + p.salt + p.potencia + p.defensa
	check(total.call(roc) > total.call(c["bruce"]) and total.call(roc) > total.call(c["jess"]),
		"Roc is a bit better than Bruce and Jess (%d against %d and %d)" % [total.call(roc), total.call(c["bruce"]), total.call(c["jess"])])
	var pickable := []
	for id in ALL_CHARACTERS:
		if c[id].partner_selectable:
			pickable.append(id)
	check(pickable == ["teo", "laia", "pau", "riba", "laura", "bep", "aina", "pol", "marta"],
		"partners: Teo and the eight stage players; not Roc, Bruce or Jess (%s)" % str(pickable))
	# Roc's real jump with Salt 8: about 40 px x (1 + 3 x 2%)^2 = 45 px.
	var real := [roc, c["teo"], c["laia"], c["pau"]]
	var sim := MatchSim.new(t, real, true, 3)
	var r := sim.player(0, 0)
	r.place(80.0)
	r.in_jump = true
	var top := 0.0
	for k in 120:
		r.step(MatchSim.DT)
		r.in_jump = false
		top = maxf(top, r.h)
	check(top >= 43.5 and top <= 46.5, "Roc with Salt 8 jumps about 45 px (%.1f)" % top)
	# Laura is the tallest: sprite 4 px taller than Roc's, and her hands, sweet spots, block and body go up with it.
	var laura: CharacterProfile = c["laura"]
	check(laura.height_bonus == 4 and laura.sprite_set == "o2_laura", "Laura: her own head, 4 px taller")
	var tall: Dictionary = SpritePainter.load_set("o2_laura")
	var std: Dictionary = SpritePainter.load_set("o2_marta")     # same long wavy hair on the standard body
	check(int(tall["frames"]["idle"]["ay"]) - int(std["frames"]["idle"]["ay"]) == 4, "Laura's sprite stands 4 px taller than the others")
	var tallest := true
	for id in ALL_CHARACTERS:
		if id != "laura" and c[id].height_bonus >= laura.height_bonus:
			tallest = false
	check(tallest, "nobody else is as tall as Laura")
	var s2 := MatchSim.new(t, [profiles[0], profiles[1], laura, profiles[3]], true, 3)
	var lp := s2.player(1, 0)
	var np := s2.player(1, 1)
	lp.place(240.0)
	np.place(240.0)
	check(lp.sweet_spot(PlayerBody.Swing.X).y - np.sweet_spot(PlayerBody.Swing.X).y == 4.0
		and lp.reach_top() - np.reach_top() == 4.0 and lp.body_height() - np.body_height() == 4.0,
		"Laura's overhead sweet spot, reach and body are 4 px higher")
	var above := Vector2(240.0, np.body_height() + t.ball_radius + 2.0)
	check(lp.body_hit(above, t.ball_radius) and not np.body_hit(above, t.ball_radius), "a ball just over a standard head hits Laura")


func test_game_flow() -> void:
	# The whole game as Castro set it out on 23 Dec: intro (black, Esc skips) → menu → level (Fàcil first)
	# → partner (Teo first) → route → VS → match → next stage; four wins unlock Melbourne; a defeat goes
	# back to Puiggròs; Teo stands in for a partner taken from a stage.
	var game: Node = load("res://scenes/game.tscn").instantiate()
	root.add_child(game)
	if game.screens == null:
		game._ready()      # _ready waits for the first frame when run from _initialize
	game.match_ready_hook = func(c: Node) -> void:
		if c.stage == null:
			c._ready()
	var S: Dictionary = game.S
	check(game.state == S.INTRO and game.screens.screen == "intro", "the game opens on the intro")
	check(ResourceLoader.exists("res://assets/video/intro.ogv") and game.video != null and game.video.stream != null,
		"Castro's intro video loads and plays")
	game._process(31.0)
	check(game.state == S.TITLE, "after the video (15 s at most) the intro gives way to the title")
	game._go(S.INTRO)
	game.press("ui_cancel")
	check(game.state == S.MENU and game.screens.cursor == 0, "Esc skips the intro to the menu, on TORNEIG")
	game.press("ui_down")
	game.press("ui_accept")
	check(game.state == S.CONTROLS, "menu: CONTROLS opens the controls page")
	game.press("ui_cancel")
	game.press("ui_down")
	game.press("ui_down")     # past SO (the sound switch, 24 Dec)
	game.press("ui_accept")
	check(game.state == S.CREDITS, "menu: CRÈDITS opens the credits")
	game.press("ui_cancel")
	game.press("ui_down")     # wraps round to TORNEIG
	game.press("ui_accept")
	check(game.state == S.LEVEL and game.screens.cursor == 0, "TORNEIG asks for the level, Fàcil first")
	game.press("ui_accept")
	check(game.state == S.PARTNER and game.screens.level == 0 and game.screens.partners[game.screens.cursor] == "teo",
		"Fàcil chosen; partner screen opens on Teo")
	for k in 7:
		game.press("ui_right")
	check(game.screens.partners[game.screens.cursor] == "pol", "swiping right seven times reaches Pol")
	game.press("ui_left")
	game.press("ui_right")
	game.press("ui_accept")
	check(game.state == S.ROUTE and game.screens.partner_id == "pol" and game.screens.stage_index == 0 and game.screens.won == 0,
		"Pol chosen; the tournament starts at Puiggròs")
	game.press("ui_accept")
	check(game.state == S.VS, "Enter on the route shows the match-up")
	game.press("ui_accept")
	check(game.state == S.MATCH and game.court != null and game.court.tournament, "Enter starts the match in tournament mode")
	if game.court != null:
		check(game.court.level_index == 0 and game.court.profiles[1].id == "pol" and game.court.stage.id == "puiggros",
			"the match uses the chosen level, partner and stage")
	# Win Puiggròs, El Masnou and Menorca, then check Teo stands in for Pol at Barceloneta.
	for k in 3:
		game.on_match_finished(true)
		check(game.state == S.ROUTE and game.screens.won == k + 1 and game.screens.stage_index == k + 1, "win %d: back to the route, next stage" % (k + 1))
		game.press("ui_accept")
		game.press("ui_accept")
	check(game.court != null and game.court.stage.id == "barceloneta", "fourth match is at Barceloneta")
	if game.court != null:
		var ids := [game.court.profiles[2].id, game.court.profiles[3].id]
		var pol: CharacterProfile = load("res://data/characters/pol.tres")
		var stand: CharacterProfile = game.court.profiles[2] if ids[0] == "teo" else game.court.profiles[3]
		check("teo" in ids and not ("pol" in ids) and stand.potencia == pol.potencia and stand.velocitat == pol.velocitat,
			"at Barceloneta Teo plays in Pol's place with Pol's attributes (%s)" % str(ids))
	game.on_match_finished(true)
	check(game.state == S.UNLOCK and game.screens.stage_index == 4 and game.screens.won == 4, "four wins unlock Melbourne")
	game.press("ui_accept")
	check(game.state == S.ROUTE, "then the route shows the final")
	game.press("ui_accept")
	game.press("ui_accept")
	check(game.court != null and game.court.stage.id == "melbourne", "the final is in Melbourne")
	game.on_match_finished(true)
	check(game.state == S.CHAMPIONS, "winning Melbourne: champions")
	game.press("ui_accept")
	check(game.state == S.MENU and game.screens.won == 0 and game.screens.stage_index == 0, "Enter after the champions page: back to the menu, tournament reset")
	# A defeat sends the tournament back to Puiggròs.
	game.press("ui_accept")
	game.press("ui_accept")
	game.press("ui_accept")
	game.press("ui_accept")
	game.on_match_finished(true)
	game.press("ui_accept")
	game.press("ui_accept")
	game.on_match_finished(false)
	check(game.state == S.DEFEAT and game.screens.stage_index == 0 and game.screens.won == 0, "a defeat: back to Puiggròs, no stages won")
	game.press("ui_accept")
	check(game.state == S.ROUTE, "Enter after the defeat page: the route, from Puiggròs")
	game.queue_free()


func test_result_enter_keys() -> void:
	# Castro's bug (23 Dec): after winning, Enter on the result skipped the next page (no champions after the
	# final). Real key presses through the viewport, as on his PC: one Enter on the result must land on the
	# page that follows, and stay there.
	await process_frame       # input only flows once the tree is running (not inside _initialize)
	var game: Node = load("res://scenes/game.tscn").instantiate()
	root.add_child(game)
	if game.screens == null:
		game._ready()
	game.match_ready_hook = func(c: Node) -> void:
		if c.stage == null:
			c._ready()
		c.set_process_unhandled_input(true)
	game.set_process_unhandled_input(true)
	var S: Dictionary = game.S
	var enter := InputEventKey.new()
	enter.keycode = KEY_ENTER
	enter.physical_keycode = KEY_ENTER
	enter.pressed = true
	var release := enter.duplicate()
	release.pressed = false
	var cases := [[4, 4, true, S.CHAMPIONS, "winning the final: the champions page"],
		[3, 3, true, S.UNLOCK, "winning Barceloneta: Melbourne unlocked"],
		[0, 0, true, S.ROUTE, "winning Puiggròs: the route"],
		[2, 2, false, S.DEFEAT, "losing at Menorca: the defeat page"]]
	for c in cases:
		game.screens.partner_id = "teo"
		game.screens.stage_index = c[0]
		game.screens.won = c[1]
		game._go(S.MATCH)
		var court: Node = game.court
		check(court != null, "a match is on before pressing Enter")
		if court == null:
			continue
		court.sim.state = MatchSim.State.OVER
		court.sim.winner = 0 if c[2] else 1
		root.push_input(enter)
		root.push_input(release)
		check(game.state == c[3], "one Enter on the result after %s (state %d)" % [c[4], game.state])
		# A second key straight away (a mashed Space or Enter) is ignored for a moment, then works.
		root.push_input(enter)
		root.push_input(release)
		check(game.state == c[3], "a mashed key right after the match doesn't skip the page (%s)" % c[4])
		game._process(game.AFTER_MATCH_SECONDS + 0.1)
		root.push_input(enter)
		root.push_input(release)
		check(game.state != c[3], "after half a second Enter moves on from the page (%s)" % c[4])
	game.queue_free()


func test_title_art() -> void:
	# Castro, 23 Dec: the title shows Roc's headshot and a spinning ball (tools/ui/make_title.py).
	var roc: Texture2D = load("res://assets/ui/title/roc.png")
	var ball: Texture2D = load("res://assets/ui/title/ball.png")
	check(roc != null and roc.get_height() >= 120 and roc.get_width() >= 120, "the title has Roc's big headshot")
	check(ball != null and ball.get_height() % ball.get_width() == 0 and ball.get_height() / ball.get_width() >= 8,
		"the title ball is a sheet of square frames")
	if ball != null:
		var img := ball.get_image()
		var w := img.get_width()
		var differ := 0
		var opaque := 0
		for y in w:
			for x in w:
				var c0 := img.get_pixel(x, y)
				if c0.a > 0.5:
					opaque += 1
				var c1 := img.get_pixel(x, w + y)
				if not c0.is_equal_approx(c1):
					differ += 1
		check(opaque > w * w * 0.7, "the ball fills its frame")
		check(differ > 0, "the ball turns from one frame to the next")


func test_portraits() -> void:
	# Castro's approved roster (24 Dec): all twelve characters have an 80 x 64 headshot in their own
	# colours, with the face in the window the select screen crops, and the tank top along the bottom.
	var navy: CharacterProfile = load("res://data/characters/roc.tres")
	for id in ALL_CHARACTERS:
		check(PortraitPainter.exists(id), "%s has a headshot" % id)
		var tex := PortraitPainter.texture(id)
		check(tex != null and tex.get_width() == 80 and tex.get_height() == 64, "%s's headshot loads at 80 x 64" % id)
		if tex == null:
			continue
		var img := tex.get_image()
		var face := 0
		var bottom := 0
		for y in 64:
			for x in 80:
				if img.get_pixel(x, y).a < 0.5:
					continue
				if x >= 30 and x < 62 and y >= 18 and y < 44:
					face += 1
				if y >= 58:
					bottom += 1
		check(face >= 600 and bottom >= 200, "%s's face sits in the crop window and the shoulders reach the bottom (%d, %d)" % [id, face, bottom])
		check(PortraitPainter.paint(id, navy.kit_ramp, navy.trim_ramp) != null, "%s's headshot can still be repainted" % id)


# ------------------------------------------------------------------ text

func test_catalan_text_renders() -> void:
	var required := "àèéíïòóúüçÀÈÉÍÏÒÓÚÜÇ·’"
	for ch in required:
		check(PixelText.has_char(ch), "lettering has Catalan character '%s'" % ch)
	var missing := {}
	var all := Txt.all()
	check(all.size() > 5, "text file loads")
	for key in all:
		var s: String = all[key]
		var re := RegEx.create_from_string("\\{[a-z_]+\\}")
		s = re.sub(s, "", true)
		for ch in s:
			if not PixelText.has_char(ch):
				missing[ch] = key
	for p in profiles:
		for ch in p.display_name:
			if not PixelText.has_char(ch):
				missing[ch] = p.id
	for id in ALL_CHARACTERS:
		var prof: CharacterProfile = load("res://data/characters/%s.tres" % id)
		for ch in prof.display_name:
			if not PixelText.has_char(ch):
				missing[ch] = prof.id
	check(missing.is_empty(), "every on-screen character has a glyph (missing: %s)" % str(missing))


func test_lettering_renders() -> void:
	# Accented capitals carry their accent above the cap, the cedilla below, and lower case draws as capitals.
	var a := PixelText.render_image("A", "hud", 1)
	var a_acc := PixelText.render_image("À", "hud", 1)
	check(_ink_top(a_acc) < _ink_top(a), "À has its accent above the A")
	var c := PixelText.render_image("C", "hud", 1)
	var c_ced := PixelText.render_image("Ç", "hud", 1)
	check(_ink_bottom(c_ced) > _ink_bottom(c), "Ç has its cedilla below the C")
	check(PixelText.width("roc n’ ball") == PixelText.width("ROC N' BALL"), "lower case and ’ draw as capitals and '")
	# Scale 2 doubles the letters but keeps the outline 1 px, as on the approved sheet.
	var w1 := PixelText.width("QUATRE TOCS!")
	var img2 := PixelText.render_image("QUATRE TOCS!", "banner", 2)
	check(img2.get_width() == w1 * 2 + 2 * PixelText.pad(2), "scale 2 image is twice the letter width plus padding")
	var p := PixelText.pad(2)
	var cap_top := p + 2 * 2
	# Left edge of the Q at mid height: outline pixel just outside the ink, then the face.
	var y := cap_top + 6
	var x0 := -1
	for x in img2.get_width():
		if img2.get_pixel(x, y).a > 0.5:
			x0 = x
			break
	check(x0 == p - 1 and img2.get_pixel(x0, y).is_equal_approx(PixelText.BROWN) and img2.get_pixel(x0 + 1, y).is_equal_approx(PixelText.CREAM),
		"outline is 1 px at scale 2, face cream at the top half")
	var low := cap_top + 7 * 2 - 2
	var orange := false
	for x in img2.get_width():
		if img2.get_pixel(x, low).is_equal_approx(PixelText.ORANGE):
			orange = true
			break
	check(orange, "banner letters turn orange in the lower band")
	# Every glyph is the full 11 rows and the space has width.
	check(PixelText.width(" ") >= 3, "space has width")
	check(PixelText.cap_height(1) == 7 and PixelText.cap_height(2) == 14, "cap height 7 px, 14 px at scale 2")


func _ink_top(img: Image) -> int:
	for y in img.get_height():
		for x in img.get_width():
			if img.get_pixel(x, y).is_equal_approx(PixelText.CREAM):
				return y
	return -1


func _ink_bottom(img: Image) -> int:
	for y in range(img.get_height() - 1, -1, -1):
		for x in img.get_width():
			if img.get_pixel(x, y).is_equal_approx(PixelText.CREAM):
				return y
	return -1


# ------------------------------------------------------------------ stages and sprites (visual preview)

const STAGE_IDS := ["1_puiggros", "2_masnou", "3_menorca", "4_barceloneta", "5_melbourne"]


func test_stages_and_sprites() -> void:
	var stage_list: Array = []
	for id in STAGE_IDS:
		var st = load("res://data/stages/%s.tres" % id)
		check(st is StageData, "stage %s loads" % id)
		if not st is StageData:
			continue
		stage_list.append(st)
		check(st.background != null and st.background.get_width() == 352 and st.background.get_height() == 240,
			"stage %s has a 352 x 240 background" % id)
		check(Txt.get_text(st.location_key) != st.location_key, "stage %s has a location name" % id)
		check(st.opponent_kit.size() == 3 and st.opponent_trim.size() == 2, "stage %s has an opponent kit" % id)
	check(stage_list.size() == 5, "five stages")
	if stage_list.size() == 5:
		check(stage_list[0].surface == "grass", "Puiggròs is a grass court")
		check(_close(stage_list[1].ball_color, Color("ff4fa3")), "El Masnou has the pink ball")
		check(stage_list[1].opponent_kit[0].r > 0.9 and stage_list[1].opponent_kit[0].b < 0.5 and stage_list[1].opponent_trim[0].b > 0.9,
			"El Masnou plays in yellow with white stripes (Castro, 23 Dec)")
		check(stage_list[4].opponent_sunglasses, "Melbourne opponents wear sunglasses")
		var names := []
		for st in stage_list:
			names.append("%s i %s" % [st.opponent_1.display_name, st.opponent_2.display_name])
		check(names == ["LAIA i PAU", "RIBA i LAURA", "BEP i AINA", "POL i MARTA", "BRUCE i JESS"], "each stage has its pair: %s" % [names])
	# Every character's sprite set has every frame the match screen draws, and paints cleanly.
	for id in ALL_CHARACTERS:
		var prof: CharacterProfile = load("res://data/characters/%s.tres" % id)
		check(prof.display_name != "" and prof.velocitat + prof.salt + prof.potencia + prof.defensa >= 18, "%s has a name and attributes" % id)
		check(prof.hair_ramp.size() == 4 and prof.skin_ramp.size() == 4 and prof.kit_ramp.size() == 3
			and prof.trim_ramp.size() == 2, "%s has colour ramps" % prof.id)
		for set_name in [prof.sprite_set, prof.sprite_set + "_shades"]:
			if set_name.ends_with("_shades") and not FileAccess.file_exists("res://data/sprites/%s.json" % set_name):
				continue
			var frames := SpritePainter.paint(set_name, {"hair": prof.hair_ramp, "skin": prof.skin_ramp,
				"kit": prof.kit_ramp, "trim": prof.trim_ramp})
			var ok := not frames.is_empty()
			for f in SpritePainter.REQUIRED_FRAMES:
				ok = ok and frames.has(f) and frames[f]["tex"] != null
			check(ok, "sprite set %s has every frame" % set_name)
			if ok:
				var idle: Texture2D = frames["idle"]["tex"]
				var height: int = frames["idle"]["ay"] + 1
				check(height >= 44 and height <= 52 + prof.height_bonus, "%s stands %d px tall (expected about 48, Laura 4 more)" % [set_name, height])
	# Every pixel label in every set is a known colour slot.
	for set_name in ["roc", "curly_tall", "long", "short", "buzz", "medium", "long_shades", "short_shades", "buzz_shades", "medium_shades",
			"head_teo", "head_laia", "head_pau", "head_riba", "head_laura", "head_bep", "head_aina", "head_pol", "head_marta", "head_bruce", "head_jess",
			"o2_roc", "o2_teo", "o2_laia", "o2_pau", "o2_riba", "o2_laura", "o2_bep", "o2_aina", "o2_pol", "o2_marta", "o2_bruce", "o2_jess"]:
		var s := SpritePainter.load_set(set_name)
		var n: int = s["labels"].size()
		var bad := 0
		for f in s["frames"]:
			for v in s["frames"][f]["data"]:
				if v != 255 and v >= n:
					bad += 1
		check(bad == 0, "sprite set %s uses only known colour slots" % set_name)
	# The match screen switches through all five stages without errors.
	var scene: PackedScene = load("res://scenes/beach_court.tscn")
	var court: Node = scene.instantiate()
	root.add_child(court)
	if court.stages.is_empty():
		court._ready()   # _ready waits for the first frame when run from _initialize
	for i in 5:
		court.set_stage(i)
		check(court.stage == stage_list[i] and court.sprites[0].size() >= SpritePainter.REQUIRED_FRAMES.size()
			and court.sprites[3].size() >= SpritePainter.REQUIRED_FRAMES.size(), "match screen switches to stage %d" % (i + 1))
	check(_close(court.ball_color, Color("fbf6e6")), "ball is white at Melbourne")
	court.queue_free()


func _close(a: Color, b: Color) -> bool:
	return absf(a.r - b.r) < 0.01 and absf(a.g - b.g) < 0.01 and absf(a.b - b.b) < 0.01


# ------------------------------------------------------------------ animated backgrounds

func test_animated_backgrounds() -> void:
	for name in STAGE_IDS:
		var id: String = (load("res://data/stages/%s.tres" % name) as StageData).id
		var dir := AnimatedBackground.DIR + id + "/"
		var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(dir + "scene.json"))
		check(data is Dictionary and data["layers"].size() >= 5, "%s has an animated scene" % id)
		if not data is Dictionary:
			continue
		var bad := []
		var images := []
		for l: Dictionary in data["layers"]:
			var tex: Texture2D = load(dir + l["src"])
			if tex == null:
				bad.append(l["src"] + " missing")
				continue
			var img := tex.get_image()
			img.convert(Image.FORMAT_RGBA8)
			images.append(img)
			if tex.get_width() != int(l["w"]) or tex.get_height() != int(l["h"]) * int(l["n"]):
				bad.append(l["src"] + " sheet size")
			for q in l.get("seq", []):
				if q < 0 or q >= l["n"]:
					bad.append(l["src"] + " frame order")
			if l.has("path"):
				var p: Array = l["path"]
				var ordered: bool = p[0][0] == 0 and is_equal_approx(p[-1][0], l["period"])
				for i in range(1, p.size()):
					ordered = ordered and p[i][0] >= p[i - 1][0]
				if not ordered:
					bad.append(l["src"] + " path times")
				# Loops without a jump, unless the jump happens off screen.
				var gap := Vector2(p[0][1], p[0][2]).distance_to(Vector2(p[-1][1], p[-1][2]))
				var hidden := true
				for e in [p[0], p[-1]]:
					var x: float = l["x"] + e[1]
					hidden = hidden and (x + l["w"] <= 16 or x >= 336)
				if gap > 1.5 and not hidden:
					bad.append("%s jumps %d px" % [l["src"], gap])
		check(bad.is_empty(), "%s layers are sound: %s" % [id, bad])
		if images.size() != data["layers"].size():
			continue
		# No holes: the layers cover the whole screen at any moment.
		var holes := 0
		for time in [0.0, 13.7, 45.3]:
			var full := Image.create(352, 240, false, Image.FORMAT_RGBA8)
			for i in images.size():
				var l: Dictionary = data["layers"][i]
				var at := (Vector2(l["x"], l["y"]) + AnimatedBackground.offset_at(l, time)).floor()
				var frame := AnimatedBackground.frame_at(l, time)
				full.blend_rect(images[i], Rect2i(0, frame * int(l["h"]), int(l["w"]), int(l["h"])), Vector2i(at))
			for y in 240:
				for x in range(16, 336):
					if full.get_pixel(x, y).a < 1.0:
						holes += 1
		check(holes == 0, "%s covers the screen (%d empty pixels)" % [id, holes])
	# In the match: behind the court, changes with the stage, stops with the pause.
	var court: Node = (load("res://scenes/beach_court.tscn") as PackedScene).instantiate()
	root.add_child(court)
	if court.stages.is_empty():
		court._ready()
	court.set_stage(2)
	check(court.scenery.is_loaded() and court.scenery.show_behind_parent, "the match draws the scenery behind the court")
	court._process(0.1)
	court.scenery._process(0.1)
	var before: float = court.scenery.time
	court.paused = true
	court._process(0.1)
	court.scenery._process(0.1)
	check(before > 0.0 and court.scenery.time == before, "the scenery stops when the game is paused")
	court.free()


# ================================================================= sound (24 Dec 2026)

## The Sound autoload (not visible by name to a --script test runner when it compiles).
func snd() -> Node:
	return root.get_node("/root/Sound")


func test_audio_files() -> void:
	await process_frame      # the Sound autoload joins the tree after the first frame
	# Every name in data/audio.json has its file; loops loop; lengths as in the sound list sent to Castro.
	var files: Dictionary = snd().cfg.get("files", {})
	check(files.size() >= 45, "audio.json lists the music, jingles, effects and stage sounds (%d)" % files.size())
	for name: String in files:
		var s: AudioStream = snd().stream(name)
		check(s != null, "%s has a file that loads" % name)
		if s == null:
			continue
		var e: Dictionary = files[name]
		var len_s: float = s.get_length()
		if bool(e.get("loop", false)) and s is AudioStreamOggVorbis:
			check(s.loop, "%s loops" % name)
		if name.begins_with("music_") and name != "music_intro" and name != "music_champions":
			check(len_s >= 60.0 and len_s <= 120.0, "%s lasts 60 to 120 s (%.1f)" % [name, len_s])
		elif name.begins_with("jingle_"):
			check(len_s >= 1.5 and len_s <= 8.0, "%s is a short jingle (%.1f s)" % [name, len_s])
		elif name.begins_with("sfx_") and name != "sfx_applause" and name not in snd().cfg.get("stage_sounds", []):
			check(len_s > 0.05 and len_s < 1.5, "%s is a short effect (%.2f s)" % [name, len_s])
	check(absf(snd().stream("music_intro").get_length() - 14.0) < 0.05, "intro music is 14.0 s, as long as the intro video")
	var champ: AudioStreamOggVorbis = snd().stream("music_champions")
	check(champ.loop and absf(champ.loop_offset - 7.5) < 0.01, "champions music loops after its 7.5 s fanfare")
	for id: String in snd().cfg.get("stages", {}):
		var st: Dictionary = snd().cfg["stages"][id]
		check(snd().has_sound(st["music"]) and snd().has_sound(st["ambience"]), "%s has music and a background sound" % id)
	# A missing file is silent, not an error (Castro can swap sounds one at a time).
	check(snd().stream("sfx_does_not_exist") == null and snd().sfx("sfx_does_not_exist") == null, "a sound without a file is silent")


func test_audio_flow() -> void:
	await process_frame      # the Sound autoload joins the tree after the first frame
	var game: Node = load("res://scenes/game.tscn").instantiate()
	root.add_child(game)
	if game.screens == null:
		game._ready()
	var S: Dictionary = game.S
	check(snd().music_name == "music_intro", "the intro plays its music")
	game.press("ui_accept")
	check(snd().music_name == "music_title", "skipping the intro starts the title music")
	var n: int = snd().history.size()
	game.press("ui_down")
	check(snd().history.slice(n).has("sfx_menu_move"), "moving the menu cursor blips")
	game.press("ui_accept")
	check(snd().history.slice(n).has("sfx_menu_select") and snd().music_name == "music_title", "choosing blips and the title music carries on")
	game.press("ui_cancel")
	check(snd().history.back() == "sfx_menu_back", "Esc has its own blip")
	game._go(S.VS)
	check(snd().history.has("jingle_vs") and snd().music_name == "", "the VS screen stops the music for its jingle")
	game.screens.stage_index = 1
	game._go(S.MATCH)
	check(snd().music_name == "music_masnou" and snd().ambience_name == "amb_masnou", "El Masnou plays its music and its seaside sounds")
	game.on_match_finished(true)
	check(game.state == S.ROUTE and snd().after_jingle == "music_title", "after a win the route plays the stage-won jingle, then the title music")
	game._go(S.UNLOCK)
	check(snd().history.back() == "jingle_melbourne_unlock", "Melbourne unlocked has its jingle")
	game._go(S.CHAMPIONS)
	check(snd().music_name == "music_champions", "the champions page plays its music")
	game.screens.stage_index = 2
	game._go(S.MATCH)
	game.on_match_finished(false)
	check(game.state == S.DEFEAT and snd().history.back() == "jingle_tournament_lost", "a defeat plays the back-to-Puiggròs jingle")
	game.queue_free()
	snd().stop_all()


func _court(stage: int) -> Node:
	var court: Node = load("res://scenes/beach_court.tscn").instantiate()
	court.config = {"stage": stage, "level": 1, "partner": "teo"}
	root.add_child(court)
	if court.stage == null:
		court._ready()
	return court


func test_match_sounds() -> void:
	await process_frame      # the Sound autoload joins the tree after the first frame
	var court := _court(1)
	var sim: MatchSim = court.sim
	var n: int = snd().history.size()
	# A demo rally: the AI plays Roc too.
	sim.players[0].is_human = false
	sim.ais[0] = PlayerAI.new(sim, sim.players[0], 99)
	sim.set_skills(court.partner_skill, court.levels[1])
	for i in 60 * 150:
		sim.step(MatchSim.DT)
		court._process(MatchSim.DT)
		if sim.state == MatchSim.State.OVER or sim.rules.score[0] + sim.rules.score[1] >= 3:
			break
	var heard: Array = snd().history.slice(n)
	for name in ["sfx_bump", "sfx_set", "sfx_spike", "sfx_ball_sand", "sfx_jump", "sfx_land"]:
		check(heard.has(name), "a rally at El Masnou makes the %s sound" % name)
	check(heard.has("sfx_point_won") or heard.has("sfx_point_lost"), "points chime")
	check(heard.has("sfx_serve_safe") or heard.has("sfx_serve_power"), "serves are heard")
	# Match point: the team that reaches it celebrates, either side, and only before the match is won.
	sim.rules.score = [10, 5]
	court._on_point(0, VolleyballRules.REASON_IN, 100.0)
	check(court.celebrate_team == 0 and snd().history.back() == "jingle_match_point", "match point: high five and its jingle")
	var before: int = snd().history.size()
	court._process(court.CLAP_AT + 0.01)
	check(snd().history.slice(before).has("sfx_high_five"), "the hands clap at the top of the jump")
	var lift: Vector2 = court.celebration_offset(sim.players[0])
	check(lift.y < -10.0, "Roc jumps for the high five (%.0f px)" % -lift.y)
	court._process(court.CELEBRATE_SECONDS)
	check(court.celebrate_team == -1, "the celebration ends within the point pause")
	sim.rules.score = [10, 11]
	court._on_point(1, VolleyballRules.REASON_IN, 200.0)
	check(court.celebrate_team == 1, "the rivals celebrate their match point too (10-11)")
	court.celebrate_team = -1
	sim.rules.score = [9, 9]
	court._on_point(0, VolleyballRules.REASON_IN, 100.0)
	check(court.celebrate_team == -1, "no celebration at 9-9")
	sim.rules.score = [11, 8]
	court._on_point(0, VolleyballRules.REASON_IN, 100.0)
	check(court.celebrate_team == -1, "no high five on the winning point (the result has its own)")
	# Grass at Puiggròs.
	court.queue_free()
	var grass := _court(0)
	grass._on_ball_event("sand")
	check(snd().history.back() == "sfx_ball_grass", "the ball lands on grass at Puiggròs")
	check(snd().music_name == "music_puiggros" and snd().ambience_name == "amb_puiggros", "Puiggròs plays its own music and countryside")
	# Pause holds the music and stage sounds.
	var ev := InputEventAction.new()
	ev.action = "pause"
	ev.pressed = true
	grass._unhandled_input(ev)
	check(grass.paused and snd().music_player.stream_paused, "pause holds the music")
	grass._unhandled_input(ev)
	check(not snd().music_player.stream_paused, "and lets it go again")
	grass.sim.match_over.emit(0)
	check(snd().history.has("jingle_match_win") and snd().history.back() == "sfx_applause", "a win: fanfare and applause")
	grass.queue_free()
	snd().stop_all()


func test_stage_sounds() -> void:
	await process_frame      # the Sound autoload joins the tree after the first frame
	# The tractor's engine is heard while it drives, panned with it; parked just off screen it is silent.
	var court := _court(0)
	var ss = court.stage_sounds
	check(ss.emitters.size() == 1 and ss.emitters[0]["sound"] == "sfx_tractor", "Puiggròs has the tractor sound")
	_run_scenery(court, 50.0, 1.0)          # parked off screen (40 s to 58 s)
	check(float(ss.emitters[0]["g"]) == 0.0, "no tractor sound while it is parked off screen")
	_run_scenery(court, 21.0, 1.0)          # half way across
	var p: AudioStreamPlayer2D = ss.emitters[0]["player"]
	check(float(ss.emitters[0]["g"]) > 0.95 and absf(p.position.x - 160.0) < 40.0, "full volume mid-screen, panned with the tractor (x %.0f)" % p.position.x)
	_run_scenery(court, 4.0, 0.6)           # just setting off, still off screen: quiet
	check(float(ss.emitters[0]["g"]) < 0.5, "quiet as it sets off out of sight (%.2f)" % float(ss.emitters[0]["g"]))
	court.queue_free()
	var masnou := _court(1)
	var tr: Dictionary = masnou.stage_sounds.emitters[0]
	_run_scenery(masnou, 25.0, 1.0)         # the train waits off screen between its passes
	check(float(tr["g"]) == 0.0, "no train sound between passes")
	_run_scenery(masnou, 6.0, 1.0)
	check(float(tr["g"]) > 0.95, "the train is heard as it passes")
	masnou.queue_free()
	var bcn := _court(3)
	var cab: Dictionary = bcn.stage_sounds.emitters[0]
	_run_scenery(bcn, 10.0, 1.0)
	check(float(cab["g"]) > 0.9, "the cable car creaks while the cabin moves")
	_run_scenery(bcn, 25.0, 1.0)
	check(float(cab["g"]) < 0.1, "and goes quiet while it waits at the tower")
	bcn.queue_free()
	var mel := _court(4)
	check(mel.scenery.layer_index("kangaroo.png") >= 0, "a kangaroo hops along Brighton beach")
	var n: int = snd().history.size()
	_run_scenery(mel, 4.0, 2.0)
	var hops: int = snd().history.slice(n).count("sfx_kangaroo_hop")
	check(hops >= 3 and hops <= 5, "one hop sound per landing (%d in 2 s)" % hops)
	n = snd().history.size()
	_run_scenery(mel, 30.0, 2.0)
	check(snd().history.slice(n).count("sfx_kangaroo_hop") == 0, "no hops heard once it has gone")
	mel.queue_free()
	snd().stop_all()


## Plays a stage's scenery and its sounds for 'seconds', starting at 'from'.
func _run_scenery(court: Node, from: float, seconds: float) -> void:
	court.scenery.time = from
	for e in court.stage_sounds.emitters:
		e.erase("last")
	for i in int(seconds * 60):
		court.scenery.time += 1.0 / 60.0
		court.stage_sounds._process(1.0 / 60.0)


func test_stage_ai_step() -> void:
	# Castro (24 Dec): opponents 2% better at each stage, from Puiggròs (0, 2, 4, 6, 8%).
	await process_frame
	var expect := [0.0, 0.02, 0.04, 0.06, 0.08]
	for i in 5:
		var court := _court(i)
		var lvl: AISkill = court.levels[1]
		var opp: AISkill = court.sim.skills[2]
		check(absf(court.stage.ai_step - expect[i]) < 0.0001, "%s: opponents %d%% better" % [court.stage.id, int(round(expect[i] * 100))])
		check(absf(opp.reaction - lvl.reaction / (1.0 + expect[i])) < 0.0001 and opp.read_error <= lvl.read_error, "%s: they react quicker and misread less" % court.stage.id)
		check(court.sim.skills[0] == null and court.sim.skills[1] == court.partner_skill, "%s: Teo keeps his own level" % court.stage.id)
		check(court.sim.players[2].jump_scale == lvl.jump_scale, "%s: jump height unchanged" % court.stage.id)
		court.queue_free()
	check(levels_unchanged(), "the level files themselves are not changed")


func levels_unchanged() -> bool:
	var n: AISkill = load("res://data/difficulty/normal.tres")
	return absf(n.reaction - 0.25) < 0.0001


func test_hi_portraits() -> void:
	# Castro chose option B (24 Dec): select-screen panels at twice the detail (108 x 112 at 1x).
	for id in ["roc", "teo", "laia", "pau", "riba", "laura", "bep", "aina", "pol", "marta", "bruce", "jess"]:
		var path := "res://assets/portraits/hi/%s.png" % id
		check(ResourceLoader.exists(path), "%s has a detailed panel portrait" % id)
		if not ResourceLoader.exists(path):
			continue
		var im: Image = (load(path) as Texture2D).get_image()
		check(im.get_width() == 108 and im.get_height() == 112, "%s panel portrait is 108 x 112" % id)
		check(im.get_pixel(54, 60).a > 0.5 and im.get_pixel(1, 1).a < 0.5, "%s: face in the middle, clear corner for the sky" % id)
	# Roc's eyebrows are light brown now, not black (Castro, 24 Dec): no near-black pixels in the brow band.
	var roc: Image = (load("res://assets/portraits/hi/roc.png") as Texture2D).get_image()
	var dark := 0
	for y in range(26, 38):          # the brow band (black brows gave 103 dark pixels here)
		for x in range(50, 96):
			var c := roc.get_pixel(x, y)
			if c.a > 0.5 and c.v < 0.25:
				dark += 1
	check(dark < 50, "Roc's brows are light brown, not black (%d dark pixels)" % dark)


func test_option2_sprites() -> void:
	# Castro chose option 2 (24 Dec): bodies built as pixel art, heads by hand, new moves.
	await process_frame
	var ids := ["roc", "teo", "laia", "pau", "riba", "laura", "bep", "aina", "pol", "marta", "bruce", "jess"]
	for id in ids:
		var prof: CharacterProfile = load("res://data/characters/%s.tres" % id)
		check(prof.sprite_set == "o2_%s" % id, "%s uses the option 2 set" % id)
		var s := SpritePainter.load_set(prof.sprite_set)
		for f in ["serve", "block", "land", "lose", "fall", "ready", "windup"]:
			check(s["frames"].has(f), "%s has the %s frame" % [id, f])
		check(s["labels"].has("eye"), "%s's set has eye whites" % id)
	var teo := SpritePainter.paint("o2_teo", {"hair": PackedColorArray([Color.RED, Color.RED, Color.RED, Color.RED]),
		"skin": PackedColorArray([Color.BLUE, Color.BLUE, Color.BLUE, Color.BLUE]), "kit": PackedColorArray([Color.GREEN, Color.GREEN, Color.GREEN]),
		"trim": PackedColorArray([Color.WHITE, Color.WHITE])})
	var img: Image = (teo["idle"]["tex"] as Texture2D).get_image()
	var eye := 0
	for y in img.get_height():
		for x in img.get_width():
			if img.get_pixel(x, y).is_equal_approx(SpritePainter.EYE):
				eye += 1
	check(eye >= 1, "eye whites are painted (fixed colour)")
	# Running: the head sits 1 px in front of where it is when standing (Castro, 24 Dec).
	check(_head_front("o2_teo", "run0") - _head_front("o2_teo", "idle") >= 0, "the head leads the body when running")
	# The new moves in a match.
	var court := _court(0)
	var sim: MatchSim = court.sim
	var roc := sim.players[0]
	sim.state = MatchSim.State.SERVE
	sim.server = roc
	check(court._frame_for(roc, 0, court._pose(roc)) == "serve", "the server holds the ball up to toss it")
	sim.state = MatchSim.State.RALLY
	court.land_t[0] = 0.1
	roc.vx = 0.0
	check(court._frame_for(roc, 0, court._pose(roc)) == "land", "a short crouch after landing")
	court.land_t[0] = 0.0
	check(court._frame_for(roc, 0, "block") == "block", "blocking uses the block frame, not the set")
	sim.state = MatchSim.State.OVER
	sim.winner = 1
	check(court._frame_for(roc, 0, court._pose(roc)) == "lose" and court._frame_for(sim.players[2], 2, court._pose(sim.players[2])) == "celebrate",
		"at the end the losers put their hands on their knees, the winners celebrate")
	court.queue_free()


## Rightmost head pixel (hx/sx labels) of a frame, measured from the frame's foot anchor.
func _head_front(set_name: String, frame: String) -> int:
	var s := SpritePainter.load_set(set_name)
	var fr: Dictionary = s["frames"][frame]
	var labels: Array = s["labels"]
	var data: PackedByteArray = fr["data"]
	var best := -999
	for k in data.size():
		var v := data[k]
		if v != 255 and (String(labels[v]).begins_with("hx") or String(labels[v]).begins_with("sx")):
			best = maxi(best, k % int(fr["w"]) - int(fr["ax"]))
	return best


func test_sound_switch() -> void:
	# Castro (24 Dec): switch music, effects, both or nothing, from the menu (SO) or with M anywhere.
	await process_frame
	var snd: Node = snd()
	var music_bus := AudioServer.get_bus_index("Music")
	var fx_bus := AudioServer.get_bus_index("Effects")
	check(music_bus > 0 and fx_bus > 0, "Music and Effects buses exist")
	snd.set_mode(0)
	check(not AudioServer.is_bus_mute(music_bus) and not AudioServer.is_bus_mute(fx_bus), "TOT: music and effects on")
	snd.cycle_mode(1)
	check(snd.mode == 1 and not AudioServer.is_bus_mute(music_bus) and AudioServer.is_bus_mute(fx_bus), "MÚSICA: music only")
	snd.cycle_mode(1)
	check(snd.mode == 2 and AudioServer.is_bus_mute(music_bus) and not AudioServer.is_bus_mute(fx_bus), "EFECTES: effects only")
	snd.cycle_mode(1)
	check(snd.mode == 3 and AudioServer.is_bus_mute(music_bus) and AudioServer.is_bus_mute(fx_bus), "SENSE SO: nothing")
	var f := ConfigFile.new()
	check(f.load("user://settings.cfg") == OK and int(f.get_value("sound", "mode", -1)) == 3, "the setting is saved for next time")
	snd.cycle_mode(1)
	check(snd.mode == 0, "and round again to TOT")
	check(snd.music_player.bus == "Music" and snd.amb_player.bus == "Effects" and snd._sfx[0].bus == "Effects", "music and jingles on Music, effects and stage sounds on Effects")
	for k in ["menu_sound", "sound_all", "sound_music", "sound_fx", "sound_off"]:
		check(Txt.get_text(k) != k and _all_glyphs(Txt.get_text(k)), "%s has Catalan text with every letter" % k)
	# Main menu: TORNEIG, CONTROLS, SO, CRÈDITS
	var game: Node = load("res://scenes/game.tscn").instantiate()
	root.add_child(game)
	if game.screens == null:
		game._ready()
	var S: Dictionary = game.S
	game._go(S.MENU)
	game.press("ui_down")
	game.press("ui_down")
	check(game.menu_cursor == 2, "the SO item is third in the menu")
	game.press("ui_accept")
	check(game.state == S.MENU and snd.mode == 1, "Enter on SO changes the setting and stays on the menu")
	game.press("ui_left")
	check(snd.mode == 0, "← goes back a setting")
	game.press("ui_down")
	game.press("ui_accept")
	check(game.state == S.CREDITS, "CRÈDITS is now the fourth item")
	var ev := InputEventKey.new()
	ev.physical_keycode = KEY_M
	ev.pressed = true
	game._input(ev)
	check(snd.mode == 1 and game.sound_icon.shown < 0.1, "M switches the sound and shows the icon")
	snd.set_mode(0)
	game.queue_free()
	check(Txt.get_text("cr_music_n") == "CLAUDE (ANTHROPIC)", "credits: MÚSICA I SO, CLAUDE (ANTHROPIC)")


func _all_glyphs(s: String) -> bool:
	for ch in s:
		if not PixelText.has_char(ch):
			return false
	return true


func test_route_grey() -> void:
	# Castro (24 Dec, option B): stages still to come greyed (80%, 70% brightness); Melbourne stays hidden.
	await process_frame
	var src: Image = (load("res://assets/ui/cards/menorca.png") as Texture2D).get_image()
	src.decompress()
	var img: Image = MenuScreens.grey_image(src)
	var sat_src := 0.0
	var sat_grey := 0.0
	var lum_src := 0.0
	var lum_grey := 0.0
	for y in range(0, img.get_height(), 3):
		for x in range(0, img.get_width(), 3):
			var a := src.get_pixel(x, y)
			var b := img.get_pixel(x, y)
			sat_src += a.s
			sat_grey += b.s
			lum_src += a.v
			lum_grey += b.v
	check(sat_grey < sat_src * 0.35, "coming stages lose most of their colour (%.2f of it left)" % (sat_grey / maxf(sat_src, 0.001)))
	check(lum_grey < lum_src * 0.8 and lum_grey > lum_src * 0.4, "and are darker, but still visible (%.2f)" % (lum_grey / maxf(lum_src, 0.001)))
