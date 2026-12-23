class_name AnimatedBackground
extends Node2D
## Plays an animated stage background: the layers in assets/backgrounds/animated/<stage>/scene.json,
## built by tools/backgrounds/build_animated.py. Drawing only; it never touches the match or its random seed.
## The match screen (beach_court.gd) puts one behind the court; Castro approved the scenes on 23 Dec 2026.

const DIR := "res://assets/backgrounds/animated/"

var time := 0.0
## False holds the scene still (pause).
var running := true
var _layers: Array = []
var _textures: Array[Texture2D] = []


func load_stage(stage: String) -> bool:
	_layers.clear()
	_textures.clear()
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(DIR + stage + "/scene.json"))
	if data == null:
		push_error("No animated background for " + stage)
		return false
	for layer: Dictionary in data["layers"]:
		_textures.append(load(DIR + stage + "/" + layer["src"]))
		_layers.append(layer)
	queue_redraw()
	return true


func is_loaded() -> bool:
	return not _layers.is_empty()


func _process(delta: float) -> void:
	if running:
		time += delta
		queue_redraw()


func _draw() -> void:
	for i in _layers.size():
		var l: Dictionary = _layers[i]
		var size := Vector2(l["w"], l["h"])
		var at := (Vector2(l["x"], l["y"]) + offset_at(l, time)).floor()
		draw_texture_rect_region(_textures[i], Rect2(at, size), Rect2(Vector2(0, frame_at(l, time) * size.y), size))


static func frame_at(l: Dictionary, t: float) -> int:
	var step := int(t * float(l["fps"]))
	if l.has("seq"):
		return int(l["seq"][step % l["seq"].size()])
	return step % int(l["n"])


## Position along the layer's looping path, straight lines between its points.
static func offset_at(l: Dictionary, t: float) -> Vector2:
	if not l.has("path"):
		return Vector2.ZERO
	var path: Array = l["path"]
	var u := fmod(t, float(l["period"]))
	for i in range(1, path.size()):
		if u <= path[i][0]:
			var a: Array = path[i - 1]
			var b: Array = path[i]
			var span: float = b[0] - a[0]
			var k: float = (u - a[0]) / span if span > 0.0 else 1.0
			return Vector2(a[1], a[2]).lerp(Vector2(b[1], b[2]), k)
	return Vector2(path[-1][1], path[-1][2])


## Index of the first layer drawn from this picture (e.g. "tractor.png"), or -1.
func layer_index(src: String, nth := 0) -> int:
	for i in _layers.size():
		if _layers[i]["src"] == src:
			if nth == 0:
				return i
			nth -= 1
	return -1


## Where a layer is now, in screen pixels (the scene is drawn 16 px left of the screen edge), and its size.
func layer_rect(i: int) -> Rect2:
	var l: Dictionary = _layers[i]
	var at := Vector2(l["x"], l["y"]) + offset_at(l, time) + position
	return Rect2(at, Vector2(l["w"], l["h"]))


func layer_frame(i: int) -> int:
	return frame_at(_layers[i], time)
