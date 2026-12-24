class_name SoundIcon
extends Node2D
## The sound switch's icon (Castro, 24 Dec): a note for the music and a speaker for the effects, bottom
## right, each crossed out when it is off. Shown for a moment after each change (with the setting's name),
## and kept on screen while anything is off.

const SHOW_SECONDS := 2.5
const AT := Vector2(294, 225)
var shown := 99.0


var snd: Node     ## the Sound autoload, looked up by path (see game.gd)


func _ready() -> void:
	snd = get_node_or_null("/root/Sound")
	if snd:
		snd.mode_changed.connect(func(_m: int) -> void: shown = 0.0)


func _process(delta: float) -> void:
	shown += delta
	queue_redraw()


func _draw() -> void:
	if snd == null:
		snd = get_node_or_null("/root/Sound")
		if snd == null:
			return
		snd.mode_changed.connect(func(_m: int) -> void: shown = 0.0)
	var recent := shown < SHOW_SECONDS
	if not recent and snd.mode == 0:
		return
	var a := 1.0 if recent else 0.75
	draw_rect(Rect2(AT - Vector2(2, 2), Vector2(26, 15)), Color(0.08, 0.05, 0.12, 0.55 * a))
	_note(AT, a, not snd.music_on())
	_speaker(AT + Vector2(12, 0), a, not snd.effects_on())
	if recent:
		PixelText.draw(self, AT + Vector2(-6, 5), Txt.get_text(snd.mode_key()), "hud", 1, HORIZONTAL_ALIGNMENT_RIGHT)


func _px(r: Rect2, c: Color) -> void:
	draw_rect(Rect2(r.position + Vector2(1, 1), r.size), Color(0.1, 0.06, 0.06, c.a))   # 1 px shadow
	draw_rect(r, c)


func _note(p: Vector2, a: float, off: bool) -> void:
	var c := Color(PixelText.CREAM, a)
	_px(Rect2(p + Vector2(1, 7), Vector2(4, 3)), c)
	_px(Rect2(p + Vector2(4, 0), Vector2(1, 8)), c)
	_px(Rect2(p + Vector2(5, 0), Vector2(3, 1)), c)
	_px(Rect2(p + Vector2(7, 1), Vector2(1, 2)), c)
	if off:
		_cross(p, a)


func _speaker(p: Vector2, a: float, off: bool) -> void:
	var c := Color(PixelText.CREAM, a)
	_px(Rect2(p + Vector2(0, 3), Vector2(3, 4)), c)
	for k in 4:
		_px(Rect2(p + Vector2(3 + k, 3 - k), Vector2(1, 4 + 2 * k)), c)
	if not off:
		_px(Rect2(p + Vector2(8, 3), Vector2(1, 4)), c)
	if off:
		_cross(p, a)


func _cross(p: Vector2, a: float) -> void:
	var red := Color(0.93, 0.2, 0.18, a)
	for k in 10:
		draw_rect(Rect2(p + Vector2(k, k), Vector2(1, 1)), red)
		draw_rect(Rect2(p + Vector2(9 - k, k), Vector2(1, 1)), red)
