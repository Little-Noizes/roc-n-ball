extends SceneTree
func _initialize() -> void:
	var t: Tuning = load("res://data/tuning.tres")
	var roc: CharacterProfile = load("res://data/characters/roc.tres")
	var normal: AISkill = load("res://data/difficulty/normal.tres")
	var shown := 0
	for m in 4:
		var sim := MatchSim.new(t, [roc, roc, roc, roc], false, 500 + m * 13)
		sim.set_skills(normal, normal)
		var seq := []
		sim.contact_made.connect(func(p, shot, q): seq.append("%s%d %s q=%.2f at(%.0f,%.0f) v(%.0f,%.0f) touches=%d" % ["LR"[p.team], p.slot, shot, q, sim.ball.pos.x, sim.ball.pos.y, sim.ball.vel.x, sim.ball.vel.y, sim.rules.touches]))
		sim.point_awarded.connect(func(team, reason, x):
			if reason == "out" and seq.size() > 0 and seq[-1].contains(" set ") and shown < 4:
				shown += 1
				print("---- point to %d, out at %.0f" % [team, x])
				for l in seq.slice(-5): print("  ", l)
			seq.clear())
		for k in 60 * 60 * 6:
			sim.step()
			if sim.state == MatchSim.State.OVER:
				break
	quit()
