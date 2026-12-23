class_name StageData
extends Resource
## One tournament stage: where it is, how it looks and who plays there.
## Stored as .tres files in res://data/stages/, named by tournament order.
## Phase 3 adds music and the difficulty step.

@export var id: String = ""
@export var order: int = 1
## Key of the location name in data/text/ca.json.
@export var location_key: String = ""
## 352 x 240 scene, drawn 16 px left of the screen edge (room for the proposed camera pan).
## The current images are stand-ins made from Castro's concepts; Phase 4 replaces them.
@export var background: Texture2D
@export var ball_color: Color = Color("fbf6e6")
@export_enum("sand", "grass") var surface: String = "sand"
## The pair who play here (Castro, 22 Dec): Laia i Pau, Riba i Laura, Bep i Aina, Pol i Marta, Bruce and Jess.
@export var opponent_1: CharacterProfile
@export var opponent_2: CharacterProfile
## Opponents' kit: three shades light to dark, and the side stripe (two shades).
@export var opponent_kit: PackedColorArray = PackedColorArray()
@export var opponent_trim: PackedColorArray = PackedColorArray()
@export var opponent_sunglasses: bool = false
## How much better the opponents' AI plays here than the chosen level (0.02 = 2%). Castro, 24 Dec:
## +2% per stage from Puiggròs (0, 2, 4, 6, 8%).
@export var ai_step: float = 0.0
