extends SceneTree
## Developer probe: level against level, sides swapped, equal profiles. Prints wins and how points end.

func _initialize() -> void:
	var t: Tuning = load("res://data/tuning.tres")
	var roc: CharacterProfile = load("res://data/characters/roc.tres")
	var profs := [roc, roc, roc, roc]
	var lv := {}
	for n in ["facil", "normal", "dificil", "partner"]:
		lv[n] = load("res://data/difficulty/%s.tres" % n)
	var pairs := [["normal", "normal"], ["normal", "facil"], ["dificil", "normal"]]
	var n_matches := int(OS.get_environment("N")) if OS.get_environment("N") != "" else 8
	for pr in pairs:
		var wins := 0
		var reasons := {}
		var shots := {}
		for m in n_matches:
			var sim := MatchSim.new(t, profs, false, 500 + m * 13)
			var hi_left := m % 2 == 0
			sim.set_skills(lv[pr[0]] if hi_left else lv[pr[1]], lv[pr[1]] if hi_left else lv[pr[0]])
			var last := {"shot": "", "role": ""}
			sim.contact_made.connect(func(_p, shot, _q): last.shot = shot)
			sim.point_awarded.connect(func(_tm, reason, _x):
				var key: String = reason
				if reason == "toc_xarxa":
					for q in sim.players:
						if q.net_bump >= t.net_touch_speed:
							key += "/" + sim.ais[q.team * 2 + q.slot].role + ("/air" if not q.on_ground else "/ground")
				else:
					key += "/after_" + last.shot
				reasons[key] = reasons.get(key, 0) + 1)
			sim.contact_made.connect(func(_p, shot, _q): shots[shot] = shots.get(shot, 0) + 1)
			for k in 60 * 60 * 15:
				sim.step()
				if sim.state == MatchSim.State.OVER:
					break
			if sim.winner == (0 if hi_left else 1):
				wins += 1
		print("%s vs %s: %d of %d  %s  %s" % [pr[0], pr[1], wins, n_matches, reasons, shots])
	quit()
