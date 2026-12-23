extends Node2D
## Preview only: draws one menu screen for stills (Movie Maker). Flags after "--":
## --screen=title|menu|level|partner|route|vs|controls|credits|defeat|unlock|champions
## --cursor=N --level=N --partner=ID --stage=N (0-4) --won=N

func _ready() -> void:
	var m := MenuScreens.new()
	add_child(m)
	var screen := "title"
	for a in OS.get_cmdline_user_args():
		var v := a.get_slice("=", 1)
		if a.begins_with("--screen="): screen = v
		elif a.begins_with("--cursor="): m.cursor = int(v)
		elif a.begins_with("--level="): m.level = int(v)
		elif a.begins_with("--partner="): m.partner_id = v
		elif a.begins_with("--stage="): m.stage_index = int(v)
		elif a.begins_with("--won="): m.won = int(v)
	m.show_screen(screen)
