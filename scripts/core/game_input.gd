extends Node
## Autoload "GameInput": sets up the keyboard actions at start-up.
## Physical keys, so Z and X stay in the same place on any keyboard layout.
## Remapping (Controls screen) can come later by editing these bindings.

const BINDINGS := {
	"move_left": [KEY_LEFT],
	"move_right": [KEY_RIGHT],
	"jump": [KEY_SPACE],
	"hit_z": [KEY_Z],
	"hit_x": [KEY_X],
	"confirm": [KEY_ENTER, KEY_KP_ENTER],
	"pause": [KEY_ESCAPE],
	"fullscreen": [KEY_F11],
	# Visual preview: switch stage (Phase 3 replaces this with the tournament map).
	"level": [KEY_TAB],
	"stage_1": [KEY_1],
	"stage_2": [KEY_2],
	"stage_3": [KEY_3],
	"stage_4": [KEY_4],
	"stage_5": [KEY_5],
}


func _ready() -> void:
	for action in BINDINGS:
		if not InputMap.has_action(action):
			InputMap.add_action(action)
		InputMap.action_erase_events(action)
		for key in BINDINGS[action]:
			var ev := InputEventKey.new()
			ev.physical_keycode = key
			InputMap.action_add_event(action, ev)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("fullscreen"):
		var w := get_window()
		w.mode = Window.MODE_WINDOWED if w.mode == Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN
