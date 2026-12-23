class_name MatchSim
extends RefCounted
## One match, simulated at a fixed 60 Hz. No drawing and no input reading:
## the view (or a test) writes Roc's intents and calls step(). This is what the headless tests run.

signal contact_made(player: PlayerBody, shot: String, quality: float)
signal ball_event(kind: String)                       ## "net", "tape", "sand"
signal point_awarded(team: int, reason: String, land_x: float)
signal serve_waiting(server: PlayerBody)
signal match_over(winner: int)
## The last serve was a power serve (X); the match screen picks its sound from it.
var last_serve_power := false

enum State { SERVE, RALLY, POINT, OVER }
const DT := 1.0 / 60.0
## Safety stop: a ball always lands within a few seconds of its last touch.
const MAX_FLIGHT_TIME := 10.0

var t: Tuning
var rng := RandomNumberGenerator.new()
var ball: BallBody
var players: Array[PlayerBody] = []
var ais: Array = [null, null, null, null]   ## PlayerAI per player, null for the human
var rules: VolleyballRules
var state := State.SERVE
var state_time := 0.0
var server: PlayerBody
var tick := 0

## Predicted flight: path[i] is where the ball will be i ticks after path_tick.
## Recomputed whenever the flight changes (contact, net, body). Ignores players.
var path := PackedVector2Array()
var path_tick := 0
var path_land_index := -1

var land_x := 0.0
var touched_net_since_contact := false
var rally_contacts := 0       ## contacts in the current rally, serve included
var flight_time := 0.0        ## time since the last touch
var _last_fast := 0.0         ## how fast the ball being played was (0..1), for contact_error
var winner := -1
## AI level per player (null = human). Opponents use the chosen level, Teo the partner level.
## A level's jump_scale also sets how high those players jump (Fàcil opponents jump lower).
var skills: Array = [null, null, null, null]


func _init(tuning: Tuning, profiles: Array, roc_is_human: bool, seed_value: int = 1, first_serve: int = 0) -> void:
	t = tuning
	rng.seed = seed_value
	ball = BallBody.new(t)
	for i in 4:
		players.append(PlayerBody.new(t, profiles[i], i / 2, i % 2))
	players[0].is_human = roc_is_human
	for i in 4:
		if not players[i].is_human:
			ais[i] = PlayerAI.new(self, players[i], seed_value * 31 + i)
	rules = VolleyballRules.new(t, first_serve)
	rules.point_scored.connect(_on_point)
	setup_point()


## Sets each computer player's level: Roc's partner and the opponents.
func set_skills(partner: AISkill, opponents: AISkill) -> void:
	for i in 4:
		var s: AISkill = partner if i < 2 else opponents
		skills[i] = s if ais[i] != null else null
		if ais[i] != null and s != null:
			ais[i].apply_skill(s)
			players[i].jump_scale = s.jump_scale


func player(team: int, slot: int) -> PlayerBody:
	return players[team * 2 + slot]


func mate_of(p: PlayerBody) -> PlayerBody:
	return players[p.team * 2 + (1 - p.slot)]


func is_on_side(x: float, team: int) -> bool:
	return x < t.net_x if team == 0 else x > t.net_x


func baseline(team: int) -> float:
	return t.court_left if team == 0 else t.court_right


## Ticks since the current path was computed: path[path_now()] is the ball now.
func path_now() -> int:
	return tick - path_tick


# ---------------------------------------------------------------- flow

func setup_point() -> void:
	rules.start_rally()
	server = player(rules.serving_team, rules.current_server_slot())
	for team in 2:
		var dir := 1.0 if team == 0 else -1.0
		var serving := team == rules.serving_team
		for slot in 2:
			var p := player(team, slot)
			var px: float
			if serving:
				px = baseline(team) - dir * 12.0 if p == server else t.net_x - dir * 28.0
			else:
				var deep := p.is_human or (not mate_of(p).is_human and slot == 0)
				px = t.net_x - dir * (88.0 if deep else 38.0)
			p.place(px)
	ball.held = true
	ball.resting = false
	ball.vel = Vector2.ZERO
	ball.spin = 0.0
	_hold_ball()
	path.clear()
	path_land_index = -1
	touched_net_since_contact = false
	rally_contacts = 0
	state = State.SERVE
	state_time = 0.0
	serve_waiting.emit(server)


func step(dt: float = DT) -> void:
	tick += 1
	state_time += dt
	match state:
		State.SERVE:
			_step_serve(dt)
		State.RALLY:
			_step_rally(dt)
		State.POINT, State.OVER:
			_step_after_point(dt)


func _step_serve(dt: float) -> void:
	_think_ais(dt)
	var want := PlayerBody.Swing.NONE
	if server.is_human:
		if server.in_z:
			want = PlayerBody.Swing.Z
		elif server.in_x:
			want = PlayerBody.Swing.X
		server.in_z = false
		server.in_x = false
		server.in_jump = false
	elif state_time >= t.ai_serve_delay:
		var sk: AISkill = skills[server.team * 2 + server.slot]
		var power_chance := sk.power_serve_chance if sk else 0.2
		want = PlayerBody.Swing.X if rng.randf() < power_chance else PlayerBody.Swing.Z
	for p in players:
		if p == server:
			# The server stays behind the baseline.
			if p.team == 0:
				p.step(dt, -INF, t.court_left - 4.0)
			else:
				p.step(dt, t.court_right + 4.0, INF)
		else:
			p.step(dt)
	_hold_ball()
	if want != PlayerBody.Swing.NONE:
		serve(want == PlayerBody.Swing.X)


func _hold_ball() -> void:
	ball.pos = Vector2(server.x + server.facing * 5.0, server.h + 26.0)


## Serve now. Safe serve: a high, accurate lob. Power serve: fast and flat, with more error,
## so it can find the net or go long.
func serve(power: bool) -> void:
	last_serve_power = power
	var dir := float(server.facing)
	var far := t.court_right if server.team == 0 else t.court_left
	var depth := t.power_serve_depth if power else t.safe_serve_depth
	var err := t.power_serve_error if power else t.safe_serve_error
	var tx := t.net_x + (far - t.net_x) * depth + rng.randf_range(-err, err)
	ball.pos = Vector2(server.x + dir * 4.0, server.h + 52.0)
	var target := Vector2(tx, t.ball_radius)
	var v: Vector2
	if power:
		var time := _fastest_clearing_time(ball.pos, target, t.power_serve_time / PlayerBody.attr_scale(server.profile.potencia, t.attr_power))
		time *= rng.randf_range(0.9, 1.05)
		v = BallBody.velocity_for_time(t, ball.pos, target, time)
	else:
		v = BallBody.velocity_for_apex(t, ball.pos, target, t.safe_serve_apex + rng.randf_range(-8.0, 8.0))
	ball.held = false
	ball.vel = v
	ball.spin = dir * (7.0 if power else 2.0)
	rules.on_serve(server)
	server.end_swing_with_contact("serve")
	rally_contacts = 1
	flight_time = 0.0
	state = State.RALLY
	state_time = 0.0
	touched_net_since_contact = false
	_recompute_path()
	contact_made.emit(server, "serve", 1.0)


func _step_rally(dt: float) -> void:
	_think_ais(dt)
	for p in players:
		if p.in_z and _dive_wanted(p):
			p.start_dive(int(signf(ball.pos.x - p.x)))
		p.step(dt)
	for p in players:
		if p.net_bump >= t.net_touch_speed:
			rules.on_net_touch(p)
			return
	var ev := ball.step(dt)
	if ev & (BallBody.EV_NET | BallBody.EV_TAPE):
		touched_net_since_contact = true
		_recompute_path()
		ball_event.emit("tape" if ev & BallBody.EV_TAPE else "net")
	if ev & BallBody.EV_GROUND:
		land_x = ball.pos.x
		ball_event.emit("sand")
		rules.on_ball_landed(land_x)
		return
	if _check_block():
		return
	_check_contacts()
	flight_time += dt
	if flight_time > MAX_FLIGHT_TIME:
		# Safety net only; the tests check this never happens.
		push_warning("Ball flight timed out")
		land_x = ball.pos.x
		rules.on_ball_landed(land_x)


func _step_after_point(dt: float) -> void:
	for i in 4:
		if ais[i] != null:
			players[i].clear_intents()
	for p in players:
		p.in_z = false
		p.in_x = false
		p.step(dt)
	ball.step(dt)
	if state == State.POINT and state_time >= t.point_pause:
		var w := rules.match_winner()
		if w >= 0:
			winner = w
			state = State.OVER
			state_time = 0.0
			match_over.emit(w)
		else:
			setup_point()


func _think_ais(dt: float) -> void:
	for i in 4:
		if ais[i] != null:
			ais[i].think(dt)


func _on_point(team: int, reason: String) -> void:
	state = State.POINT
	state_time = 0.0
	point_awarded.emit(team, reason, land_x)


# ---------------------------------------------------------------- contacts

## Z on a low ball just out of reach throws a dive towards it.
func _dive_wanted(p: PlayerBody) -> bool:
	if not p.on_ground or p.is_diving() or p.recovery > 0.0 or p.swing != PlayerBody.Swing.NONE:
		return false
	if not is_on_side(ball.pos.x, p.team) or ball.vel.y > 0.0:
		return false
	var rel := ball.pos.y - p.h
	if rel > t.dive_max_height + 18.0 or p.ball_in_reach(ball.pos):
		return false
	var dist := absf(ball.pos.x - p.x)
	return dist > t.reach_x - 4.0 and dist <= t.reach_x + t.dive_reach_x


## Hands up at the net: a ball from the other side that comes into a blocker's hands rebounds.
## A ball into the fingertips deflects up on the blocker's side (soft block, playable);
## into the hands it goes straight back down on the attacker's side. A block counts as a touch.
func _check_block() -> bool:
	if rules.possession_team < 0 or rules.serve_in_flight:
		return false
	for p in players:
		if p.team == rules.possession_team or not p.is_blocking() or p.ignore_ball > 0.0:
			continue
		var dir := float(p.facing)
		var coming := ball.vel.x * dir < 0.0
		var top := p.h + p.body_height() + t.block_reach
		var bottom := maxf(t.net_height, top - t.block_span)
		var over := (ball.pos.x - t.net_x) * dir          # >0: over the attacker's side
		if not coming or over < -t.block_depth - t.ball_radius or over > t.ball_radius + 2.0:
			continue
		if ball.pos.y < bottom - t.ball_radius or ball.pos.y > top + t.ball_radius:
			continue
		var speed := ball.vel.length()
		if ball.pos.y > top - 4.0:
			# Fingertips: up and onto my side, slowed.
			ball.vel = Vector2(ball.vel.x * 0.35, absf(ball.vel.y) * 0.3 + 80.0)
		else:
			# Stuff: back and down onto their side.
			ball.vel = Vector2(-ball.vel.x * t.block_restitution, -speed * t.block_down * rng.randf_range(0.6, 1.0))
			ball.pos.x = t.net_x + dir * (t.ball_radius + 1.0)
		ball.spin = -ball.spin * 0.5
		rules.on_touch(p, true)
		p.ignore_ball = 0.2
		_only_hitter_ignores(p)
		rally_contacts += 1
		flight_time = 0.0
		touched_net_since_contact = false
		_recompute_path()
		contact_made.emit(p, "block", 1.0)
		return true
	return false


## A live swing meets the ball at its best moment: when the quality stops improving,
## or when the swing is about to run out, or the ball is about to leave the zone.
func _check_contacts() -> void:
	var best: PlayerBody = null
	var best_cq := Vector3(-1.0, 0.0, 0.0)
	var next_pos := ball.pos + ball.vel * DT
	for p in players:
		if p.swing == PlayerBody.Swing.NONE or p.ignore_ball > 0.0:
			continue
		if not p.ball_in_reach(ball.pos):
			continue
		var cq := p.contact_quality(ball.pos, p.swing)
		var cq_next := p.contact_quality(next_pos, p.swing)
		var ready := cq_next.x <= cq.x or p.swing_left <= DT or not p.ball_in_reach(next_pos)
		if ready and cq.x > best_cq.x:
			best = p
			best_cq = cq
	if best != null:
		_apply_contact(best, best_cq)
		return
	for p in players:
		if p.ignore_ball > 0.0:
			continue
		if p.swing != PlayerBody.Swing.NONE and p.ball_in_reach(ball.pos):
			continue    # playing it: waiting for the best moment
		# Players keep out of their own team's passes and sets: only a ball from the other side
		# can hit someone by accident. (With faults on, own-team bounces turned into silly doubles
		# and four-touch calls; a deliberate Z or X can still play any ball.)
		if rules.possession_team == p.team:
			continue
		if p.body_hit(ball.pos, t.ball_radius):
			_body_bounce(p)
			return


## A deliberate contact: work out the target, add error from contact quality,
## then solve the impulse and let physics fly the ball.
## The short guard after a touch only stops a player playing his own ball twice in a row. Once anyone
## else touches the ball, the guard is off: a ball sent straight back at a player who just played it
## hits him (Castro's bug, 22 Dec: it used to pass through and land out against the hitter).
func _only_hitter_ignores(hitter: PlayerBody) -> void:
	for q in players:
		if q != hitter:
			q.ignore_ball = 0.0


func _apply_contact(p: PlayerBody, cq: Vector3) -> void:
	_only_hitter_ignores(p)
	# Fast incoming balls are harder to control.
	var fast := clampf((absf(ball.vel.x) - t.fast_ball_threshold) / t.fast_ball_range, 0.0, 1.0)
	cq.x *= 1.0 - t.fast_ball_penalty * fast
	cq.x *= 1.0 - t.run_penalty * clampf(absf(p.vx) / t.run_speed, 0.0, 1.0)
	if p.is_diving():
		cq.x *= t.dive_quality
	if p.swing == PlayerBody.Swing.Z:
		# Defensa: good defenders control the ball better (the miss shrinks or grows).
		var df := clampf(1.0 - float(p.profile.defensa - 5) * t.attr_defence, 0.5, 1.5)
		cq.x = 1.0 - (1.0 - cq.x) * df
	_last_fast = fast
	var dir := float(p.facing)
	var idx := rules.touch_index_for(p)
	var far := t.court_right if p.team == 0 else t.court_left
	var opp_len := absf(far - t.net_x)
	var shot: String
	var v: Vector2
	if p.swing == PlayerBody.Swing.Z:
		var target: Vector2
		var apex: float
		if idx == 0:
			shot = "pass"
			var tx := t.net_x - dir * t.pass_target_from_net
			if (tx - p.x) * dir < 14.0:
				tx = p.x + dir * 14.0   # already at the net: pass up in front, never back over your head
			target = Vector2(tx, t.pass_target_height)
			apex = t.pass_apex
		elif idx == 1:
			shot = "set"
			target = Vector2(t.net_x - dir * t.set_target_from_net, t.set_target_height)
			apex = t.set_apex
		else:
			shot = "return"
			target = Vector2(t.net_x + dir * opp_len * t.return_depth, t.ball_radius)
			apex = t.return_apex
		var e := contact_error(cq)
		var travel := signf(target.x - ball.pos.x)
		if travel == 0.0:
			travel = dir
		target.x += travel * e.x
		if idx < 2:
			# A botched pass or set goes tight or wide, but stays on our side.
			var own_back := baseline(p.team) - dir * 20.0
			target.x = clampf(target.x, minf(own_back, t.net_x - dir * 6.0), maxf(own_back, t.net_x - dir * 6.0))
		apex *= 1.0 + e.y
		v = BallBody.velocity_for_apex(t, ball.pos, target, apex)
		ball.spin = -dir * 3.0
	else:
		shot = "smash"
		v = _smash_velocity(p, cq)
		ball.spin = dir * 18.0
	ball.vel = v.limit_length(t.max_ball_speed)
	rules.on_touch(p)
	p.end_swing_with_contact(shot)
	rally_contacts += 1
	flight_time = 0.0
	touched_net_since_contact = false
	_recompute_path()
	contact_made.emit(p, shot, cq.x)


## Error from a contact: Vector2(distance along the shot in px, apex fraction).
## Mostly follows where the ball was hit, so it can be learned: early (ball high) goes long and high,
## late goes short and low; ball too far in front goes short, too far behind goes long.
func contact_error(cq: Vector3) -> Vector2:
	var miss := pow(1.0 - cq.x, t.error_curve)
	var det := clampf(cq.z - cq.y, -1.5, 1.5)
	# When the quality was lost to ball speed rather than position, the miss goes anywhere.
	var rnd := lerpf(t.random_error, 1.0, _last_fast)
	_last_fast = 0.0
	var dist := (det * (1.0 - rnd) + rng.randf_range(-1.0, 1.0) * rnd) * miss * t.max_target_error
	var apex := (clampf(cq.z, -1.5, 1.5) * (1.0 - rnd) + rng.randf_range(-1.0, 1.0) * rnd) * miss * t.max_apex_error
	apex -= miss * t.apex_loss
	return Vector2(dist, apex)


## Smash: a fast shot into open court, away from the defenders, that still clears the net from here.
## Low or deep contacts can't find a sharp, fast line and may hit the net or fly long: that's the skill.
func _smash_velocity(p: PlayerBody, cq: Vector3) -> Vector2:
	var dir := float(p.facing)
	var far := t.court_right if p.team == 0 else t.court_left
	var opp_len := absf(far - t.net_x)
	var p0 := ball.pos
	var before_net := (t.net_x - p0.x) * dir > 0.0
	var defenders := [player(1 - p.team, 0), player(1 - p.team, 1)]
	var chosen := Vector2.ZERO      # (target x, time)
	var best_score := -INF
	for tm in [1.0, 1.2, 1.45, 1.75]:
		for fr in [0.3, 0.45, 0.6, 0.75, 0.9]:
			var tx: float = t.net_x + dir * opp_len * fr
			var time: float = t.smash_time * tm
			var v := BallBody.velocity_for_time(t, p0, Vector2(tx, t.ball_radius), time)
			var clear := INF
			if before_net:
				clear = BallBody.height_at_x(t, p0, v, t.net_x) - (t.net_height + t.ball_radius)
			var score: float
			if clear >= t.net_clearance:
				score = minf(_dig_margin(p0, v, time, defenders), 40.0) - (tm - 1.0) * 60.0
				# Hit over or past a block that's up (or will be when the ball gets there).
				var tc := BallBody.time_for_x(t, p0, v, t.net_x) if before_net else -1.0
				if tc > 0.0:
					var cross := BallBody.height_at_x(t, p0, v, t.net_x)
					for d in defenders:
						if d.on_ground or absf(d.x - t.net_x) > t.block_range + 4.0:
							continue
						var dh: float = maxf(d.h + d.vh * tc - 0.5 * t.player_gravity * tc * tc, 0.0)
						var top: float = dh + d.body_height() + t.block_reach
						if cross <= top + t.ball_radius and cross >= maxf(t.net_height, top - t.block_span) - t.ball_radius:
							score -= 60.0
				# Less skilled hitters guess at the open court.
				var sk: AISkill = skills[p.team * 2 + p.slot]
				if sk != null and sk.shot_choice < 1.0:
					score += rng.randf_range(-1.0, 1.0) * (1.0 - sk.shot_choice) * 80.0
			else:
				score = -1000.0 + clear
			if score > best_score:
				best_score = score
				chosen = Vector2(tx, time)
	var e := contact_error(cq)
	var target := Vector2(chosen.x + dir * e.x, t.ball_radius)
	var time2: float = chosen.y * (1.0 + (e.y + pow(1.0 - cq.x, t.error_curve) * t.apex_loss) * 0.6)
	# Potència: a stronger hitter gets the same line in less time (faster ball), if it still clears.
	var faster := time2 / PlayerBody.attr_scale(p.profile.potencia, t.attr_power)
	if not before_net or BallBody.height_at_x(t, p0, BallBody.velocity_for_time(t, p0, target, faster), t.net_x) >= t.net_height + t.ball_radius + 1.0:
		time2 = faster
	return BallBody.velocity_for_time(t, p0, target, maxf(time2, 0.15))


## How badly the defenders would miss this shot, in pixels (negative: someone can dig it).
## Assumes a defender needs ai_reaction_time to react, then runs at full speed, and can play
## the ball anywhere in reach. Used to aim attacks into open court.
func _dig_margin(p0: Vector2, v: Vector2, flight: float, defenders: Array) -> float:
	var margin := INF
	var n := 16
	for i in range(1, n + 1):
		var tt := flight * float(i) / n
		var h := BallBody.height_at_time(t, p0, v, tt)
		var bx := BallBody.x_at_time(t, p0, v, tt)
		for d in defenders:
			if h > d.reach_top():
				continue
			var m: float
			if tt < t.ai_reaction_time:
				# Too soon to react: only a ball straight into the body counts against the shot.
				m = absf(bx - d.x) - (t.body_half_width + t.ball_radius + 4.0) if h < d.body_height() + t.ball_radius + 4.0 else INF
			else:
				var run: float = (tt - t.ai_reaction_time) * d.run_speed() * 0.8
				m = absf(bx - d.x) - t.reach_x - run
			margin = minf(margin, m)
	return margin


func _fastest_clearing_time(p0: Vector2, target: Vector2, t_min: float) -> float:
	var time := t_min
	while time < 3.0:
		var v := BallBody.velocity_for_time(t, p0, target, time)
		if BallBody.height_at_x(t, p0, v, t.net_x) >= t.net_height + t.ball_radius + t.net_clearance:
			return time
		time += 0.03
	return time


## The ball hit a player who wasn't playing it. It bounces off and counts as a touch.
func _body_bounce(p: PlayerBody) -> void:
	var centre := Vector2(p.x, p.h + p.body_height() * 0.6)
	var n := (ball.pos - centre).normalized()
	if n == Vector2.ZERO:
		n = Vector2.UP
	var vn := ball.vel.dot(n)
	if vn < 0.0:
		ball.vel -= (1.0 + t.body_restitution) * vn * n
	ball.vel *= 0.6
	# A body is not a good passing surface: the ball glances off sideways, away from the player.
	var side := signf(ball.pos.x - p.x)
	if side == 0.0:
		side = 1.0 if rng.randf() < 0.5 else -1.0
	ball.vel.x += side * rng.randf_range(0.5, 1.0) * t.body_scatter
	ball.pos += n * 2.0
	rules.on_touch(p, false, true)
	p.ignore_ball = 0.5
	_only_hitter_ignores(p)
	rally_contacts += 1
	flight_time = 0.0
	touched_net_since_contact = false
	_recompute_path()
	contact_made.emit(p, "body", 0.0)


func _recompute_path() -> void:
	path.clear()
	path_tick = tick
	path_land_index = -1
	var b := ball.clone()
	path.append(b.pos)
	for i in 420:
		var ev := b.step(DT)
		path.append(b.pos)
		if ev & BallBody.EV_GROUND:
			path_land_index = path.size() - 1
			break
