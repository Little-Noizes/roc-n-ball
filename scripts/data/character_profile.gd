class_name CharacterProfile
extends Resource
## A character: name, look and attributes. Stored as .tres files in res://data/characters/.
## Attributes are 1 to 10. Phase 1 uses names and colours only; attributes start to act in Phase 2.

@export var id: String = ""
@export var display_name: String = ""
@export_group("Look (placeholder art)")
@export var kit_color: Color = Color("1d2b5a")
@export var kit_trim: Color = Color.WHITE
@export var skin_color: Color = Color("e0a878")
@export var hair_color: Color = Color("f2d35a")
@export var long_hair: bool = false
@export var sunglasses: bool = false
@export_group("Attributes")
@export_range(1, 10) var velocitat: int = 5
@export_range(1, 10) var salt: int = 5
@export_range(1, 10) var potencia: int = 5
@export_range(1, 10) var defensa: int = 5
