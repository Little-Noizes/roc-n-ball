class_name CharacterProfile
extends Resource
## A character: name, look and attributes. Stored as .tres files in res://data/characters/.
## Attributes are 1 to 10. Phase 1 uses names and colours only; attributes start to act in Phase 2.

@export var id: String = ""
@export var display_name: String = ""
## Catalan personal article before the name: "EN" (en Pol) or "LA" (la Marta).
@export var article: String = "EN"
@export_group("Look (placeholder art)")
@export var kit_color: Color = Color("1d2b5a")
@export var kit_trim: Color = Color.WHITE
@export var skin_color: Color = Color("e0a878")
@export var hair_color: Color = Color("f2d35a")
@export var long_hair: bool = false
@export var sunglasses: bool = false
## Extra height in px over the standard 46 px body (Laura +4, "the tallest player"). Raises the hands,
## the contact sweet spots, the block and the body box with the sprite, so play matches the picture.
@export var height_bonus: int = 0
## Can be picked as Roc's partner in the menu (Phase 3). Teo is the default partner.
@export var partner_selectable: bool = false
@export_group("Sprites")
## Sprite set in res://data/sprites/ (see tools/sprites/): Roc's body and moves with this character's head.
@export var sprite_set: String = "roc"
## Colour ramps, light to dark: hair and skin four shades, home kit three, side stripe two.
## Opponents wear the stage's kit instead of their home kit.
@export var hair_ramp: PackedColorArray = PackedColorArray()
@export var skin_ramp: PackedColorArray = PackedColorArray()
@export var kit_ramp: PackedColorArray = PackedColorArray()
@export var trim_ramp: PackedColorArray = PackedColorArray()
@export_group("Attributes")
@export_range(1, 10) var velocitat: int = 5
@export_range(1, 10) var salt: int = 5
@export_range(1, 10) var potencia: int = 5
@export_range(1, 10) var defensa: int = 5
