extends SceneTree
## Developer probe: Roc is human but follows a script; count balls that drop near Teo without him playing them.
## mode idle: Roc never moves or presses. mode lazy: Roc only plays balls that come to him.

func _initialize() -> void:
	var t: Tuning = load("res://data/tuning.tres")
	var profs := []
	for n in ["roc", "teo", "pol", "marta"]:
		profs.append(load("res://data/characters/%s.tres" % n))
	for mode in ["idle", "lazy"]:
		var drops := 0
		var points := 0
		var roles := {}
		for seed in range(1, 9):
			var sim := MatchSim.new(t, profs, true, seed, 1)
			var teo := sim.players[1]
			var roc := sim.players[0]
			var teo_touched := [false]
			sim.contact_made.connect(func(p, _s, _q): teo_touched[0] = (p == teo))
			var last := {"role": ""}
			sim.point_awarded.connect(func(team, reason, x):
				points += 1
				if team == 1 and x < t.net_x and absf(x - teo.x) < 30.0 and sim.rules.is_in(x):
					drops += 1
					var key: String = "%s touches=%d poss=%d" % [last.role, sim.rules.touches, sim.rules.possession_team]
					roles[key] = roles.get(key, 0) + 1)
			for i in 60 * 120:
				roc.clear_intents()
				if mode == "lazy" and sim.state == MatchSim.State.RALLY and roc.ball_in_reach(sim.ball.pos) and sim.ball.vel.y < 0.0:
					roc.in_z = true
				if sim.state == MatchSim.State.SERVE and sim.server == roc and sim.state_time > 0.5:
					roc.in_z = true
				last.role = sim.ais[1].role
				sim.step()
				if sim.state == MatchSim.State.OVER:
					break
		print("%s: %d points, %d lost with the ball dropping in within 30 px of Teo: %s" % [mode, points, drops, roles])
	quit()
