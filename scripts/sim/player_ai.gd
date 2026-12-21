class_name PlayerAI
extends RefCounted
## Computer player. Drives a PlayerBody through the same intents as the keyboard:
## move, jump, Z, X. No cheating: it reads the predicted flight (which the player can read from
## the ball and its shadow), reacts after a delay and times its presses with some error.
## Phase 1 has one competent level; Phase 2 turns these numbers into Fàcil / Normal / Difícil.

var sim: MatchSim
var me: PlayerBody
var t: Tuning
var rng := RandomNumberGenerator.new()

# Skill parameters (Phase 2 moves these to data/difficulty/).
var reaction := 0.2         ## seconds before it reacts to a new flight
var press_early := 18.0     ## px: latest-to-earliest spread of its press around the sweet spot
var press_late := 3.0
var move_slack := 2.0

var read_error := 0.0       ## px added to where it thinks the ball comes down
var base_jitter := 0.0      ## px offset from its textbook defensive spot
var fall_x := NAN           ## where the ball comes down through head height on my side, if it does
var role := ""
var target_x := 0.0
var press_offset := 0.0
var plan_tick := -1         ## path_tick the current plan was made for
var jump_at := -1           ## path index at which to jump, for an attack
var _serve_setup_tick := -1


func _init(s: MatchSim, p: PlayerBody, seed_value: int) -> void:
	sim = s
	me = p
	t = s.t
	rng.seed = seed_value
	target_x = p.x
	reaction = t.ai_reaction_time


func think(_dt: float) -> void:
	me.clear_intents()
	match sim.state:
		MatchSim.State.SERVE:
			if role != "serve":
				role = "serve"
				target_x = me.x
				plan_tick = -1
		MatchSim.State.RALLY:
			var age := sim.path_now() * MatchSim.DT
			if plan_tick != sim.path_tick and age >= reaction:
				plan_tick = sim.path_tick
				_plan()
			_execute()
		_:
			role = ""
			return
	_drive()


# ---------------------------------------------------------------- planning

func _my_side(x: float) -> bool:
	return sim.is_on_side(x, me.team)


func _plan() -> void:
	var r := sim.rules
	var mate := sim.mate_of(me)
	var dir := float(me.facing)
	jump_at = -1
	press_offset = rng.randf_range(-press_late, press_early)
	base_jitter = rng.randf_range(-6.0, 6.0)
	fall_x = _fall_x()
	# Misread the flight a little, more for fast balls.
	read_error = rng.randf_range(-1.0, 1.0) * t.ai_read_error * sim.ball.vel.length() / 100.0
	var land := sim.path_land_index
	var lands_here := land >= 0 and _my_side(sim.path[land].x)

	if r.possession_team != me.team:
		# The ball comes from the other team.
		if not lands_here:
			_base()
			return
		var lx := sim.path[land].x
		if not r.is_in(lx) and absf(lx - _nearest_line(lx)) > 8.0:
			role = "leave"            # clearly out: let it drop
			_base()
			return
		var i := _intercept(t.sweet_height_z)
		var ix := sim.path[i].x
		var recv_x := ix - dir * t.sweet_forward_z
		if _i_take_it(ix, mate):
			role = "receive"
			target_x = recv_x
		else:
			# Go where the pass will come down, clear of the receiver.
			role = "to_set"
			var tx := t.net_x - dir * t.pass_target_from_net
			if (tx - recv_x) * dir < 14.0:
				tx = recv_x + dir * 14.0
			target_x = _clear_of(tx - dir * t.sweet_forward_z, recv_x, ix)
		return

	# Our ball.
	if not lands_here or r.touches == 0 or r.touches >= 3:
		_base()
		return
	var last_me := r.last_toucher == me
	if r.touches == 1:
		if last_me:
			# Wait for the set behind the setter, out of the set's path towards the net.
			role = "approach"
			var bx := sim.path[_intercept(t.sweet_height_z)].x
			var setter_x := bx - dir * t.sweet_forward_z
			var want := minf(t.net_x - dir * (t.set_target_from_net + 30.0), setter_x - dir * 22.0) if dir > 0.0 \
				else maxf(t.net_x - dir * (t.set_target_from_net + 30.0), setter_x - dir * 22.0)
			target_x = want
		else:
			role = "set"
			target_x = sim.path[_intercept(t.sweet_height_z)].x - dir * t.sweet_forward_z
		return
	# touches == 2: third contact.
	if last_me:
		role = "cover"
		target_x = t.net_x - dir * 80.0
		return
	var jump_h := t.jump_speed * t.jump_speed / (2.0 * t.player_gravity)
	var ia := _intercept(jump_h + t.sweet_height_x, 56.0)
	var t_up := int(round(t.jump_speed / t.player_gravity / MatchSim.DT))
	if ia >= 0:
		var ax := sim.path[ia].x
		var ticks_left := ia - sim.path_now()
		var run_time := absf(ax - me.x) / t.run_speed
		if ticks_left >= t_up - 4 and run_time <= ticks_left * MatchSim.DT + 0.1:
			role = "attack"
			target_x = ax - dir * t.sweet_forward_x
			jump_at = ia - t_up
			return
	role = "return"
	target_x = sim.path[_intercept(t.sweet_height_z)].x - dir * t.sweet_forward_z


## A spot near `want` that keeps out of the way of a teammate at mate_x playing a ball at ball_x.
func _clear_of(want: float, mate_x: float, ball_x: float) -> float:
	var lo := minf(mate_x, ball_x) - 14.0
	var hi := maxf(mate_x, ball_x) + 14.0
	if want <= lo or want >= hi:
		return want
	var dir := float(me.facing)
	var front := hi if dir > 0.0 else lo        # towards the net
	var back := lo if dir > 0.0 else hi
	var net_limit := t.net_x - dir * (t.player_half_width + 4.0)
	if (net_limit - front) * dir >= 0.0:
		return front
	return back


## Defensive base: one player near the net, one deep.
func _base() -> void:
	if role != "leave":
		role = "base"
	var mate := sim.mate_of(me)
	var dir := float(me.facing)
	# No blocking until Phase 2, so nobody waits right at the net: one mid-court, one deep.
	var front := t.net_x - dir * 54.0
	var back := t.net_x - dir * 100.0
	var me_front: bool
	if mate.is_human:
		me_front = absf(mate.x - front) > absf(mate.x - back)
	else:
		var dm := absf(me.x - front)
		var dt := absf(mate.x - front)
		me_front = dm < dt if absf(dm - dt) > 1.0 else me.slot == 1
	# Not to the pixel: real players never stand in exactly the same spot twice.
	target_x = (front if me_front else back) + base_jitter


## First future path index where the ball is on my side and coming down through height h.
## max_from_net limits it to balls near the net (for attacks); returns -1 if none,
## or the landing index if the ball never comes down that slowly.
func _intercept(h: float, max_from_net: float = INF) -> int:
	var start := maxi(sim.path_now(), 1)
	for i in range(start, sim.path.size()):
		var p := sim.path[i]
		if not _my_side(p.x) or absf(p.x - t.net_x) > max_from_net:
			continue
		if p.y <= h and p.y <= sim.path[i - 1].y:
			return i
	if max_from_net < INF:
		return -1
	return sim.path_land_index if sim.path_land_index >= 0 else sim.path.size() - 1


func _fall_x() -> float:
	var head := t.player_height + t.ball_radius + 4.0
	var start := maxi(sim.path_now(), 1)
	for i in range(start, sim.path.size()):
		var p := sim.path[i]
		if _my_side(p.x) and p.y <= head and p.y <= sim.path[i - 1].y:
			return p.x
	return NAN


func _nearest_line(x: float) -> float:
	return t.court_left if absf(x - t.court_left) < absf(x - t.court_right) else t.court_right


## Who takes the first touch. The human gets priority unless I'm clearly closer.
func _i_take_it(ix: float, mate: PlayerBody) -> bool:
	var dm := absf(me.x - ix)
	var dmate := absf(mate.x - ix)
	if mate.is_human:
		return dm + 14.0 < dmate
	if absf(dm - dmate) <= 1.0:
		return me.slot == 0
	return dm < dmate


func _i_give_way(mate: PlayerBody) -> bool:
	var me_playing := role in ["receive", "set", "return", "attack"]
	if me_playing:
		return false
	if mate.is_human:
		return true
	var mate_ai: PlayerAI = sim.ais[mate.team * 2 + mate.slot]
	var mate_playing := mate_ai != null and mate_ai.role in ["receive", "set", "return", "attack"]
	return mate_playing or me.slot == 1


# ---------------------------------------------------------------- acting

func _execute() -> void:
	if me.ignore_ball > 0.0:
		return
	var ball := sim.ball
	# Reflex: a ball about to hit me gets played rather than bouncing off my head or chest
	# (but not while I'm in the air for a smash).
	# It needs its reaction time like anyone else.
	var attacking := role == "attack" and not me.on_ground
	var reacted := sim.path_now() * MatchSim.DT >= reaction
	if reacted and sim.rules.last_toucher != me and me.swing == PlayerBody.Swing.NONE and not attacking and ball.vel.y < 60.0:
		var soon := ball.pos + ball.vel * (4.0 * MatchSim.DT)
		if me.ball_in_reach(ball.pos) and me.body_hit(soon, t.ball_radius):
			if sim.rules.possession_team != me.team or sim.rules.touches < 3:
				me.in_z = true
				return
	match role:
		"receive", "set", "return":
			if me.ball_in_reach(ball.pos) and ball.pos.y - me.h <= t.sweet_height_z + press_offset:
				me.in_z = true
		"attack":
			if jump_at >= 0 and sim.path_now() >= jump_at and me.on_ground:
				me.in_jump = true
				jump_at = -1
			if me.ball_in_reach(ball.pos):
				var rel := ball.pos.y - me.h
				if not me.on_ground and rel <= t.sweet_height_x + press_offset:
					me.in_x = true
				elif me.on_ground and jump_at < 0 and rel <= t.sweet_height_z + press_offset:
					me.in_z = true    # missed the jump: just get it over


func _drive() -> void:
	# Off the ball, keep out from under it.
	if not role in ["receive", "set", "return", "attack"] and not is_nan(fall_x) and absf(target_x - fall_x) < 15.0:
		var side := signf(target_x - fall_x)
		if side == 0.0:
			side = -float(me.facing)
		target_x = clampf(fall_x + side * 16.0, me.min_x(), me.max_x())
		if absf(target_x - fall_x) < 15.0:
			target_x = fall_x - side * 16.0
	# Don't park on top of a teammate. Only one of the two gives way: the one not playing the
	# ball, or, if neither is, the one in slot 1 (or the AI, next to the human).
	# Compares destinations, not current positions, so a teammate running past isn't chased.
	var mate := sim.mate_of(me)
	var mate_ai: PlayerAI = sim.ais[mate.team * 2 + mate.slot]
	var mate_target := mate_ai.target_x if mate_ai != null else mate.x
	if absf(target_x - mate_target) < 14.0 and _i_give_way(mate):
		var away := signf(target_x - mate_target)
		if away == 0.0:
			away = -float(me.facing)
		target_x = clampf(mate_target + away * 16.0, me.min_x(), me.max_x())
		if absf(target_x - mate_target) < 14.0:
			target_x = mate_target - away * 16.0
	var aim := target_x + (read_error if role in ["receive", "set", "return"] else 0.0)
	var dx := aim - me.x
	if absf(dx) <= move_slack:
		me.in_move = 0
		return
	var decel := t.ground_decel if me.on_ground else t.air_accel
	var stop_dist := me.vx * me.vx / (2.0 * decel)
	if signf(dx) == signf(me.vx) and stop_dist >= absf(dx):
		me.in_move = 0
	else:
		me.in_move = int(signf(dx))
