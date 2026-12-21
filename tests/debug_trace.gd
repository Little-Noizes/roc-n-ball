extends SceneTree
## Developer tool: print a trace of one AI-only match. godot --headless --path . --script res://tests/debug_trace.gd

func _initialize() -> void:
	var t: Tuning = load("res://data/tuning.tres")
	var profs := []
	for n in ["roc", "parella", "barceloneta_1", "barceloneta_2"]:
		profs.append(load("res://data/characters/%s.tres" % n))
	var sim := MatchSim.new(t, profs, false, 7)
	sim.contact_made.connect(func(p, shot, q): print("%6.2f contact %s%d %s q=%.2f ball=(%.0f,%.0f)" % [sim.tick / 60.0, "LR"[p.team], p.slot, shot, q, sim.ball.pos.x, sim.ball.pos.y]))
	sim.point_awarded.connect(func(team, reason, x): print("%6.2f POINT team %d %s at x=%.0f  score %s" % [sim.tick / 60.0, team, reason, x, sim.rules.score]))
	var last_roles := ["", "", "", ""]
	for i in 60 * 40:
		sim.step()
		for k in 4:
			var ai = sim.ais[k]
			if ai and ai.role != last_roles[k]:
				last_roles[k] = ai.role
				print("%6.2f   %s%d role=%s target=%.0f x=%.0f" % [sim.tick / 60.0, "LR"[k / 2], k % 2, ai.role, ai.target_x, sim.players[k].x])
		if sim.state == MatchSim.State.RALLY and sim.tick % 6 == 0 and sim.tick < 60 * 6:
			var p := sim.players[2]
			var q := sim.players[3]
			print("        ball=(%.0f,%.0f) R0 x=%.0f sw=%d R1 x=%.0f sw=%d" % [sim.ball.pos.x, sim.ball.pos.y, p.x, p.swing, q.x, q.swing])
	quit()
