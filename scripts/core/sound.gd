extends Node
## Music, jingles, effects and stage sounds (autoload "Sound"). Which file plays for each name is in
## data/audio.json; every file is optional, so a name without a file is simply silent and Castro can
## replace sounds one at a time (same name, or a new path in the JSON).
##
## Players: one for music (loops), one for jingles (stops the music; it can start a track when it ends),
## one for stings over the music (match point), one for the stage background, and a pool for effects.
## Effects can be panned: they are AudioStreamPlayer2D at an x position on the 320-pixel screen.

const DATA := "res://data/audio.json"
## Sound switch (Castro, 24 Dec): everything, music only, effects only, or nothing. Kept between sessions.
enum Mode { ALL, MUSIC, EFFECTS, OFF }
const MODE_KEYS := ["sound_all", "sound_music", "sound_fx", "sound_off"]
const SETTINGS := "user://settings.cfg"
signal mode_changed(mode: int)
var mode: int = Mode.ALL
const SFX_VOICES := 12
const SCREEN_CENTRE := Vector2(160, 120)

var cfg: Dictionary = {}
var _streams: Dictionary = {}
var music_player: AudioStreamPlayer
var jingle_player: AudioStreamPlayer
var sting_player: AudioStreamPlayer
var amb_player: AudioStreamPlayer
var _sfx: Array[AudioStreamPlayer2D] = []
var _next_sfx := 0
var music_name := ""
var ambience_name := ""
var after_jingle := ""
## Names played since start, oldest first (the tests read it; capped).
var history: Array[String] = []
var _duck := 0.0


func _ready() -> void:
	_ensure()


## Sets up the players on first use (tests can call in before the autoload's _ready has run).
func _ensure() -> void:
	if music_player != null:
		return
	process_mode = Node.PROCESS_MODE_ALWAYS
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATA))
	cfg = data if data is Dictionary else {}
	for bus in ["Music", "Effects"]:
		if AudioServer.get_bus_index(bus) < 0:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, bus)
			AudioServer.set_bus_send(AudioServer.bus_count - 1, "Master")
	music_player = _player("Music")
	jingle_player = _player("Music")
	sting_player = _player("Music")
	amb_player = _player("Effects")
	jingle_player.finished.connect(_on_jingle_finished)
	for i in SFX_VOICES:
		var p := AudioStreamPlayer2D.new()
		p.max_distance = 100000.0
		p.attenuation = 0.0
		p.panning_strength = 1.0
		p.position = SCREEN_CENTRE
		p.bus = "Effects"
		add_child(p)
		_sfx.append(p)
	var cfg_file := ConfigFile.new()
	if cfg_file.load(SETTINGS) == OK:
		mode = clampi(int(cfg_file.get_value("sound", "mode", Mode.ALL)), 0, 3)
	_apply_mode()


func _player(bus: String) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.bus = bus
	add_child(p)
	return p


## Next (or previous) sound setting; saved at once.
func cycle_mode(step := 1) -> void:
	_ensure()
	set_mode(wrapi(mode + step, 0, 4))


func set_mode(m: int) -> void:
	_ensure()
	mode = m
	_apply_mode()
	var f := ConfigFile.new()
	f.load(SETTINGS)
	f.set_value("sound", "mode", mode)
	f.save(SETTINGS)
	mode_changed.emit(mode)


func mode_key() -> String:
	return MODE_KEYS[mode]


func music_on() -> bool:
	return mode == Mode.ALL or mode == Mode.MUSIC


func effects_on() -> bool:
	return mode == Mode.ALL or mode == Mode.EFFECTS


func _apply_mode() -> void:
	AudioServer.set_bus_mute(AudioServer.get_bus_index("Music"), not music_on())
	AudioServer.set_bus_mute(AudioServer.get_bus_index("Effects"), not effects_on())


## dB for a sound: its group's volume plus the file's own adjustment.
func volume_for(name: String) -> float:
	_ensure()
	var groups: Dictionary = cfg.get("volume_db", {})
	var g := "sfx"
	if name.begins_with("music_"):
		g = "music"
	elif name.begins_with("jingle_"):
		g = "jingle"
	elif name.begins_with("amb_") or name in cfg.get("stage_sounds", []):
		g = "stage"
	var e: Dictionary = cfg.get("files", {}).get(name, {})
	return float(groups.get(g, 0.0)) + float(e.get("db", 0.0))


## The stream for a name, or null if it has no file.
func stream(name: String) -> AudioStream:
	_ensure()
	if _streams.has(name):
		return _streams[name]
	var s: AudioStream = null
	var e: Variant = cfg.get("files", {}).get(name)
	if e is Dictionary and ResourceLoader.exists(e["path"]):
		s = load(e["path"])
		if s is AudioStreamOggVorbis:
			s.loop = bool(e.get("loop", false))
			s.loop_offset = float(e.get("loop_offset", 0.0))
		elif s is AudioStreamWAV and bool(e.get("loop", false)):
			s.loop_mode = AudioStreamWAV.LOOP_FORWARD
			s.loop_begin = 0
			s.loop_end = int(s.get_length() * s.mix_rate)
	_streams[name] = s
	return s


func has_sound(name: String) -> bool:
	return stream(name) != null


func _note(name: String) -> void:
	history.append(name)
	if history.size() > 5000:
		history.pop_front()


## Start a music track (does nothing if it's already playing, or already queued after a jingle).
func play_music(name: String, restart := false) -> void:
	_ensure()
	if not restart:
		if name == music_name and music_player.playing:
			return
		if jingle_player.playing and after_jingle == name:
			return
	jingle_player.stop()
	after_jingle = ""
	music_name = name
	music_player.stop()
	var s := stream(name)
	_note(name)
	if s != null:
		music_player.stream = s
		music_player.volume_db = volume_for(name)
		music_player.stream_paused = false
		music_player.play()


func stop_music() -> void:
	_ensure()
	music_name = ""
	music_player.stop()


## A jingle stops the music; then_music starts when it ends (or straight away if it has no file).
func jingle(name: String, then_music := "") -> void:
	_ensure()
	stop_music()
	sting_player.stop()
	after_jingle = then_music
	var s := stream(name)
	_note(name)
	if s == null:
		jingle_player.stop()
		if then_music != "":
			var m := then_music
			after_jingle = ""
			play_music(m)
		return
	jingle_player.stream = s
	jingle_player.volume_db = volume_for(name)
	jingle_player.play()


func _on_jingle_finished() -> void:
	if after_jingle != "":
		var m := after_jingle
		after_jingle = ""
		play_music(m)


## A short jingle over the music, which dips while it plays (match point).
func sting(name: String) -> void:
	_ensure()
	var s := stream(name)
	_note(name)
	if s == null:
		return
	sting_player.stream = s
	sting_player.volume_db = volume_for(name)
	sting_player.play()
	_duck = s.get_length()


## Background sound of a stage (looping), or "" for none.
func ambience(name: String) -> void:
	_ensure()
	if name == ambience_name and amb_player.playing:
		return
	ambience_name = name
	amb_player.stop()
	if name == "":
		return
	var s := stream(name)
	_note(name)
	if s != null:
		amb_player.stream = s
		amb_player.volume_db = volume_for(name)
		amb_player.play()


## Pause holds the music and the stage sounds (the pause blip still plays).
func set_paused(on: bool) -> void:
	_ensure()
	music_player.stream_paused = on
	amb_player.stream_paused = on


## An effect. x: screen position for panning (160 = centre). Returns the player, or null.
func sfx(name: String, x := 160.0, db := 0.0) -> AudioStreamPlayer2D:
	_ensure()
	var s := stream(name)
	_note(name)
	if s == null:
		return null
	var p := _sfx[_next_sfx]
	_next_sfx = (_next_sfx + 1) % _sfx.size()
	p.stream = s
	p.position = Vector2(x, SCREEN_CENTRE.y)
	p.volume_db = volume_for(name) + db
	p.play()
	return p


## Stop everything (leaving the game, or tests).
func stop_all() -> void:
	_ensure()
	stop_music()
	jingle_player.stop()
	sting_player.stop()
	after_jingle = ""
	ambience("")
	for p in _sfx:
		p.stop()


func _process(delta: float) -> void:
	if _duck > 0.0:
		_duck -= delta
	var target := volume_for(music_name) - (7.0 if _duck > 0.0 else 0.0)
	if music_name != "":
		music_player.volume_db = move_toward(music_player.volume_db, target, 40.0 * delta)
