extends Node2D
## Preview of the match point high five: a Puiggròs match at 10-5, Roc's team just reached match point.
## xvfb-run godot --path . --write-movie /tmp/c.png --fixed-fps 20 --quit-after 40 res://tools/screens/celebrate_preview.tscn
var court: Node


func _ready() -> void:
	court = load("res://scenes/beach_court.tscn").instantiate()
	court.config = {"stage": 0, "level": 1, "partner": "teo"}
	add_child(court)
	court.paused = true
	court.sim.rules.score[0] = 10
	court.sim.rules.score[1] = 5
	court._on_point(0, VolleyballRules.REASON_IN, 120.0)


func _process(_delta: float) -> void:
	court.paused = false
	court.sim.state = MatchSim.State.POINT
