from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.comments import Comment

F = "Arial"
def font(**k): return Font(name=F, size=k.pop("size", 10), **k)
BLUE = "0000FF"; YELLOW = PatternFill("solid", fgColor="FFFF00"); GREY = PatternFill("solid", fgColor="E7E6E6")
HEAD = PatternFill("solid", fgColor="1E3A6E"); KEY = PatternFill("solid", fgColor="FCE4D6")
thin = Side(style="thin", color="BFBFBF"); BOX = Border(left=thin, right=thin, top=thin, bottom=thin)

wb = Workbook()

# ---------------------------------------------------------------- How it works (constants first, referenced by formulas)
hw = wb.active; hw.title = "How it works"
consts = [
    ("Run speed per attribute point", 0.03, "0%", "attr_run in data/tuning.tres"),
    ("Jump take-off speed per point", 0.02, "0%", "attr_jump in data/tuning.tres"),
    ("Smash and power-serve speed per point", 0.04, "0%", "attr_power in data/tuning.tres"),
    ("Pass and set error change per point", 0.06, "0%", "attr_defence in data/tuning.tres (error never below 50% or above 150%)"),
    ("Jump peak at Salt 5 (px)", 40, "0", "jump_speed 276 px/s; the net tape is just below this"),
    ("Average value", 5, "0", "An attribute of 5 gives the standard speed, jump, power and accuracy"),
]
hw["A1"] = "ROC N' BALL: how the attributes work"; hw["A1"].font = font(bold=True, size=14)
hw["A3"] = "Game constants (from the code; change them in the game, not here)"; hw["A3"].font = font(bold=True)
for c, h in zip("ABC", ["Constant", "Value", "Source"]):
    hw[f"{c}4"] = h; hw[f"{c}4"].font = font(bold=True, color="FFFFFF"); hw[f"{c}4"].fill = HEAD
for i, (lab, val, fmt, src) in enumerate(consts):
    r = 5 + i
    hw[f"A{r}"] = lab; hw[f"B{r}"] = val; hw[f"B{r}"].number_format = fmt; hw[f"C{r}"] = src
    for c in "ABC": hw[f"{c}{r}"].font = font(); hw[f"{c}{r}"].border = BOX
RUN, JUMP, POW, DEF, PEAK, BASE = ("'How it works'!$B$%d" % r for r in range(5, 11))

rules = [
    "Rules (as agreed 23 Dec 2026)",
    "1. Roc is always the player.",
    "2. His partner is Teo by default. Any character marked Yes on the Characters sheet can be picked instead.",
    "3. Bruce and Jess play only the Melbourne final and can't be picked as partner.",
    "4. If you pick a stage character as partner (for example Pol), Teo takes their place at their stage (Barceloneta),",
    "    with their attributes and the stage kit, so that stage is no easier or harder than before.",
    "5. Attributes are whole numbers from 1 to 10. 5 is average. Each point above or below 5 changes:",
    "    Velocitat: run speed. Salt: jump height. Potència: smash and power-serve speed. Defensa: how far passes, sets and returns miss.",
    "6. The opponents' AI level (Fàcil, Normal, Difícil) is separate from these attributes: it sets how fast and how well they read the ball.",
    "",
    "Still to confirm with Castro",
    "- Points budget when setting Roc's and Teo's attributes: Fàcil no limit (agreed). Normal and Difícil: same budget for both, Claude proposes 24 and 20.",
    "   Does that still apply now that each character's values are set in this sheet?",
    "- Laia, Pau, Bep and Aina: pickable as partner or not (marked 'To decide').",
]
for i, t in enumerate(rules):
    c = hw[f"A{13 + i}"]; c.value = t
    c.font = font(bold=t in (rules[0], "Still to confirm with Castro"))
hw.column_dimensions["A"].width = 44; hw.column_dimensions["B"].width = 10; hw.column_dimensions["C"].width = 70

# ---------------------------------------------------------------- Characters (inputs)
ch = wb.create_sheet("Characters", 0)
ch["A1"] = "ROC N' BALL: character attributes"; ch["A1"].font = font(bold=True, size=14)
ch["A2"] = ("Castro's values, 23 Dec 2026. Edit the yellow cells only: 'Selectable as partner' and the four attributes (whole numbers 1 to 10; 5 = average). "
            "The prefilled numbers are the values in the game now. Grey cells are fixed; the right-hand columns work out the effect in play.")
ch["A2"].font = font(italic=True); ch["A2"].alignment = Alignment(wrap_text=True, vertical="top")
ch.merge_cells("A2:N2"); ch.row_dimensions[2].height = 30
heads = ["Character", "Plays at", "Role", "Selectable as partner", "Velocitat", "Salt", "Potència", "Defensa", "Total points",
         "Run speed vs Roc", "Jump peak (px)", "Smash speed vs Roc", "Pass error vs Roc", "Looks (in the game now)"]
for j, h in enumerate(heads):
    c = ch.cell(row=4, column=j + 1, value=h)
    c.font = font(bold=True, color="FFFFFF"); c.fill = HEAD; c.border = BOX
    c.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
ch.row_dimensions[4].height = 30
rows = [
    ("ROC", "Your team", "Player (always)", "n/a", (8, 8, 7, 7), "Long curly blond hair, light skin"),
    ("TEO", "Your team", "Partner (default)", "Yes (default)", (7, 7, 7, 7), "Long straight chestnut hair, olive skin"),
    ("LAIA", "1 Puiggròs", "Opponent", "Yes", (6, 4, 3, 5), "Long dark brown hair, olive skin"),
    ("PAU", "1 Puiggròs", "Opponent", "Yes", (3, 5, 6, 4), "Short black hair, tan skin"),
    ("RIBA", "2 El Masnou", "Opponent", "Yes", (4, 6, 6, 4), "Near-bald grey hair, olive skin"),
    ("LAURA", "2 El Masnou", "Opponent", "Yes", (6, 4, 4, 6), "Long curly grey hair, tanned skin, the tallest player (4 px taller)"),
    ("BEP", "3 Menorca", "Opponent", "Yes", (4, 5, 5, 7), "Short black hair, tan skin"),
    ("AINA", "3 Menorca", "Opponent", "Yes", (6, 6, 4, 5), "Medium ginger hair, tan skin"),
    ("POL", "4 Barceloneta", "Opponent", "Yes", (5, 6, 7, 4), "Near-bald dark brown hair, brown skin"),
    ("MARTA", "4 Barceloneta", "Opponent", "Yes", (6, 5, 5, 6), "Long black hair, tan skin"),
    ("BRUCE", "5 Melbourne (final)", "Final opponent", "No (final only)", (6, 7, 7, 4), "Short blond hair, tan skin, sunglasses"),
    ("JESS", "5 Melbourne (final)", "Final opponent", "No (final only)", (7, 5, 5, 7), "Long platinum hair, very tanned skin, sunglasses"),
]
dv_attr = DataValidation(type="whole", operator="between", formula1="1", formula2="10", allow_blank=False,
                         showErrorMessage=True, errorTitle="1 to 10", error="Attributes are whole numbers from 1 to 10.")
dv_sel = DataValidation(type="list", formula1='"Yes,No,To decide"', allow_blank=False)
ch.add_data_validation(dv_attr); ch.add_data_validation(dv_sel)
for i, (name, stage, role, sel, attrs, looks) in enumerate(rows):
    r = 5 + i
    vals = [name, stage, role, sel, *attrs]
    for j, v in enumerate(vals):
        c = ch.cell(row=r, column=j + 1, value=v); c.font = font(); c.border = BOX
    ch[f"A{r}"].font = font(bold=True)
    editable_sel = name not in ("ROC", "TEO", "BRUCE", "JESS")
    for col in "BC": ch[f"{col}{r}"].fill = GREY
    if editable_sel:
        ch[f"D{r}"].fill = YELLOW; ch[f"D{r}"].font = font(color=BLUE); dv_sel.add(f"D{r}")
    else:
        ch[f"D{r}"].fill = GREY
    for col in "EFGH":
        c = ch[f"{col}{r}"]; c.fill = YELLOW; c.font = font(color=BLUE); c.alignment = Alignment(horizontal="center")
        dv_attr.add(f"{col}{r}")
    f = {
        "I": f"=SUM(E{r}:H{r})",
        "J": f"=(1+(E{r}-{BASE})*{RUN})/(1+($E$5-{BASE})*{RUN})",
        "K": f"={PEAK}*(1+(F{r}-{BASE})*{JUMP})^2",
        "L": f"=(1+(G{r}-{BASE})*{POW})/(1+($G$5-{BASE})*{POW})",
        "M": f"=MAX(0.5,MIN(1.5,1-(H{r}-{BASE})*{DEF}))/MAX(0.5,MIN(1.5,1-($H$5-{BASE})*{DEF}))",
    }
    fmts = {"I": "0", "J": "0%", "K": "0.0", "L": "0%", "M": "0%"}
    for col, fx in f.items():
        c = ch[f"{col}{r}"]; c.value = fx; c.number_format = fmts[col]; c.font = font(); c.border = BOX
        c.alignment = Alignment(horizontal="center")
    ch[f"N{r}"] = looks; ch[f"N{r}"].font = font(); ch[f"N{r}"].border = BOX; ch[f"N{r}"].fill = GREY
    if name in ("POL", "MARTA", "RIBA", "LAURA"):
        ch[f"A{r}"].fill = KEY
end = 5 + len(rows) - 1
ch[f"A{end + 2}"] = "Notes"; ch[f"A{end + 2}"].font = font(bold=True)
notes = [
    "Pol, Marta, Riba and Laura (shaded name) are the four you asked for. The others are here so every character's values sit in one place.",
    "The three 'vs Roc' columns compare each character with Roc's row, so Roc is always 100% whatever values you give him. Above 100% = better than Roc, except Pass error, where lower is better (90% = misses 10% less than Roc).",
    "Jump peak is in pixels: Salt 5 jumps about 40 px, just above the net tape.",
    "Teo is 7/7/7/7 because on 22 Dec he was made 'overall better'. Set him to whatever you like.",
    "Fàcil opponents also jump lower (about 31 px) whatever their Salt; on Normal and Difícil they jump as their Salt says.",
]
for k, t in enumerate(notes):
    ch[f"A{end + 3 + k}"] = t; ch[f"A{end + 3 + k}"].font = font()
ch[f"I4"].comment = Comment("Sum of the four attributes. Roc 20, Teo 28 now.", "Claude")
ch["K4"].comment = Comment("Jump height grows with the square of take-off speed: 40 px x (1 + (Salt - 5) x 2%)^2.", "Claude")
ch["M4"].comment = Comment("How far a pass, set or return misses its target compared with Roc. Lower is better; limited to 50%-150% in the game.", "Claude")
ch["J4"].comment = Comment("Compared with Roc's row: Roc is always 100%.", "Claude")
ch["L4"].comment = Comment("Smash and power-serve speed compared with Roc's row: Roc is always 100%.", "Claude")
widths = {"A": 11, "B": 18, "C": 17, "D": 14, "E": 10, "F": 8, "G": 10, "H": 10, "I": 9, "J": 11, "K": 10, "L": 11, "M": 11, "N": 42}
for k, v in widths.items(): ch.column_dimensions[k].width = v
ch.freeze_panes = "B5"

# ---------------------------------------------------------------- Stages (balance check)
st = wb.create_sheet("Stages", 1)
st["A1"] = "ROC N' BALL: stage balance"; st["A1"].font = font(bold=True, size=14)
st["A2"] = "Worked out from the Characters sheet. Pair total against Roc and his partner (Teo by default)."; st["A2"].font = font(italic=True)
sh = ["Stage", "Opponent 1", "Opponent 2", "Opponent 1 points", "Opponent 2 points", "Pair total", "Roc + Teo", "Your team minus pair"]
for j, h in enumerate(sh):
    c = st.cell(row=4, column=j + 1, value=h); c.font = font(bold=True, color="FFFFFF"); c.fill = HEAD; c.border = BOX
    c.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
st.row_dimensions[4].height = 30
stages = [("1 Puiggròs", "LAIA", "PAU"), ("2 El Masnou", "RIBA", "LAURA"), ("3 Menorca", "BEP", "AINA"),
          ("4 Barceloneta", "POL", "MARTA"), ("5 Melbourne (final)", "BRUCE", "JESS")]
look = lambda cell: f"=INDEX(Characters!$I$5:$I${end},MATCH({cell},Characters!$A$5:$A${end},0))"
for i, (s, a, b) in enumerate(stages):
    r = 5 + i
    st[f"A{r}"] = s; st[f"B{r}"] = a; st[f"C{r}"] = b
    st[f"D{r}"] = look(f"B{r}"); st[f"E{r}"] = look(f"C{r}")
    st[f"F{r}"] = f"=D{r}+E{r}"
    st[f"G{r}"] = f"=INDEX(Characters!$I$5:$I${end},MATCH(\"ROC\",Characters!$A$5:$A${end},0))+INDEX(Characters!$I$5:$I${end},MATCH(\"TEO\",Characters!$A$5:$A${end},0))"
    st[f"H{r}"] = f"=G{r}-F{r}"; st[f"H{r}"].number_format = "+0;-0;0"
    for col in "ABCDEFGH":
        c = st[f"{col}{r}"]; c.font = font(); c.border = BOX
        if col not in "A": c.alignment = Alignment(horizontal="center")
st["A11"] = "Swap rule: if you pick a stage character as partner, Teo takes their place at that stage with their attributes and the stage kit, so the pair total there doesn't change."
st["A11"].font = font()
for k, v in {"A": 20, "B": 12, "C": 12, "D": 11, "E": 11, "F": 10, "G": 10, "H": 12}.items(): st.column_dimensions[k].width = v

for ws in wb.worksheets:
    ws.sheet_view.showGridLines = False
wb.save("design/RocNBall-Character-Attributes-v3.xlsx")
print("saved")
