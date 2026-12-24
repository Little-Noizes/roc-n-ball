class_name StageSounds
extends Node
## Sounds tied to moving things in a stage's scenery, from data/audio.json ("stages" > "emitters"):
##   follow: a loop that pans with the thing and fades in as it nears the screen (tractor, train);
##   moving: a loop heard only while the thing moves (Barceloneta cable car cabin);
##   hops:   a one-shot each time the thing lands (Melbourne kangaroo).
## "margin" is how many pixels off screen the sound starts to fade in. Drawing and sound only.

var scenery: AnimatedBackground
var emitters: Array[Dictionary] = []
var paused := false


func setup(scn: AnimatedBackground, stage_id: String) -> void:
	clear()
	scenery = scn
	var st: Dictionary = Sound.cfg.get("stages", {}).get(stage_id, {})
	for e: Dictionary in st.get("emitters", []):
		var i := scn.layer_index(e["layer"])
		if i < 0:
			continue
		var d := e.duplicate()
		d["i"] = i
		d["g"] = 0.0
		if d["mode"] != "hops":
			var s := Sound.stream(e["sound"])
			if s == null:
				continue
			var p := AudioStreamPlayer2D.new()
			p.stream = s
			p.max_distance = 100000.0
			p.attenuation = 0.0
			p.panning_strength = 1.0
			p.volume_db = -80.0
			p.bus = "Effects"
			add_child(p)
			p.play()
			d["player"] = p
		emitters.append(d)


func clear() -> void:
	for e in emitters:
		if e.has("player"):
			e["player"].queue_free()
	emitters.clear()


func set_paused(on: bool) -> void:
	paused = on
	for e in emitters:
		if e.has("player"):
			e["player"].stream_paused = on


## 0 to 1: how close a layer is to being on screen.
static func visibility(r: Rect2, margin: float) -> float:
	var outside := maxf(0.0, maxf(-r.end.x, r.position.x - 320.0))
	return clampf(1.0 - outside / maxf(margin, 1.0), 0.0, 1.0)


func _process(delta: float) -> void:
	if scenery == null or paused:
		return
	for e in emitters:
		var r := scenery.layer_rect(e["i"])
		var vis := visibility(r, float(e.get("margin", 40.0)))
		var cx := r.get_center().x
		var db := float(e.get("db", 0.0))
		match String(e["mode"]):
			"hops":
				var y := r.position.y
				if e.has("y"):
					var dy: float = y - float(e["y"])
					if float(e.get("dy", 0.0)) > 0.0 and dy <= 0.0 and vis > 0.0:
						Sound.sfx(e["sound"], cx, db + linear_to_db(maxf(vis, 0.001)))
					if absf(dy) > 0.0001:
						e["dy"] = dy
				e["y"] = y
				continue
			"moving":
				var moved := e.has("last") and r.position.distance_to(e["last"]) > 0.001
				e["last"] = r.position
				e["g"] = move_toward(float(e["g"]), vis if moved else 0.0, 3.0 * delta)
			_:
				e["g"] = vis
		var p: AudioStreamPlayer2D = e["player"]
		p.position = Vector2(clampf(cx, -60.0, 380.0), 120.0)
		p.volume_db = Sound.volume_for(e["sound"]) + db + linear_to_db(maxf(float(e["g"]), 0.0001))
