class_name PlayerBody
extends RefCounted
## One player on the sand. Pure simulation: the same code moves Roc and every AI player.
## A controller (keyboard or AI) writes the in_* intents each tick, then step() runs.

enum Swing { NONE, Z, X }

var t: Tuning
var profile: CharacterProfile
var team := 0            ## 0 = left (Roc's team), 1 = right
var slot := 0            ## 0 or 1 within the team
var is_human := false

var x := 0.0
var h := 0.0             ## feet height above the sand
var vx := 0.0
var vh := 0.0
var on_ground := true
var facing := 1          ## +1 faces right; players always face the net

# Intents, written by the controller every tick. Jump, Z and X are presses (edges).
var in_move := 0
var in_jump := false
var in_z := false
var in_x := false

var swing := Swing.NONE
var swing_left := 0.0
var swing_age := 0.0
var cooldown := 0.0
var buffered := Swing.NONE
var buffer_left := 0.0
var ignore_ball := 0.0
var recovery := 0.0
var net_bump := 0.0         ## speed at which this player ran into the net this step (0 if not)
var dive_left := 0.0        ## time left in a dive (0 when not diving)
var jump_scale := 1.0       ## from the player's AI level (Fàcil opponents jump lower); 1 for Roc
var dive_dir := 0

# For the view: the last action and how long ago it happened.
var action := ""
var action_time := 99.0


func _init(tuning: Tuning, prof: CharacterProfile, team_idx: int, slot_idx: int) -> void:
	t = tuning
	profile = prof
	team = team_idx
	slot = slot_idx
	facing = 1 if team == 0 else -1


## Jump take-off speed after the Salt attribute.
func jump_speed() -> float:
	return t.jump_speed * attr_scale(profile.salt if profile else 5, t.attr_jump) * jump_scale


## Run speed after the Velocitat attribute.
func run_speed() -> float:
	return t.run_speed * attr_scale(profile.velocitat if profile else 5, t.attr_run)


## Attribute 1..10 to a multiplier around 1.0 (5 = 1.0); per_point is the change per point.
## Extra height over the standard body, from the character (0 for most).
func extra_height() -> float:
	return float(profile.height_bonus) if profile else 0.0


func body_height() -> float:
	return t.player_height + extra_height()


## Height above the feet of the chest sweet spot (Z) and the overhead one (X); the chest rises with
## three quarters of any extra height, the hands with all of it.
func sweet_z_height() -> float:
	return t.sweet_height_z + extra_height() * 0.75


func sweet_x_height() -> float:
	return t.sweet_height_x + extra_height()


func reach_top() -> float:
	return t.reach_high + extra_height()


static func attr_scale(value: int, per_point: float) -> float:
	return 1.0 + float(value - 5) * per_point


func min_x() -> float:
	if team == 0:
		return t.world_left + t.player_half_width
	return t.net_x + t.player_half_width + 1.0


func max_x() -> float:
	if team == 0:
		return t.net_x - t.player_half_width - 1.0
	return t.world_right - t.player_half_width


func place(px: float) -> void:
	x = clampf(px, min_x(), max_x())
	dive_left = 0.0
	dive_dir = 0
	h = 0.0
	vx = 0.0
	vh = 0.0
	on_ground = true
	swing = Swing.NONE
	swing_left = 0.0
	cooldown = 0.0
	buffered = Swing.NONE
	ignore_ball = 0.0
	recovery = 0.0
	action = ""
	action_time = 99.0


func clear_intents() -> void:
	in_move = 0
	in_jump = false
	in_z = false
	in_x = false


func step(dt: float, lo_x: float = -INF, hi_x: float = INF) -> void:
	action_time += dt
	net_bump = 0.0
	ignore_ball = maxf(ignore_ball - dt, 0.0)
	recovery = maxf(recovery - dt, 0.0)

	# A dive: a burst along the sand, then a moment on the ground getting up.
	if dive_left > 0.0:
		dive_left -= dt
		vx = float(dive_dir) * t.dive_speed * clampf(dive_left / t.dive_time + 0.3, 0.0, 1.0)
		if dive_left <= 0.0:
			dive_left = 0.0
			vx = 0.0
			recovery = t.dive_recovery
	# Horizontal movement with acceleration, braking and some air control.
	var move := in_move if recovery <= 0.0 and dive_left <= 0.0 else 0
	var target_v := float(move) * run_speed()
	var accel: float
	if on_ground:
		var speeding_up := move != 0 and (vx == 0.0 or signf(target_v) == signf(vx))
		accel = t.ground_accel if speeding_up else t.ground_decel
	else:
		accel = t.air_accel
	if dive_left <= 0.0:
		vx = move_toward(vx, target_v, accel * dt)

	# Jump.
	if in_jump and on_ground and recovery <= 0.0 and dive_left <= 0.0:
		vh = jump_speed()
		vx *= t.jump_carry       # the run-up turns into height: less drift into the net
		on_ground = false
		_set_action("jump")
	if not on_ground:
		vh -= t.player_gravity * dt
		h += vh * dt
		if h <= 0.0:
			h = 0.0
			vh = 0.0
			on_ground = true
			recovery = t.land_recovery
			_set_action("land")

	x += vx * dt
	var lo := maxf(min_x(), lo_x)
	var hi := minf(max_x(), hi_x)
	# A dive slides along the sand under the net: it stops there but isn't a net touch.
	if x < lo:
		if team == 1 and lo == min_x() and dive_left <= 0.0:
			net_bump = -vx
		x = lo
		vx = maxf(vx, 0.0)
	elif x > hi:
		if team == 0 and hi == max_x() and dive_left <= 0.0:
			net_bump = vx
		x = hi
		vx = minf(vx, 0.0)

	# Swing: a press of Z or X is live for a short window; presses are buffered briefly.
	cooldown = maxf(cooldown - dt, 0.0)
	if swing != Swing.NONE:
		swing_left -= dt
		swing_age += dt
		if swing_left <= 0.0:
			swing = Swing.NONE
			cooldown = t.swing_cooldown
	if in_z or in_x:
		buffered = Swing.Z if in_z else Swing.X
		buffer_left = t.input_buffer
	if buffered != Swing.NONE:
		if swing == Swing.NONE and cooldown <= 0.0:
			start_swing(buffered)
			buffered = Swing.NONE
		else:
			buffer_left -= dt
			if buffer_left <= 0.0:
				buffered = Swing.NONE

	clear_intents()


func start_dive(direction: int) -> void:
	dive_left = t.dive_time
	dive_dir = direction
	_set_action("dive")


func is_diving() -> bool:
	return dive_left > 0.0


## Hands up at the net: in the air close enough to the net to block.
func is_blocking() -> bool:
	return not on_ground and absf(x - t.net_x) <= t.block_range


func start_swing(kind: int) -> void:
	swing = kind
	swing_left = t.swing_time_z if kind == Swing.Z else t.swing_time_x
	swing_age = 0.0
	_set_action("swing_z" if kind == Swing.Z else "swing_x")


## Called by the match when this player's swing has met the ball.
func end_swing_with_contact(shot_name: String) -> void:
	swing = Swing.NONE
	swing_left = 0.0
	cooldown = t.swing_cooldown
	ignore_ball = t.hitter_ignore_time
	_set_action(shot_name)


func _set_action(a: String) -> void:
	action = a
	action_time = 0.0


func sweet_spot(kind: int) -> Vector2:
	if dive_left > 0.0:
		return Vector2(x + dive_dir * 16.0, h + 8.0)
	if kind == Swing.X:
		return Vector2(x + facing * t.sweet_forward_x, h + sweet_x_height())
	return Vector2(x + facing * t.sweet_forward_z, h + sweet_z_height())


func ball_in_reach(ball_pos: Vector2) -> bool:
	var rel := ball_pos.y - h
	if dive_left > 0.0:
		var ahead := (ball_pos.x - x) * dive_dir
		return ahead >= -6.0 and ahead <= t.dive_reach_x and rel >= -2.0 and rel <= t.dive_max_height
	return absf(ball_pos.x - x) <= t.reach_x and rel >= t.reach_low and rel <= reach_top()


## Contact quality for a ball at ball_pos, for a Z or X contact.
## Returns Vector3(quality 0..1, forward offset, height offset); offsets are normalised and signed:
## forward > 0 means the ball is further in front of the player than ideal (towards the net),
## height > 0 means the ball is above the sweet spot (early contact).
func contact_quality(ball_pos: Vector2, kind: int) -> Vector3:
	var s := sweet_spot(kind)
	var fwd := (ball_pos.x - s.x) * facing / t.sweet_x_scale
	var up := (ball_pos.y - s.y) / t.sweet_h_scale
	var q := clampf(1.0 - sqrt(fwd * fwd + up * up), 0.0, 1.0)
	return Vector3(q, fwd, up)


## Body box for accidental ball contact (no button pressed).
func body_hit(ball_pos: Vector2, r: float) -> bool:
	var rel := ball_pos.y - h
	return absf(ball_pos.x - x) <= t.body_half_width + r and rel >= -r and rel <= body_height() + r
