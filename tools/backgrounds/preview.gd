extends Node2D
## Preview only: plays one animated background. Flags after "--": --stage=menorca --start=8

func _ready() -> void:
	var bg := AnimatedBackground.new()
	bg.position = Vector2(-16, 0)
	var stage := "puiggros"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--stage="): stage = a.trim_prefix("--stage=")
		if a.begins_with("--start="): bg.time = float(a.trim_prefix("--start="))
	add_child(bg)
	bg.load_stage(stage)
