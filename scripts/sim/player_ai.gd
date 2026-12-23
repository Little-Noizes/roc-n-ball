class_name PlayerAI
extends RefCounted
## Computer player. Drives a PlayerBody through the same intents as the keyboard:
## move, jump, Z, X. No cheating: it reads the predicted flight (which the player can read from
## the ball and its shadow), reacts after a delay and times its presses with some error.
## How well it plays comes from an AISkill (data/difficulty/): Fàcil, Normal, Difícil, and Teo's partner level.

var sim: MatchSim
var me: PlayerBody
var t: Tuning
var rng := RandomNumberGenerator.new()

var skill: AISkill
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
var replan_at := 0          ## tick of the next re-plan on the same flight
var jump_at := -1           ## path index at which to jump, for an attack
var _serve_setup_tick := -1
var will_block := false     ## decided once per flight: go up to block this attack?
var will_dive := false      ## decided once per flight: dive if the ball gets away?
var block_jump_at := -1     ## tick to jump for the block


func _init(s: MatchSim, p: PlayerBody, seed_value: int) -> void:
	sim = s
	me = p
	t = s.t
	rng.seed = seed_value
	target_x = p.x
	reaction = t.ai_reaction_time


func apply_skill(s: AISkill) -> void:
	skill = s
	reaction = s.reaction
	press_early = s.press_early
	press_late = s.press_late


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
				_new_flight()
				_plan()
				replan_at = sim.tick + REPLAN_TICKS
			elif plan_tick == sim.path_tick and sim.tick >= replan_at and sim.rules.possession_team != me.team:
				# Same incoming flight: look again, as a real player keeps watching (who is going for it?).
				# Our own touches stay committed (an attacker mid run-up must not change his mind).
				_plan()
				replan_at = sim.tick + REPLAN_TICKS
			_execute()
		_:
			role = ""
			return
	_drive()


# ---------------------------------------------------------------- planning

func _my_side(x: float) -> bool:
	return sim.is_on_side(x, me.team)


const REPLAN_TICKS := 6


## Random draws once per flight, so re-planning on the same flight doesn't twitch.
func _new_flight() -> void:
	press_offset = rng.randf_range(-press_late, press_early)
	base_jitter = rng.randf_range(-6.0, 6.0)
	# Misread the flight a little, more for fast balls.
	var re := skill.read_error if skill else t.ai_read_error
	read_error = rng.randf_range(-1.0, 1.0) * re * sim.ball.vel.length() / 100.0
	will_block = rng.randf() < (skill.block_chance if skill else 0.0)
	will_dive = rng.randf() < (skill.dive_chance if skill else 0.0)
	block_jump_at = -1


func _plan() -> void:
	var r := sim.rules
	var mate := sim.mate_of(me)
	var dir := float(me.facing)
	jump_at = -1
	fall_x = _fall_x()
	var land := sim.path_land_index
	var lands_here := land >= 0 and _my_side(sim.path[land].x)

	if r.possession_team != me.team:
		# The ball comes from the other team.
		if not lands_here:
			# They've set: an attack is coming. The front player goes up to block if this level does.
			if r.touches == 2 and will_block and _am_front() and land >= 0 and absf(sim.path[land].x - t.net_x) < 70.0:
				role = "block"
				target_x = t.net_x - dir * (t.player_half_width + 4.0)
				return
			_base()
			return
		var lx := sim.path[land].x
		if not r.is_in(lx) and absf(lx - _nearest_line(lx)) > 8.0:
			role = "leave"            # clearly out: let it drop
			_base()
			return
		var i := _intercept(me.sweet_z_height())
		var ix := sim.path[i].x
		var recv_x := ix - dir * t.sweet_forward_z
		if _i_take_it(i, mate):
			role = "receive"
			# Meet it at chest height if there's time; otherwise wherever it can first be played.
			if not _can_reach(me, i, 0.0):
				var e := _earliest_play(me, 0.0)
				if e >= 0:
					recv_x = sim.path[e].x - dir * t.sweet_forward_z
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
			var bx := sim.path[_intercept(me.sweet_z_height())].x
			var setter_x := bx - dir * t.sweet_forward_z
			var want := minf(t.net_x - dir * (t.set_target_from_net + 30.0), setter_x - dir * 22.0) if dir > 0.0 \
				else maxf(t.net_x - dir * (t.set_target_from_net + 30.0), setter_x - dir * 22.0)
			target_x = want
		else:
			role = "set"
			target_x = sim.path[_intercept(me.sweet_z_height())].x - dir * t.sweet_forward_z
		return
	# touches == 2: third contact.
	if last_me:
		role = "cover"
		target_x = t.net_x - dir * 80.0
		return
	var js := me.jump_speed()
	var jump_h := js * js / (2.0 * t.player_gravity)
	var ia := _intercept(jump_h + me.sweet_x_height(), 56.0)
	var t_up := int(round(js / t.player_gravity / MatchSim.DT))
	if ia >= 0:
		var ax := sim.path[ia].x
		var ticks_left := ia - sim.path_now()
		var run_time := absf(ax - me.x) / me.run_speed()
		if ticks_left >= t_up - 4 and run_time <= ticks_left * MatchSim.DT + 0.1:
			role = "attack"
			target_x = ax - dir * t.sweet_forward_x
			jump_at = ia - t_up
			return
	role = "return"
	target_x = sim.path[_intercept(me.sweet_z_height())].x - dir * t.sweet_forward_z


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


## Am I the one nearer the net (the blocker), with my partner deeper?
func _am_front() -> bool:
	var mate := sim.mate_of(me)
	return absf(me.x - t.net_x) < absf(mate.x - t.net_x) or (absf(me.x - mate.x) < 1.0 and me.slot == 0)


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
	var mate_ai: PlayerAI = sim.ais[mate.team * 2 + mate.slot]
	if mate_ai != null and mate_ai.role == "block":
		me_front = false        # partner is blocking: I cover deep
	elif mate.is_human:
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
	var head := me.body_height() + t.ball_radius + 4.0
	var start := maxi(sim.path_now(), 1)
	for i in range(start, sim.path.size()):
		var p := sim.path[i]
		if _my_side(p.x) and p.y <= head and p.y <= sim.path[i - 1].y:
			return p.x
	return NAN


func _nearest_line(x: float) -> float:
	return t.court_left if absf(x - t.court_left) < absf(x - t.court_right) else t.court_right


## Who takes the first touch: whoever can play it first. A human partner keeps priority when he
## can get there about as soon as I can, but if he isn't going to make it, I take it
## (re-checked every few ticks, so a partner who stands still doesn't leave the ball to drop).
func _i_take_it(i_chest: int, mate: PlayerBody) -> bool:
	var mine := _earliest_play(me, 0.0)
	if mine < 0:
		return false
	if mate.is_human:
		var his := _earliest_play(mate, 0.0)
		if his < 0:
			return true
		if mate.swing != PlayerBody.Swing.NONE and mate.ball_in_reach(sim.ball.pos):
			return false
		# He's under it at chest height, or running for it and will get there about as soon: his ball.
		var spot := sim.path[i_chest].x - mate.facing * t.sweet_forward_z
		# (Unless it comes past me well before it gets to him: then it's mine, first come first served.)
		if _can_reach(mate, i_chest, 0.0) and absf(mate.x - spot) < 10.0 and mine + 10 >= i_chest:
			return false
		var going := absf(mate.vx) > 30.0 and signf(mate.vx) == signf(sim.path[his].x - mate.x)
		return not (going and his <= mine + 6)
	var his_ai := _earliest_play(mate, 0.0)
	if his_ai < 0:
		return true
	if mine == his_ai:
		var dm := absf(me.x - sim.path[i_chest].x)
		var dmate := absf(mate.x - sim.path[i_chest].x)
		if absf(dm - dmate) <= 1.0:
			return me.slot == 0
		return dm < dmate
	return mine < his_ai


## Can player p be in place to play the ball at path index i, reacting after `react` seconds?
func _can_reach(p: PlayerBody, i: int, react: float) -> bool:
	if i < 0 or i >= sim.path.size():
		return false
	var bp := sim.path[i]
	var spot := bp.x - p.facing * t.sweet_forward_z
	var dist := maxf(absf(spot - p.x) - (t.reach_x - t.sweet_forward_z - 2.0), 0.0)
	var time := float(i - sim.path_now()) * MatchSim.DT - react
	return time >= 0.0 and dist <= p.run_speed() * time


## First path index from now where p could play the ball on our side (in reach, any playable height).
func _earliest_play(p: PlayerBody, react: float) -> int:
	var start := maxi(sim.path_now(), 1)
	for i in range(start, sim.path.size()):
		var bp := sim.path[i]
		if not sim.is_on_side(bp.x, p.team):
			continue
		if bp.y < t.reach_low + 2.0 or bp.y > p.reach_top() - 4.0:
			continue
		if _can_reach(p, i, react):
			return i
	return -1


func _i_give_way(mate: PlayerBody) -> bool:
	var me_playing := role in ["receive", "set", "return", "attack", "block"]
	if me_playing:
		return false
	if mate.is_human:
		return true
	var mate_ai: PlayerAI = sim.ais[mate.team * 2 + mate.slot]
	var mate_playing := mate_ai != null and mate_ai.role in ["receive", "set", "return", "attack", "block"]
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
		"block":
			if block_jump_at < 0:
				for o in [sim.player(1 - me.team, 0), sim.player(1 - me.team, 1)]:
					if not o.on_ground and absf(o.x - t.net_x) < 60.0 and o.vh > 0.0:
						var delay := skill.block_delay + rng.randf_range(-1.0, 1.0) * skill.block_timing_error
						block_jump_at = sim.tick + maxi(0, int(round(delay / MatchSim.DT)))
			elif sim.tick >= block_jump_at and me.on_ground and absf(me.x - t.net_x) <= t.block_range:
				me.in_jump = true
				block_jump_at = sim.tick + 100000
		"receive", "set", "return":
			# Dive for a low ball that's getting away.
			if will_dive and not me.ball_in_reach(ball.pos) and ball.vel.y < 0.0 and sim.is_on_side(ball.pos.x, me.team):
				var dist := absf(ball.pos.x - me.x)
				if ball.pos.y - me.h < 22.0 and dist > t.reach_x - 4.0 and dist <= t.reach_x + t.dive_reach_x - 4.0:
					me.in_z = true
					return
			if me.ball_in_reach(ball.pos):
				# A ball from the other side flying past me: play it before it's gone
				# (not a ball rising past me, which will come back down).
				var passing := role == "receive" and ball.vel.y <= 40.0 \
					and not me.ball_in_reach(ball.pos + ball.vel * (4.0 * MatchSim.DT))
				if ball.pos.y - me.h <= me.sweet_z_height() + press_offset or passing:
					me.in_z = true
		"attack":
			if jump_at >= 0 and sim.path_now() >= jump_at and me.on_ground:
				me.in_jump = true
				jump_at = -1
			if me.ball_in_reach(ball.pos):
				var rel := ball.pos.y - me.h
				if not me.on_ground and rel <= me.sweet_x_height() + press_offset:
					me.in_x = true
				elif me.on_ground and jump_at < 0 and rel <= me.sweet_z_height() + press_offset:
					me.in_z = true    # missed the jump: just get it over


func _drive() -> void:
	# Off the ball, keep out from under it.
	if not role in ["receive", "set", "return", "attack", "block"] and not is_nan(fall_x) and absf(target_x - fall_x) < 15.0:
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
	# In the air at the net: don't drift into it.
	if not me.on_ground and absf(me.x - t.net_x) < t.block_range + 8.0:
		var towards_net := signf(t.net_x - me.x)
		if signf(target_x - me.x) == towards_net:
			me.in_move = 0
			return
	var aim := target_x + (read_error if role in ["receive", "set", "return"] else 0.0)
	# Never plan to run into the net (that's a fault): stop a few pixels short of it.
	aim = clampf(aim, me.min_x() + 3.0, me.max_x() - 3.0)
	var dx := aim - me.x
	# Brake in time not to run into the net.
	var to_net := (me.max_x() - me.x) if me.team == 0 else (me.x - me.min_x())
	var v_net := me.vx * float(me.facing)
	if me.on_ground and v_net > 0.0 and v_net * v_net / (2.0 * t.ground_decel) >= to_net - 3.0:
		me.in_move = 0
		return
	if absf(dx) <= move_slack:
		me.in_move = 0
		return
	var decel := t.ground_decel if me.on_ground else t.air_accel
	var stop_dist := me.vx * me.vx / (2.0 * decel)
	if signf(dx) == signf(me.vx) and stop_dist >= absf(dx):
		me.in_move = 0
	else:
		me.in_move = int(signf(dx))
