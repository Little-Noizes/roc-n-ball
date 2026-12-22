extends SceneTree
## Developer probe: what leads to double-contact and four-touch faults in AI matches.

func _initialize() -> void:
	var t: Tuning = load("res://data/tuning.tres")
	var profs := []
	for n in ["roc", "roc", "roc", "roc"]:
		profs.append(load("res://data/characters/%s.tres" % n))
	var tally := {}
	for m in 8:
		var sim := MatchSim.new(t, profs, false, 1000 + m * 7)
		var seq := []
		sim.contact_made.connect(func(p, shot, _q):
			seq.append("%s%d:%s:%s" % ["LR"[p.team], p.slot, shot, sim.ais[p.team * 2 + p.slot].role]))
		sim.point_awarded.connect(func(_team, reason, _x):
			if reason in ["dobles", "quatre_tocs"]:
				var k: String = reason + "  " + " > ".join(seq.slice(-3))
				tally[k] = tally.get(k, 0) + 1
			seq.clear())
		for k in 60 * 60 * 15:
			sim.step()
			if sim.state == MatchSim.State.OVER:
				break
	var keys := tally.keys()
	keys.sort_custom(func(a, b): return tally[a] > tally[b])
	for k in keys.slice(0, 14):
		print(tally[k], "  ", k)
	quit()
