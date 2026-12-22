extends SceneTree
## Developer probe: trace the last second before a ball drops beside Teo while his role was set/return/receive.

func _initialize() -> void:
	var t: Tuning = load("res://data/tuning.tres")
	var profs := []
	for n in ["roc", "teo", "pol", "marta"]:
		profs.append(load("res://data/characters/%s.tres" % n))
	var shown := 0
	for seed in range(1, 9):
		var sim := MatchSim.new(t, profs, true, seed, 1)
		var teo := sim.players[1]
		var roc := sim.players[0]
		var log := []
		var st := {"hit": false}
		sim.contact_made.connect(func(p, s, q): log.append("   CONTACT %s %s q=%.2f" % ["roc" if p == roc else ("teo" if p == teo else "opp"), s, q]))
		sim.point_awarded.connect(func(team, reason, x): st.hit = true)
		for i in 60 * 120:
			roc.clear_intents()
			if sim.state == MatchSim.State.SERVE and sim.server == roc and sim.state_time > 0.5:
				roc.in_z = true
			var ai: PlayerAI = sim.ais[1]
			sim.step()
			if sim.state == MatchSim.State.RALLY:
				log.append("%5d ball(%4.0f,%4.0f) v(%5.0f,%5.0f) teo x=%4.0f tgt=%4.0f role=%-8s sw=%d inreach=%s roc x=%4.0f touches=%d poss=%d" % [sim.tick, sim.ball.pos.x, sim.ball.pos.y, sim.ball.vel.x, sim.ball.vel.y, teo.x, ai.target_x, ai.role, teo.swing, teo.ball_in_reach(sim.ball.pos), roc.x, sim.rules.touches, sim.rules.possession_team])
				if log.size() > 80:
					log.pop_front()
			if st.hit:
				st.hit = false
				var lx := sim.land_x
				if lx < t.net_x and absf(lx - teo.x) < 30.0 and sim.rules.is_in(lx) and ai.role in ["set", "return", "receive"] and shown < 3:
					shown += 1
					print("==== seed %d land %.0f teo %.0f role %s" % [seed, lx, teo.x, ai.role])
					for l in log.slice(-45):
						print(l)
				log.clear()
			if sim.state == MatchSim.State.OVER:
				break
	quit()
