extends SceneTree
func _initialize() -> void:
	var t: Tuning = load("res://data/tuning.tres")
	var roc: CharacterProfile = load("res://data/characters/roc.tres")
	var normal: AISkill = load("res://data/difficulty/normal.tres")
	var shown := 0
	for m in 4:
		var sim := MatchSim.new(t, [roc, roc, roc, roc], false, 500 + m * 13)
		sim.set_skills(normal, normal)
		var hist := {}
		for k in 60 * 60 * 6:
			for q in sim.players:
				var ai: PlayerAI = sim.ais[q.team * 2 + q.slot]
				var key := q.team * 2 + q.slot
				if not hist.has(key): hist[key] = []
				hist[key].append("x=%.1f vx=%.0f tgt=%.1f role=%s ground=%s rec=%.2f lim=%.1f" % [q.x, q.vx, ai.target_x, ai.role, q.on_ground, q.recovery, q.max_x() if q.team == 0 else q.min_x()])
				if hist[key].size() > 8: hist[key].pop_front()
			sim.step()
			for q in sim.players:
				if q.net_bump >= t.net_touch_speed and shown < 3:
					shown += 1
					print("---- bump %.0f by %s%d" % [q.net_bump, "LR"[q.team], q.slot])
					for l in hist[q.team * 2 + q.slot]: print("   ", l)
			if sim.state == MatchSim.State.OVER:
				break
	quit()
