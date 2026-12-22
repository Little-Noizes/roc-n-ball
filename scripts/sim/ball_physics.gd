class_name BallBody
extends RefCounted
## The volleyball. Pure simulation, no drawing.
## pos.x is the screen x in pixels; pos.y is the height of the ball centre above the sand (up is positive).
## Motion is gravity plus a little linear drag, integrated exactly, so the shot solver below can
## aim a contact at a target point and the prediction matches the flight to the pixel.

const EV_NET := 1
const EV_TAPE := 2
const EV_GROUND := 4

var t: Tuning
var pos := Vector2.ZERO
var vel := Vector2.ZERO
var angle := 0.0
var spin := 0.0          ## rad/s, visual only
var held := false        ## true while the server holds it
var resting := false     ## stopped on the sand


func _init(tuning: Tuning) -> void:
	t = tuning


func clone() -> BallBody:
	var b := BallBody.new(t)
	b.pos = pos
	b.vel = vel
	b.angle = angle
	b.spin = spin
	b.held = held
	b.resting = resting
	return b


## Advance the ball by dt. Returns a bitmask of EV_* events that happened during the step.
func step(dt: float) -> int:
	if held or resting:
		return 0
	var events := 0
	# Sub-step fast balls so they cannot tunnel through the net tape.
	var travel := vel.length() * dt
	var n := clampi(int(ceil(travel / (t.ball_radius * 0.5))), 1, 8)
	var h := dt / n
	for i in n:
		var prev := pos
		_integrate(h)
		events |= _collide_net(prev)
		if pos.y <= t.ball_radius:
			events |= _hit_sand()
			break
	angle = wrapf(angle + spin * dt, -PI, PI)
	return events


func _integrate(dt: float) -> void:
	var k := t.air_drag
	var g := t.gravity
	if k > 0.0001:
		var e := exp(-k * dt)
		var f := (1.0 - e) / k
		var gk := g / k
		pos.x += vel.x * f
		vel.x *= e
		pos.y += (vel.y + gk) * f - gk * dt
		vel.y = (vel.y + gk) * e - gk
	else:
		pos.x += vel.x * dt
		pos.y += vel.y * dt - 0.5 * g * dt * dt
		vel.y -= g * dt


## The net is a solid vertical wall at net_x from the sand up to net_height, topped by the tape.
func _collide_net(prev: Vector2) -> int:
	var r := t.ball_radius
	var nx := t.net_x
	var top := t.net_height
	# Tape: the top edge of the net, treated as a point.
	var tape := Vector2(nx, top)
	var d := pos - tape
	if pos.y >= top and d.length() < r:
		var normal := d.normalized() if d.length() > 0.001 else Vector2.UP
		pos = tape + normal * r
		var vn := vel.dot(normal)
		if vn < 0.0:
			vel -= (1.0 + t.tape_restitution) * vn * normal
			vel *= 0.85
		# Never let the ball balance on the tape.
		if absf(vel.x) < 8.0:
			vel.x = 8.0 if pos.x >= nx else -8.0
		return EV_TAPE
	# Mesh: below the tape the net is a wall.
	var crossed := (prev.x - nx) * (pos.x - nx) < 0.0
	if crossed:
		var s := (nx - prev.x) / (pos.x - prev.x)
		crossed = lerpf(prev.y, pos.y, s) < top
	var touching := absf(pos.x - nx) < r and pos.y < top
	if crossed or touching:
		var side := signf(prev.x - nx)
		if side == 0.0:
			side = -signf(vel.x) if vel.x != 0.0 else 1.0
		pos.x = nx + side * r
		if signf(vel.x) != side:
			vel.x = -vel.x * t.net_restitution
		vel.y *= 0.7
		spin *= 0.3
		return EV_NET
	return 0


func _hit_sand() -> int:
	pos.y = t.ball_radius
	if vel.y < 0.0:
		vel.y = -vel.y * t.sand_restitution
	vel.x *= 0.55
	spin *= 0.5
	if vel.y < 25.0:
		vel = Vector2.ZERO
		spin = 0.0
		resting = true
	return EV_GROUND


# ---------------------------------------------------------------- aiming

## Velocity that carries the ball from p0 to p1 in exactly time T under this physics.
static func velocity_for_time(tn: Tuning, p0: Vector2, p1: Vector2, time: float) -> Vector2:
	var d := p1 - p0
	var k := tn.air_drag
	var g := tn.gravity
	if k < 0.0001:
		return Vector2(d.x / time, (d.y + 0.5 * g * time * time) / time)
	var f := (1.0 - exp(-k * time)) / k
	var gk := g / k
	return Vector2(d.x / f, (d.y + gk * time) / f - gk)


## Highest point of a flight that starts at height y0 with velocity v.
static func apex_height(tn: Tuning, y0: float, v: Vector2) -> float:
	if v.y <= 0.0:
		return y0
	var k := tn.air_drag
	var g := tn.gravity
	if k < 0.0001:
		return y0 + v.y * v.y / (2.0 * g)
	return y0 + v.y / k - (g / (k * k)) * log(1.0 + k * v.y / g)


## Velocity that carries the ball from p0 to p1 with its apex at the given height,
## coming down onto the target (never still rising when it gets there).
static func velocity_for_apex(tn: Tuning, p0: Vector2, p1: Vector2, apex: float) -> Vector2:
	return velocity_for_time(tn, p0, p1, time_for_apex(tn, p0, p1, apex))


## Flight time for that aim.
static func time_for_apex(tn: Tuning, p0: Vector2, p1: Vector2, apex: float) -> float:
	apex = maxf(apex, maxf(p0.y, p1.y) + 2.0)
	# Shortest flight that is already falling when it reaches p1. Above it, apex rises with time.
	var lo := 0.02
	var hi := 8.0
	for i in 40:
		var mid := 0.5 * (lo + hi)
		if apex_time(tn, velocity_for_time(tn, p0, p1, mid)) > mid:
			lo = mid
		else:
			hi = mid
	lo = hi
	hi = 8.0
	for i in 40:
		var mid := 0.5 * (lo + hi)
		if apex_height(tn, p0.y, velocity_for_time(tn, p0, p1, mid)) < apex:
			lo = mid
		else:
			hi = mid
	return 0.5 * (lo + hi)


## Time from launch to the top of the flight.
static func apex_time(tn: Tuning, v: Vector2) -> float:
	if v.y <= 0.0:
		return 0.0
	var k := tn.air_drag
	if k < 0.0001:
		return v.y / tn.gravity
	return log(1.0 + k * v.y / tn.gravity) / k


## Height at time `time` after leaving p0 with velocity v (no collisions).
static func height_at_time(tn: Tuning, p0: Vector2, v: Vector2, time: float) -> float:
	var k := tn.air_drag
	var g := tn.gravity
	if k < 0.0001:
		return p0.y + v.y * time - 0.5 * g * time * time
	var gk := g / k
	return p0.y + (v.y + gk) * (1.0 - exp(-k * time)) / k - gk * time


static func x_at_time(tn: Tuning, p0: Vector2, v: Vector2, time: float) -> float:
	var k := tn.air_drag
	if k < 0.0001:
		return p0.x + v.x * time
	return p0.x + v.x * (1.0 - exp(-k * time)) / k


## Screen x where the falling ball passes height h (after its apex), or NAN if it never does.
static func x_when_falling_to(tn: Tuning, p0: Vector2, v: Vector2, h: float) -> float:
	var t_lo := 0.0
	if v.y > 0.0:
		var k := tn.air_drag
		t_lo = log(1.0 + k * v.y / tn.gravity) / k if k > 0.0001 else v.y / tn.gravity
	if height_at_time(tn, p0, v, t_lo) < h:
		return NAN
	var t_hi := t_lo + 0.05
	while height_at_time(tn, p0, v, t_hi) > h:
		t_hi += 0.25
		if t_hi > 10.0:
			return NAN
	for i in 30:
		var mid := 0.5 * (t_lo + t_hi)
		if height_at_time(tn, p0, v, mid) > h:
			t_lo = mid
		else:
			t_hi = mid
	return x_at_time(tn, p0, v, 0.5 * (t_lo + t_hi))


## Height of the ball when it reaches screen x, or -INF if it never gets there.
static func height_at_x(tn: Tuning, p0: Vector2, v: Vector2, x: float) -> float:
	var dx := x - p0.x
	if v.x == 0.0 or signf(dx) != signf(v.x):
		return -INF
	var k := tn.air_drag
	var g := tn.gravity
	var time: float
	if k < 0.0001:
		time = dx / v.x
		return p0.y + v.y * time - 0.5 * g * time * time
	var arg := 1.0 - k * dx / v.x
	if arg <= 0.0:
		return -INF
	time = -log(arg) / k
	var gk := g / k
	return p0.y + (v.y + gk) * (1.0 - exp(-k * time)) / k - gk * time


## Time for the ball to reach screen x, or -1 if it never gets there.
static func time_for_x(tn: Tuning, p0: Vector2, v: Vector2, x: float) -> float:
	var dx := x - p0.x
	if v.x == 0.0 or signf(dx) != signf(v.x):
		return -1.0
	var k := tn.air_drag
	if k < 0.0001:
		return dx / v.x
	var arg := 1.0 - k * dx / v.x
	if arg <= 0.0:
		return -1.0
	return -log(arg) / k
