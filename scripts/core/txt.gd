class_name Txt
extends RefCounted
## All on-screen text, in Catalan, from res://data/text/ca.json.

const PATH := "res://data/text/ca.json"
static var _strings: Dictionary = {}


static func get_text(key: String, args: Dictionary = {}) -> String:
	if _strings.is_empty():
		_load()
	var s: String = _strings.get(key, key)
	return s.format(args) if not args.is_empty() else s


static func all() -> Dictionary:
	if _strings.is_empty():
		_load()
	return _strings


static func _load() -> void:
	var f := FileAccess.open(PATH, FileAccess.READ)
	if f == null:
		push_error("Missing text file " + PATH)
		return
	var parsed = JSON.parse_string(f.get_as_text())
	if parsed is Dictionary:
		_strings = parsed
