extends SceneTree
## Developer probe: AI-vs-AI matches with the real characters (Roc and Teo against each stage pair, Normal),
## to check that Castro's values play sensibly: who wins, and how often each fault is called.

func _initialize() -> void:
	var t: Tuning = load("res://data/tuning.tres")
	var pairs := [["laia", "pau"], ["riba", "laura"], ["bep", "aina"], ["pol", "marta"], ["bruce", "jess"]]
	var partner: AISkill = load("res://data/difficulty/partner.tres")
	var lv := OS.get_environment("LEVEL") if OS.get_environment("LEVEL") != "" else "normal"
	var normal: AISkill = load("res://data/difficulty/%s.tres" % lv)
	print("Opponents: ", lv)
	for pair in pairs:
		var wins := 0
		var reasons := {}
		var points := 0
		for m in 4:
			var profs := [load("res://data/characters/roc.tres"), load("res://data/characters/teo.tres"),
				load("res://data/characters/%s.tres" % pair[0]), load("res://data/characters/%s.tres" % pair[1])]
			var sim := MatchSim.new(t, profs, false, 500 + m * 13)
			sim.set_skills(partner, normal)
			sim.point_awarded.connect(func(_team, reason, _x):
				reasons[reason] = reasons.get(reason, 0) + 1)
			for k in 60 * 60 * 15:
				sim.step()
				if sim.state == MatchSim.State.OVER:
					break
			if sim.winner == 0:
				wins += 1
		for r in reasons:
			points += reasons[r]
		print("%s i %s: Roc+Teo won %d of 4; %d points; %s" % [pair[0], pair[1], wins, points, str(reasons)])
	quit()
