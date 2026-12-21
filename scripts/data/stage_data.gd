class_name StageData
extends Resource
## One tournament stage: where it is, how it looks and who plays there.
## Stored as .tres files in res://data/stages/, named by tournament order.
## Phase 3 adds the opponent pair, music and the difficulty step.

@export var id: String = ""
@export var order: int = 1
## Key of the location name in data/text/ca.json.
@export var location_key: String = ""
## 352 x 240 scene, drawn 16 px left of the screen edge (room for the proposed camera pan).
## The current images are stand-ins made from Castro's concepts; Phase 4 replaces them.
@export var background: Texture2D
@export var ball_color: Color = Color("fbf6e6")
@export_enum("sand", "grass") var surface: String = "sand"
## Opponents' kit: three shades light to dark, and the side stripe (two shades).
@export var opponent_kit: PackedColorArray = PackedColorArray()
@export var opponent_trim: PackedColorArray = PackedColorArray()
@export var opponent_sunglasses: bool = false
