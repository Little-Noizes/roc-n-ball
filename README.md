# ROC N' BALL

A fictional 1987 Catalan arcade beach volleyball game. Godot 4.8, GDScript, Windows.

Current state: **Phase 1 signed off; visual preview** (22 Dec 2026): the five stages with stand-in backgrounds made from Castro's concepts, and sprites cut from Castro's Roc sheet. No sound yet. See the project brief and STATUS.md in the Claude project for scope and progress.

## Play

Run `RocNBall.exe`, with `RocNBall.pck` (the game data) in the same folder. It needs nothing else installed. (From 22 Dec the data ships beside the .exe: Windows Security blocked a build with the data packed inside.) The game opens straight into a match at Puiggròs.

| Key | Action |
|---|---|
| Left / Right | Move |
| Space | Jump |
| Z | Play the ball (pass, set, return). When serving: safe serve |
| X | Smash. When serving: power serve (faster, riskier) |
| Esc | Pause |
| Enter | New match (after the match ends) |
| 1 to 5 | Switch stage and start a new match: 1 Puiggròs, 2 El Masnou, 3 Menorca, 4 Barceloneta, 5 Melbourne |
| Tab | Opponents' level: Fàcil, Normal, Difícil (starts a new match) |
| F11 | Full screen |

How contact works: pressing Z or X opens a short window. If the ball comes into reach during that window, Roc plays it at the best moment inside it. So press **slightly early**, as the ball drops towards chest height just in front of Roc. Press too early and he swings at air; press late and the contact is worse. To smash: when your teammate sets the ball near the net, run under it, jump a moment before it drops to head height above you, and press X.

Developer flags (after `--` on the command line): `--demo` lets the AI play Roc too; `--seed=N` fixes the random seed; `--stage=N` starts on stage N (1 to 5); `--short` plays to 3 points.

## Art pipeline (prototype)

- `tools/sprites/cut_sheet.py` cuts Castro's Roc sheet (`assets/reference/characters/`) into label maps at game scale (48 px tall).
- `tools/sprites/restyle_heads.py` swaps Roc's hair for other hairstyles (Teo long and straight, rival 1 near-bald, rival 2 medium); `make_sprite_sets.py` writes the sets to `data/sprites/`.
- The game paints the sets with each character's colours at load (`scripts/view/sprite_painter.gd`), so opponents change kit with the stage.
- Stages live in `data/stages/` (background, location name, ball colour, surface, opponent kit).

## Build from source

1. Install Godot 4.8 stable (standard, not .NET) and its export templates.
2. Open `project.godot` in Godot, or from the command line:

```
godot --headless --path . --import
godot --headless --path . --export-release "Windows Desktop" build/RocNBall.exe
```

## Tests

```
godot --headless --path . --import
godot --headless --path . --script res://tests/run_tests.gd
```

Exit code 0 means every check passed. The runner prints a report with AI match statistics (rally length, smash rate, left/right balance). Warnings about leaked ObjectDB instances at exit come from the test lambdas and are harmless.

## Layout

```
project.godot, export_presets.cfg
scenes/beach_court.tscn        match screen (Phase 1 entry point)
scripts/sim/                   pure simulation, no drawing: what the tests run
  ball_physics.gd              BallBody: exact gravity + drag, net and tape, aiming solvers
  player_body.gd               PlayerBody: movement, jump, swing window, contact quality
  volleyball_rules.gd          VolleyballRules: scoring, rally winner serves, serve rotation
  match_sim.gd                 MatchSim: one match at 60 Hz, contacts, serves, flow
  player_ai.gd                 PlayerAI: computer players (same intents as the keyboard)
scripts/view/beach_court.gd    reads keys, steps the sim, draws placeholders and HUD
scripts/core/                  input bindings, Catalan text loader
scripts/data/                  Tuning and CharacterProfile resource types
data/tuning.tres               every gameplay number (physics, contact, AI timing)
data/characters/*.tres         character names, colours, attributes
data/text/ca.json              all on-screen text, in Catalan
data/fonts/caps7.json           original lettering, style "Platja" (tools/fonts/caps7/make_glyph_data.py);
                               drawn by scripts/view/pixel_text.gd
tests/run_tests.gd             headless test suite
tools/                         lettering, sprite, background and tuning generators
```

Tuning: change numbers in `data/tuning.tres` (open it in Godot's inspector or any text editor). `tools/make_tuning_tres.py` regenerates it from the defaults in `scripts/data/tuning.gd` when a new value is added, which overwrites any hand tuning.

## Credits

Original code, pixel font and placeholder art. No third-party assets.
