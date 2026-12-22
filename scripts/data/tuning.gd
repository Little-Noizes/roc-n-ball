class_name Tuning
extends Resource
## Every gameplay constant in one place, loaded from res://data/tuning.tres.
## Units: pixels and seconds. "Height" (h) is measured up from the sand.
## Screen space is 320 x 240; the sand line where feet stand is ground_y.

@export_group("Court")
## Screen row of the line the players stand on (the middle of the court's depth).
@export var ground_y: float = 194.0
## Drawing only (gameplay stays on one line): half the court's depth on screen, how much wider the
## near side looks than the far side, and how far the net leans to show it in perspective.
@export var court_depth: float = 40.0
@export var court_perspective: float = 0.12
@export var net_skew: float = 8.0
@export var net_x: float = 160.0
@export var net_height: float = 60.0
@export var court_left: float = 32.0
@export var court_right: float = 288.0
@export var world_left: float = 4.0
@export var world_right: float = 316.0

@export_group("Ball")
@export var ball_radius: float = 5.0
@export var gravity: float = 320.0
## Linear air drag, 1/s. Small, so the ball floats a little like a real volleyball.
@export var air_drag: float = 0.15
@export var net_restitution: float = 0.3
@export var tape_restitution: float = 0.45
@export var sand_restitution: float = 0.3
@export var body_restitution: float = 0.3
## Random sideways kick (px/s) when the ball hits a body.
@export var body_scatter: float = 60.0

@export_group("Player")
@export var player_height: float = 46.0
@export var player_half_width: float = 6.0
@export var run_speed: float = 95.0
@export var ground_accel: float = 750.0
@export var ground_decel: float = 1000.0
@export var air_accel: float = 260.0
@export var player_gravity: float = 900.0
@export var jump_speed: float = 276.0
@export var land_recovery: float = 0.06
## Contact zone, relative to the feet. A press of Z or X is live for swing_time. While it is live
## and the ball is in the zone, contact happens at the best moment (when the quality stops improving),
## so pressing slightly early gives a clean hit, pressing late a worse one, too early a miss.
@export var reach_x: float = 18.0
@export var reach_low: float = 4.0
@export var reach_high: float = 64.0
## Body box for accidental contact (the ball hits a player who isn't playing it).
@export var body_half_width: float = 4.0
## Sweet spots, relative to the feet, where a contact is perfect: in front of the body for Z
## (pass, set, return), overhead for X (smash). Quality falls off over the scale distances.
@export var sweet_forward_z: float = 12.0
@export var sweet_height_z: float = 36.0
@export var sweet_forward_x: float = 6.0
@export var sweet_height_x: float = 56.0
@export var sweet_x_scale: float = 16.0
@export var sweet_h_scale: float = 30.0
@export var swing_time_z: float = 0.20
@export var swing_time_x: float = 0.16
@export var swing_cooldown: float = 0.22
@export var input_buffer: float = 0.10
## After a contact, the hitter ignores the ball for this long (no instant re-touch).
@export var hitter_ignore_time: float = 0.45

@export_group("Shots")
@export var pass_target_from_net: float = 30.0
@export var pass_target_height: float = 40.0
@export var pass_apex: float = 125.0
@export var set_target_from_net: float = 16.0
@export var set_target_height: float = 88.0
@export var set_apex: float = 138.0
@export var return_depth: float = 0.7
@export var return_apex: float = 118.0
@export var smash_time: float = 0.36
## Hard limit on ball speed after any contact (a guard; normal shots stay well under it).
@export var max_ball_speed: float = 520.0
## Fast incoming balls are harder to control: quality drops by up to fast_ball_penalty
## as the ball's horizontal speed rises from fast_ball_threshold over fast_ball_range.
@export var fast_ball_threshold: float = 100.0
@export var fast_ball_range: float = 150.0
@export var fast_ball_penalty: float = 0.85
## Playing the ball on the run is less accurate: quality drops by up to this at full speed.
@export var run_penalty: float = 0.35
@export var net_clearance: float = 4.0
## Error from a poor contact: target distance in pixels and apex fraction at quality 0.
## Error grows as (1 - quality) ^ error_curve, so clean contacts are accurate and bad ones spray.
@export var max_target_error: float = 100.0
@export var error_curve: float = 1.5
@export var max_apex_error: float = 0.25
## A poor contact also loses height: the apex drops by up to this fraction at quality 0,
## so a shanked dig comes down fast and short instead of giving the setter time.
@export var apex_loss: float = 0.6
## Share of the error that is random; the rest follows from where the ball was hit.
@export var random_error: float = 0.25
@export var safe_serve_depth: float = 0.62
@export var safe_serve_apex: float = 150.0
@export var safe_serve_error: float = 12.0
@export var power_serve_depth: float = 0.84
@export var power_serve_time: float = 0.85
@export var power_serve_error: float = 32.0

@export_group("Attributes")
## Character attributes run 1 to 10; 5 is the base. Each point away from 5 changes:
@export var attr_run: float = 0.03          ## run speed by this fraction (Velocitat)
@export var attr_jump: float = 0.02         ## jump take-off speed (Salt)
@export var attr_power: float = 0.04        ## smash and power-serve speed (Potència)
@export var attr_defence: float = 0.06      ## the miss on passes, sets and returns (Defensa)

@export_group("Faults")
## Running or drifting into the net faster than this (px/s) during a rally is a net touch.
@export var net_touch_speed: float = 60.0

## Share of the run-up speed kept at take-off.
@export var jump_carry: float = 0.55

@export_group("Block")
## A player in the air within this distance of the net has hands up: a block.
@export var block_range: float = 14.0
## Hands reach this far above the head, span this much height, and reach this far over the net.
@export var block_span: float = 12.0
@export var block_reach: float = 6.0
@export var block_depth: float = 7.0
## How much of the ball's speed comes back off the block, and how much is turned down.
@export var block_restitution: float = 0.55
@export var block_down: float = 0.5

@export_group("Dive")
## Z on a low ball just out of reach throws a dive: a burst of speed and a long reach low down.
@export var dive_speed: float = 170.0
@export var dive_time: float = 0.28
@export var dive_reach_x: float = 24.0
@export var dive_recovery: float = 0.55
## A dive can only play balls this low (px above the sand) and passes are less accurate.
@export var dive_max_height: float = 30.0
@export var dive_quality: float = 0.5

@export_group("Flow")
@export var point_pause: float = 1.8
@export var ai_serve_delay: float = 1.0
@export var ai_reaction_time: float = 0.25
## AI misreads where a fast ball will come down by up to this many pixels per 100 px/s of speed.
@export var ai_read_error: float = 6.0
@export var points_to_win: int = 11
