extends Node2D
## Preview only: a tournament-mode match (no developer keys). Flags after "--":
## --stage=N (0-4) --level=N --partner=ID, plus the match screen's own --demo, --seed=N, --short.

func _ready() -> void:
	var court: Node = load("res://scenes/beach_court.tscn").instantiate()
	var cfg := {"stage": 0, "level": 0, "partner": "teo"}
	for a in OS.get_cmdline_user_args():
		var v := a.get_slice("=", 1)
		if a.begins_with("--stage="): cfg["stage"] = int(v)
		elif a.begins_with("--level="): cfg["level"] = int(v)
		elif a.begins_with("--partner="): cfg["partner"] = v
	court.config = cfg
	add_child(court)
