class_name VolleyballRules
extends RefCounted
## Scoring and serve order. Pure logic, no physics.
## Phase 1: points from where the ball lands (in or out), rally scoring, rally winner serves,
## serve rotation within a team, first to points_to_win by two.
## Phase 2 adds the faults (four touches, double contact, net touch, serve fault).

signal point_scored(team: int, reason: String)

const REASON_IN := "in"     ## landed in the opponents' court
const REASON_OUT := "out"   ## landed out
const REASON_DOUBLE := "dobles"           ## same player twice in a row (a block doesn't count)
const REASON_FOUR := "quatre_tocs"        ## a fourth touch by one team
const REASON_NET_TOUCH := "toc_xarxa"     ## a player ran or jumped into the net during the rally
const REASON_SERVE := "falta_servei"      ## the serve didn't land in the receivers' court, or a teammate touched it

var t: Tuning
var score: Array[int] = [0, 0]
var serving_team := 0
## Slot of the player who served last for each team; -1 means the team has not served yet.
var server_slot: Array[int] = [-1, -1]
var possession_team := -1   ## team that touched the ball last
var touches := 0            ## touches by the team in possession since it got the ball
var last_toucher: PlayerBody = null
var last_was_block := false  ## beach rule: a block counts as a touch, but the blocker may play the next ball
var last_was_body := false   ## the last touch was the ball bouncing off someone who wasn't playing it
var serve_in_flight := false ## from the serve until the receivers touch it
var rally_over := false


func _init(tuning: Tuning, first_serving_team: int = 0) -> void:
	t = tuning
	serving_team = first_serving_team
	server_slot[first_serving_team] = 0


func current_server_slot() -> int:
	return server_slot[serving_team]


func start_rally() -> void:
	possession_team = -1
	touches = 0
	last_toucher = null
	last_was_block = false
	last_was_body = false
	serve_in_flight = false
	rally_over = false


## The serve is not one of the receiving team's three touches.
func on_serve(server: PlayerBody) -> void:
	possession_team = server.team
	touches = 0
	last_toucher = server
	last_was_block = false
	last_was_body = false
	serve_in_flight = true


## Records a touch and calls any fault it makes. Returns the fault reason, or "" if it was legal.
## A ball that bounces off a player and is then played by the same player is one action
## (beach rules allow consecutive contacts in one action on the team's first touch); it counts once.
func on_touch(p: PlayerBody, is_block: bool = false, is_body: bool = false) -> String:
	var fault := ""
	if serve_in_flight and p.team == possession_team:
		fault = REASON_SERVE      # the server's own team touched the serve
	elif p.team != possession_team:
		possession_team = p.team
		touches = 1
	elif p == last_toucher and last_was_body:
		pass   # same action: no double, no extra touch
	else:
		if p == last_toucher and not last_was_block:
			fault = REASON_DOUBLE
		touches += 1
		if touches > 3:
			fault = REASON_FOUR
	serve_in_flight = false
	last_toucher = p
	last_was_block = is_block
	last_was_body = is_body
	if fault != "":
		award(1 - p.team, fault)
	return fault


func on_net_touch(p: PlayerBody) -> void:
	award(1 - p.team, REASON_NET_TOUCH)


## Touches this team has already made before p plays the ball (0, 1 or 2).
func touch_index_for(p: PlayerBody) -> int:
	return touches if possession_team == p.team else 0


func is_in(x: float) -> bool:
	# A ball touching the line is in.
	return x >= t.court_left - t.ball_radius and x <= t.court_right + t.ball_radius


func on_ball_landed(x: float) -> void:
	if rally_over:
		return
	var side := 0 if x < t.net_x else 1
	if serve_in_flight:
		# Untouched serve: an ace if it lands in the receivers' court, otherwise a serve fault.
		var server_team := possession_team
		if is_in(x) and side != server_team:
			award(server_team, REASON_IN)
		else:
			award(1 - server_team, REASON_SERVE)
		return
	if is_in(x):
		award(1 - side, REASON_IN)
	else:
		var last := possession_team if possession_team >= 0 else serving_team
		award(1 - last, REASON_OUT)


func award(team: int, reason: String) -> void:
	if rally_over:
		return
	rally_over = true
	score[team] += 1
	if team != serving_team:
		# Side-out: the team wins back the serve and its other player serves.
		serving_team = team
		server_slot[team] = (server_slot[team] + 1) % 2
	point_scored.emit(team, reason)


## Winning team, or -1 while the match is still going. First to points_to_win, win by two, no cap.
func match_winner() -> int:
	for team in 2:
		if score[team] >= t.points_to_win and score[team] - score[1 - team] >= 2:
			return team
	return -1
