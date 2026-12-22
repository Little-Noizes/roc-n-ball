extends SceneTree
## Developer probe: balls that pass through Teo's reach (and he's allowed to play) but drop for a lost point.

func _initialize() -> void:
	var t: Tuning = load("res://data/tuning.tres")
	var profs := []
	for n in ["roc", "teo", "pol", "marta"]:
		profs.append(load("res://data/characters/%s.tres" % n))
	for mode in ["idle", "lazy"]:
		var c := {"missed": 0, "points": 0, "lost": 0, "roles": {}}
		for seed in range(1, 9):
			var sim := MatchSim.new(t, profs, true, seed, 1)
			var teo := sim.players[1]
			var roc := sim.players[0]
			var st := {"inreach": 0, "role": "", "last": "", "since": 0}
			sim.contact_made.connect(func(p, sh, _q):
				st.inreach = 0
				st.since = 0
				st.last = ("roc " if p == roc else ("teo " if p == teo else "opp ")) + sh)
			sim.point_awarded.connect(func(team, _r, _x):
				c.points += 1
				if team == 1:
					c.lost += 1
					if st.inreach >= 3:
						c.missed += 1
						var k: String = "%s after %s (%d ticks)" % [st.role, st.last, st.since]
						c.roles[k] = c.roles.get(k, 0) + 1
				st.inreach = 0)
			for i in 60 * 120:
				roc.clear_intents()
				if mode == "lazy" and sim.state == MatchSim.State.RALLY and roc.ball_in_reach(sim.ball.pos) and sim.ball.vel.y < 0.0:
					roc.in_z = true
				if sim.state == MatchSim.State.SERVE and sim.server == roc and sim.state_time > 0.5:
					roc.in_z = true
				sim.step()
				st.since += 1
				if sim.state == MatchSim.State.RALLY:
					var r := sim.rules
					var allowed := r.last_toucher != teo and (r.possession_team != 0 or r.touches < 3)
					if allowed and sim.ball.pos.x < t.net_x and teo.ball_in_reach(sim.ball.pos) and teo.ignore_ball <= 0.0:
						st.inreach += 1
						st.role = sim.ais[1].role
				if sim.state == MatchSim.State.OVER:
					break
		print("%s: %d points, %d lost, %d lost after the ball passed through Teo's reach: %s" % [mode, c.points, c.lost, c.missed, c.roles])
	quit()
