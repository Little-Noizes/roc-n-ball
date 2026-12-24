extends Node2D
## The whole game: intro, menus, the tournament and its matches (Phase 3, 23 Dec 2026).
##
## Flow: intro (Castro's video, 24 Dec: the first 14 s of it, at full window resolution, letterboxed; Esc or
## Enter skips to the menu) → title →
## menu (Torneig, Controls, Crèdits) → level (Fàcil first) → partner (Teo first) → tournament route →
## VS → match → next stage, or the secret final after four wins, or champions after Melbourne.
## A defeat restarts the tournament at Puiggròs (Castro, 23 Dec).
## The match screen (scenes/beach_court.tscn) still runs on its own with the developer keys.

enum S { INTRO, TITLE, MENU, LEVEL, PARTNER, ROUTE, VS, MATCH, CONTROLS, CREDITS, DEFEAT, UNLOCK, CHAMPIONS }
const MENU_SOUND := 2     ## main menu: TORNEIG, CONTROLS, SO, CRÈDITS
var sound_icon: SoundIcon
const SCREEN_NAMES := {S.INTRO: "intro", S.TITLE: "title", S.MENU: "menu", S.LEVEL: "level", S.PARTNER: "partner",
	S.ROUTE: "route", S.VS: "vs", S.CONTROLS: "controls", S.CREDITS: "credits", S.DEFEAT: "defeat",
	S.UNLOCK: "unlock", S.CHAMPIONS: "champions"}
const MATCH_SCENE := preload("res://scenes/beach_court.tscn")
const INTRO_VIDEO := "res://assets/video/intro.ogv"
const INTRO_SECONDS := 15.0          # the intro gives way to the title by then even if the video never ends
const VIDEO_SIZE := Vector2(1280, 720)
const AFTER_MATCH_SECONDS := 0.5    # keys ignored this long on the page after a match
const STAGES := 5

var state := S.INTRO
var screens: MenuScreens
var court: Node = null
var video: VideoStreamPlayer = null
var video_layer: CanvasLayer = null
var intro_time := 0.0
var menu_cursor := 0
var after_match := 0.0
## Tests only: called with the match screen right after it is added (to run its _ready outside a frame).
var match_ready_hook: Callable


func _ready() -> void:
	screens = MenuScreens.new()
	add_child(screens)
	var icon_layer := CanvasLayer.new()
	icon_layer.layer = 12
	add_child(icon_layer)
	sound_icon = SoundIcon.new()
	icon_layer.add_child(sound_icon)
	screens.level = 0
	screens.partner_id = "teo"
	_go(S.INTRO)


func _go(s: S) -> void:
	var from := state
	state = s
	screens.visible = s != S.MATCH
	if sound_icon:
		sound_icon.visible = s != S.INTRO
	_music_for(s, from)
	match s:
		S.INTRO:
			intro_time = 0.0
			_start_video()
		S.MENU:
			screens.cursor = menu_cursor
		S.LEVEL:
			screens.cursor = screens.level
		S.PARTNER:
			screens.cursor = maxi(screens.partners.find(screens.partner_id), 0)
		S.MATCH:
			_start_match()
			return
	if s != S.INTRO:
		_stop_video()
	screens.show_screen(SCREEN_NAMES[s])


func _start_video() -> void:
	# Castro's video is 1280 x 720: shown at the window's own resolution (not the game's 320 x 240), so it
	# stays sharp, letterboxed in black; the game's pixel scaling comes back when the intro ends.
	if not ResourceLoader.exists(INTRO_VIDEO):
		return
	if is_inside_tree():
		get_window().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	video_layer = CanvasLayer.new()
	video_layer.layer = 10
	var black := ColorRect.new()
	black.color = Color.BLACK
	black.name = "Black"
	video_layer.add_child(black)
	video = VideoStreamPlayer.new()
	video.stream = load(INTRO_VIDEO)
	video.expand = true
	video.finished.connect(_on_video_finished)
	video_layer.add_child(video)
	add_child(video_layer)
	_fit_video()
	video.play()


## Letterbox the video in the window (called every frame, so full screen and resizing work).
func _fit_video() -> void:
	if video == null or not is_inside_tree():
		return
	var win := Vector2(get_window().size)
	var k := minf(win.x / VIDEO_SIZE.x, win.y / VIDEO_SIZE.y)
	var sz := (VIDEO_SIZE * k).floor()
	(video_layer.get_node("Black") as ColorRect).size = win
	video.position = ((win - sz) * 0.5).floor()
	video.size = sz


## Music and jingles for each screen (data/audio.json says which file each name plays).
func _music_for(s: S, from: S) -> void:
	match s:
		S.INTRO:
			Sound.play_music("music_intro", true)
		S.TITLE, S.MENU, S.LEVEL, S.PARTNER, S.CONTROLS, S.CREDITS:
			Sound.play_music("music_title")
		S.ROUTE:
			if from == S.MATCH:
				Sound.jingle("jingle_stage_won", "music_title")
			else:
				Sound.play_music("music_title")
		S.VS:
			Sound.ambience("")
			Sound.jingle("jingle_vs")
		S.DEFEAT:
			Sound.jingle("jingle_tournament_lost", "music_title")
		S.UNLOCK:
			Sound.jingle("jingle_melbourne_unlock", "music_title")
		S.CHAMPIONS:
			Sound.play_music("music_champions", true)


func _on_video_finished() -> void:
	if state == S.INTRO:
		_go(S.TITLE)


func _stop_video() -> void:
	if video_layer != null:
		video_layer.queue_free()
		video_layer = null
		video = null
		if is_inside_tree():
			get_window().content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT


func _start_match() -> void:
	court = MATCH_SCENE.instantiate()
	court.config = {"stage": screens.stage_index, "level": screens.level, "partner": screens.partner_id}
	court.match_finished.connect(on_match_finished)
	add_child(court)
	if match_ready_hook.is_valid():
		match_ready_hook.call(court)


## The match result, from the match screen (Enter on its result overlay).
func on_match_finished(won: bool) -> void:
	after_match = AFTER_MATCH_SECONDS
	Sound.ambience("")
	if court != null:
		remove_child(court)       # out of the tree now, so no later key reaches it before it's freed
		court.queue_free()
		court = null
	if not won:
		screens.stage_index = 0
		screens.won = 0
		_go(S.DEFEAT)
		return
	screens.won += 1
	if screens.stage_index == STAGES - 1:
		_go(S.CHAMPIONS)
	elif screens.stage_index == STAGES - 2:
		screens.stage_index += 1
		_go(S.UNLOCK)
	else:
		screens.stage_index += 1
		_go(S.ROUTE)


func _process(delta: float) -> void:
	after_match = maxf(after_match - delta, 0.0)
	if state == S.INTRO:
		_fit_video()
		intro_time += delta
		if intro_time >= INTRO_SECONDS:
			_go(S.TITLE)


## M switches the sound on any screen, matches included (Castro, 24 Dec); the speaker icon shows it.
func _input(event: InputEvent) -> void:
	var k := event as InputEventKey
	if k and k.pressed and not k.echo and k.physical_keycode == KEY_M:
		Sound.cycle_mode(1)
		get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	if state == S.MATCH:
		return
	for action in ["ui_up", "ui_down", "ui_left", "ui_right", "ui_accept", "ui_cancel"]:
		if event.is_action_pressed(action):
			get_viewport().set_input_as_handled()
			if after_match > 0.0:
				return        # keys still being mashed from the match (Space is also ui_accept) don't skip this page
			press(action)
			return


## One menu key: ui_up, ui_down, ui_left, ui_right, ui_accept (Enter) or ui_cancel (Esc).
func press(action: String) -> void:
	var accept := action == "ui_accept"
	var back := action == "ui_cancel"
	var before := [state, screens.cursor]
	_press(action, accept, back)
	if state == S.MATCH or (state == before[0] and screens.cursor == before[1]):
		return
	if before[0] == S.INTRO:
		return
	if accept:
		Sound.sfx("sfx_press_start" if before[0] == S.TITLE else "sfx_menu_select")
	elif back:
		Sound.sfx("sfx_menu_back")
	else:
		Sound.sfx("sfx_menu_move")


func _press(action: String, accept: bool, back: bool) -> void:
	match state:
		S.INTRO:
			if accept or back:
				_go(S.MENU)
		S.TITLE:
			if accept:
				_go(S.MENU)
		S.MENU:
			if action == "ui_up" or action == "ui_down":
				menu_cursor = wrapi(menu_cursor + (1 if action == "ui_down" else -1), 0, 4)
				screens.cursor = menu_cursor
			elif menu_cursor == MENU_SOUND and (accept or action == "ui_left" or action == "ui_right"):
				Sound.cycle_mode(-1 if action == "ui_left" else 1)
				Sound.sfx("sfx_menu_select")
			elif accept:
				_go([S.LEVEL, S.CONTROLS, S.LEVEL, S.CREDITS][menu_cursor])
			elif back:
				_go(S.TITLE)
		S.LEVEL:
			if action == "ui_up" or action == "ui_down":
				screens.cursor = wrapi(screens.cursor + (1 if action == "ui_down" else -1), 0, 3)
			elif accept:
				screens.level = screens.cursor
				_go(S.PARTNER)
			elif back:
				_go(S.MENU)
		S.PARTNER:
			if action == "ui_left" or action == "ui_right":
				screens.cursor = wrapi(screens.cursor + (1 if action == "ui_right" else -1), 0, screens.partners.size())
			elif accept:
				screens.partner_id = screens.partners[screens.cursor]
				screens.stage_index = 0
				screens.won = 0
				_go(S.ROUTE)
			elif back:
				_go(S.LEVEL)
		S.ROUTE:
			if accept:
				_go(S.VS)
			elif back:
				_go(S.MENU)
		S.VS:
			if accept:
				_go(S.MATCH)
			elif back:
				_go(S.ROUTE)
		S.CONTROLS, S.CREDITS:
			if accept or back:
				_go(S.MENU)
		S.DEFEAT, S.UNLOCK:
			if accept:
				_go(S.ROUTE)
		S.CHAMPIONS:
			if accept:
				screens.stage_index = 0
				screens.won = 0
				_go(S.MENU)
