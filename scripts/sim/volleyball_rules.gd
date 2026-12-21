class_name VolleyballRules
extends RefCounted
## Scoring and serve order. Pure logic, no physics.
## Phase 1: points from where the ball lands (in or out), rally scoring, rally winner serves,
## serve rotation within a team, first to points_to_win by two.
## Phase 2 adds the faults (four touches, double contact, net touch, serve fault).

signal point_scored(team: int, reason: String)

const REASON_IN := "in"     ## landed in the opponents' court
const REASON_OUT := "out"   ## landed out

var t: Tuning
var score: Array[int] = [0, 0]
var serving_team := 0
## Slot of the player who served last for each team; -1 means the team has not served yet.
var server_slot: Array[int] = [-1, -1]
var possession_team := -1   ## team that touched the ball last
var touches := 0            ## touches by the team in possession since it got the ball
var last_toucher: PlayerBody = null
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
	rally_over = false


## The serve is not one of the receiving team's three touches.
func on_serve(server: PlayerBody) -> void:
	possession_team = server.team
	touches = 0
	last_toucher = server


func on_touch(p: PlayerBody) -> void:
	if p.team != possession_team:
		possession_team = p.team
		touches = 1
	else:
		touches += 1
	last_toucher = p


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
