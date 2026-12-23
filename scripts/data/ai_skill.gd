class_name AISkill
extends Resource
## How well a computer player plays: the brief's AI parameters (reaction time, prediction accuracy,
## contact timing, shot choice) plus blocking and diving. One file per level in res://data/difficulty/.
## The opponents use the chosen level; Teo uses partner.tres on every stage.

@export var id: String = "normal"
## Key of the level's name in data/text/ca.json.
@export var name_key: String = "level_normal"
## Seconds before reacting to a new flight of the ball.
@export var reaction: float = 0.25
## Misreads where a ball comes down by up to this many px per 100 px/s of ball speed.
@export var read_error: float = 6.0
## Spread of its Z/X press around the ideal moment, in px of ball height (early, late).
@export var press_early: float = 18.0
@export var press_late: float = 3.0
## Chance the front player goes up to block when the other team sets near the net,
## and its delay after the hitter leaves the ground.
@export var block_chance: float = 0.5
@export var block_delay: float = 0.08
## Random error on that timing, up to this many seconds early or late.
@export var block_timing_error: float = 0.1
## Chance it throws a dive for a low ball that's getting away (decided once per flight).
@export var dive_chance: float = 0.35
## 1 = always smashes into the most open court; lower = picks its line with more guesswork.
@export var shot_choice: float = 1.0
## Jump take-off speed relative to the base (Castro, 22 Dec: on Fàcil only Roc and Teo get the
## higher jump; on Normal and Difícil everyone jumps equally high).
@export var jump_scale: float = 1.0
## Chance of a power serve instead of a safe one.
@export var power_serve_chance: float = 0.2


## This level made 'step' better (0.02 = 2%): quicker to react, fewer misreads and mistimed presses,
## more blocks and dives. Castro (24 Dec): opponents 2% better at each stage from Puiggròs, on top of
## their rising attributes. Jump height is left alone (on Normal and Difícil everyone jumps the same).
func improved(step: float) -> AISkill:
	if step <= 0.0:
		return self
	var s: AISkill = duplicate()
	var k := 1.0 + step
	s.reaction = reaction / k
	s.read_error = read_error / k
	s.press_early = press_early / k
	s.press_late = press_late / k
	s.block_timing_error = block_timing_error / k
	s.block_delay = block_delay / k
	s.block_chance = minf(block_chance * k, 1.0)
	s.dive_chance = minf(dive_chance * k, 1.0)
	return s
