from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter

F = 'Arial'
H = Font(name=F, bold=True, color='FFFFFF', size=10)
B = Font(name=F, size=10)
BB = Font(name=F, size=10, bold=True)
TITLE = Font(name=F, size=14, bold=True)
HEAD_FILL = PatternFill('solid', fgColor='1F2A5A')
GROUP_FILL = {'Music': 'DCE6F7', 'Jingle': 'E8E0F5', 'Effect': 'F4F4F4', 'Stage sound': 'E2F2E2', 'Voice': 'FCEBD9'}
EDIT = PatternFill('solid', fgColor='FFFF00')
thin = Side(style='thin', color='BBBBBB')
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
WRAP = Alignment(wrap_text=True, vertical='top')

OGG_ST = 'OGG, stereo, 44.1 kHz'
WAV_M = 'WAV 16-bit, mono, 44.1 kHz'
# group, file, what, where / when, style or reference, target s, min s, max s, loops, format, priority, notes
ROWS = [
 ('Music', 'music_title.ogg', 'Title and menu theme', 'Title, main menu, level, partner, route, controls, credits', 'Catchy 1987 arcade theme with a Mediterranean feel', 75, 60, 90, 'Yes', OGG_ST, 'Must', 'Starts when the intro ends or is skipped'),
 ('Music', 'music_intro.ogg', 'Music under the intro video', 'Intro video (silent now), 14.0 s', 'Builds up to the title', 14, 14, 14, 'No', OGG_ST, 'Nice', 'Exactly 14.0 s so it ends as the title appears'),
 ('Music', 'music_puiggros.ogg', 'Stage 1 match music', 'Every match at Puiggròs', 'Style to decide (suggestion: festa major, gralla and drums over an arcade beat)', 90, 60, 120, 'Yes', OGG_ST, 'Must', 'A match lasts 3 to 6 minutes, so the loop repeats'),
 ('Music', 'music_masnou.ogg', 'Stage 2 match music', 'Every match at El Masnou', 'Ska', 90, 60, 120, 'Yes', OGG_ST, 'Must', ''),
 ('Music', 'music_menorca.ogg', 'Stage 3 match music', 'Every match in Menorca', 'House', 90, 60, 120, 'Yes', OGG_ST, 'Must', ''),
 ('Music', 'music_barceloneta.ogg', 'Stage 4 match music', 'Every match at the Barceloneta', 'Rumba catalana', 90, 60, 120, 'Yes', OGG_ST, 'Must', ''),
 ('Music', 'music_melbourne.ogg', 'Final match music', 'The secret final in Melbourne', 'Rock', 90, 60, 120, 'Yes', OGG_ST, 'Must', ''),
 ('Music', 'music_champions.ogg', 'Tournament victory', 'CAMPIONS! page after winning the final', 'Big, happy fanfare that settles into a loop', 30, 20, 45, 'Yes', OGG_ST, 'Must', 'Plays until Enter is pressed'),
 ('Jingle', 'jingle_vs.ogg', 'Match about to start', 'VS screen before each match', 'Short sting', 3, 2, 4, 'No', OGG_ST, 'Must', ''),
 ('Jingle', 'jingle_match_win.ogg', 'Match won', 'VICTÒRIA! after the last point', 'Short fanfare', 4, 3, 5, 'No', OGG_ST, 'Must', 'Stage music stops before it'),
 ('Jingle', 'jingle_match_lose.ogg', 'Match lost', 'DERROTA after the last point', 'Short, a bit sad but funny', 3, 3, 4, 'No', OGG_ST, 'Must', ''),
 ('Jingle', 'jingle_stage_won.ogg', 'Next stage on the route', 'Route page after a win (GUANYAT!)', 'Short, rising', 3, 2, 3, 'No', OGG_ST, 'Must', ''),
 ('Jingle', 'jingle_melbourne_unlock.ogg', 'Secret final unlocked', 'FINAL SECRETA! reveal', 'Mysterious then triumphant', 6, 5, 8, 'No', OGG_ST, 'Must', ''),
 ('Jingle', 'jingle_tournament_lost.ogg', 'Back to Puiggròs', 'Defeat page after losing a match', 'Short', 3, 3, 4, 'No', OGG_ST, 'Nice', 'If not supplied, the match-lost jingle is reused'),
 ('Jingle', 'jingle_match_point.ogg', 'Match point celebration', 'The high-five celebration (to confirm when)', 'Short sting', 2, 1.5, 3, 'No', OGG_ST, 'Must', 'Plays with the high-five clap'),
 ('Effect', 'sfx_menu_move.wav', 'Cursor moves', 'Up and down, left and right in every menu', 'Short blip', 0.1, 0.05, 0.2, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_menu_select.wav', 'Choice confirmed', 'Enter in menus', 'Bright blip', 0.3, 0.2, 0.5, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_menu_back.wav', 'Back', 'Esc in menus', 'Lower blip', 0.25, 0.15, 0.4, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_press_start.wav', 'Game start', 'PREM ENTER on the title', 'Coin-in style', 0.8, 0.5, 1.2, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_serve_safe.wav', 'Safe serve', 'Z serve', 'Soft hand on ball', 0.3, 0.2, 0.4, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_serve_power.wav', 'Power serve', 'X serve', 'Hard hit', 0.4, 0.3, 0.5, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_bump.wav', 'Pass (bump)', 'Forearm pass', 'Dull thump', 0.25, 0.15, 0.3, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_set.wav', 'Set', 'Finger set', 'Light tap', 0.2, 0.15, 0.25, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_spike.wav', 'Smash', 'Spike (X)', 'Big crack', 0.4, 0.3, 0.5, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_block.wav', 'Block', 'Ball off raised hands (BLOQUEIG!)', 'Slap', 0.3, 0.2, 0.4, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_ball_sand.wav', 'Ball lands in sand', 'Four beach stages', 'Soft thud with sand spray', 0.4, 0.3, 0.5, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_ball_grass.wav', 'Ball lands on grass', 'Puiggròs', 'Duller thud', 0.4, 0.3, 0.5, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_ball_net.wav', 'Ball hits the net', 'Net and tape', 'Net rattle', 0.5, 0.3, 0.6, 'No', WAV_M, 'Must', 'Also used for TOC DE XARXA'),
 ('Effect', 'sfx_jump.wav', 'Jump', 'Any player jumps', 'Quick whoosh', 0.2, 0.15, 0.3, 'No', WAV_M, 'Nice', 'Plays often, so keep it quiet'),
 ('Effect', 'sfx_land.wav', 'Landing', 'Player lands', 'Soft sand step', 0.2, 0.15, 0.3, 'No', WAV_M, 'Nice', ''),
 ('Effect', 'sfx_dive.wav', 'Dive', 'Dive along the sand', 'Sand slide', 0.6, 0.4, 0.8, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_whistle.wav', 'Referee whistle', 'Faults: DOBLES, QUATRE TOCS, TOC DE XARXA, FALTA DE SERVEI', 'Short whistle', 0.7, 0.5, 1.0, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_point_won.wav', 'Our point', 'PUNT! for Roc\'s team', 'Happy chime', 0.7, 0.5, 1.0, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_point_lost.wav', 'Their point', 'PUNT! for the rivals', 'Flatter chime', 0.7, 0.5, 1.0, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_out.wav', 'Ball out', 'FORA!', 'Buzzer', 0.5, 0.3, 0.7, 'No', WAV_M, 'Nice', 'If not supplied, the whistle is used'),
 ('Effect', 'sfx_pause.wav', 'Pause', 'Esc during a match', 'Blip', 0.3, 0.2, 0.4, 'No', WAV_M, 'Nice', ''),
 ('Effect', 'sfx_high_five.wav', 'High-five clap', 'Match point celebration', 'Two hands clapping', 0.4, 0.3, 0.5, 'No', WAV_M, 'Must', ''),
 ('Effect', 'sfx_applause.wav', 'Spectators clap', 'After a match win', 'Small beach crowd', 3, 2, 4, 'No', OGG_ST, 'Nice', ''),
 ('Stage sound', 'amb_puiggros.ogg', 'Countryside background', 'Under every Puiggròs match', 'Birds, swallows, cicadas, breeze in the trees', 45, 30, 60, 'Yes', OGG_ST, 'Must', 'Quiet, under the music'),
 ('Stage sound', 'sfx_tractor.ogg', 'Tractor engine', 'Puiggròs: the tractor crosses the field', 'Old diesel tractor at steady speed', 6, 4, 8, 'Yes', OGG_ST, 'Must', 'On screen 36 s of every 58 s; the game fades and pans the loop with the tractor'),
 ('Stage sound', 'amb_masnou.ogg', 'Seaside town background', 'Under every El Masnou match', 'Small waves, distant town, a few gulls', 45, 30, 60, 'Yes', OGG_ST, 'Must', ''),
 ('Stage sound', 'sfx_train.ogg', 'Train passing', 'El Masnou: the coast train', 'Train approaching, passing, fading (rails, horn optional)', 10, 8, 12, 'No', OGG_ST, 'Must', 'Twice every 80 s (out and back); about 8 s on screen each time'),
 ('Stage sound', 'amb_menorca.ogg', 'Cala background', 'Under every Menorca match', 'Waves in a rocky cove and seagulls', 45, 30, 60, 'Yes', OGG_ST, 'Must', ''),
 ('Stage sound', 'amb_barceloneta.ogg', 'City beach background', 'Under every Barceloneta match', 'Waves and a soft city traffic hum', 45, 30, 60, 'Yes', OGG_ST, 'Must', 'Evening (blue hour) mood'),
 ('Stage sound', 'sfx_cable_car.ogg', 'Cable car creak', 'Barceloneta: the cabin moving', 'Gentle creak and hum', 4, 3, 6, 'No', OGG_ST, 'Nice', 'The cabin moves on an 82 s cycle'),
 ('Stage sound', 'amb_melbourne.ogg', 'Brighton beach background', 'Under the Melbourne final', 'Waves, wind and gulls', 45, 30, 60, 'Yes', OGG_ST, 'Must', ''),
 ('Stage sound', 'sfx_kangaroo_hop.wav', 'Kangaroo hop', 'Melbourne: a kangaroo hopping along the beach (new background animation)', 'One soft thump per hop', 0.3, 0.2, 0.4, 'No', WAV_M, 'Must', 'The game repeats it on every hop'),
]
CALLS = ['PUNT!', 'FORA!', 'XARXA!', 'DOBLES!', 'QUATRE TOCS!', 'TOC DE XARXA!', 'FALTA DE SERVEI!', 'BLOQUEIG!', 'VICTÒRIA!', 'DERROTA']
for c in CALLS:
    fn = 'voice_' + c.lower().replace('!', '').replace(' ', '_').replace('ò', 'o') + '.wav'
    ROWS.append(('Voice', fn, f'Announcer: "{c.capitalize()}"', f'With the {c} call on screen', 'Arcade announcer voice, in Catalan', 0.8, 0.5, 1.2, 'No', WAV_M, 'Nice', 'Optional: the calls work without voices'))

wb = Workbook()
# ---------------- Read me
rm = wb.active; rm.title = 'Read me'
lines = [
 ("ROC N' BALL: music and sound list (v1, 24 Dec 2026)", TITLE),
 ('', B),
 ('What this is', BB),
 ('Every music track, jingle, effect and stage sound the game will play, with the length to aim for. Tab "Sound list" has one row per file; tab "Summary" adds them up.', B),
 ('', B),
 ('What to fill in (yellow cells on "Sound list")', BB),
 ('Status: pick To do, In progress, Supplied or Not needed. Your file: the name of the file you send, if different. Your notes: anything for Claude.', B),
 ('Example: Status "Supplied", Your file "masnou_ska_v2.ogg", Your notes "loop starts at bar 2".', B),
 ('', B),
 ('Formats', BB),
 ('Music, jingles and stage sounds: OGG Vorbis, stereo, 44.1 kHz (WAV is fine too; Claude converts).', B),
 ('Effects and voices: WAV, 16-bit, mono, 44.1 kHz.', B),
 ('', B),
 ('Loops ("Loops" = Yes)', BB),
 ('Must loop without a gap: no fade in or out, no silence at the start or end, and the end must lead straight back into the start. If you prefer an intro bar before the loop, tell Claude where the loop starts (in seconds).', B),
 ('', B),
 ('Levels', BB),
 ('Keep the files at similar loudness, peaks below 0 dBFS. Claude sets the final balance in the game (music, stage sounds under it, effects on top).', B),
 ('', B),
 ('Lengths', BB),
 ('"Target" is the length to aim for; anything between "Min" and "Max" works. Effects are in seconds and are short on purpose.', B),
 ('', B),
 ('Priority', BB),
 ('Must = needed for the game to feel finished. Nice = optional; the game works without it (the Notes say what is used instead).', B),
 ('', B),
 ('Original audio only', BB),
 ('Everything must be original (no existing songs or recordings), as the brief says. The game loads every file by name from a data file, so any track can be swapped later without changing the code.', B),
]
for i, (t, f) in enumerate(lines, 1):
    c = rm.cell(row=i, column=1, value=t); c.font = f; c.alignment = Alignment(wrap_text=True, vertical='top')
rm.column_dimensions['A'].width = 110

# ---------------- Sound list
ws = wb.create_sheet('Sound list')
heads = ['#', 'Group', 'File name', 'What it is', 'Where / when it plays', 'Style or reference', 'Target (s)', 'Min (s)', 'Max (s)',
         'Loops', 'Format', 'Priority', 'Notes', 'Status', 'Your file', 'Your notes']
widths = [5, 12, 28, 26, 38, 42, 10, 9, 9, 8, 24, 9, 44, 13, 24, 30]
for j, (h, w) in enumerate(zip(heads, widths), 1):
    c = ws.cell(row=1, column=j, value=h); c.font = H; c.fill = HEAD_FILL; c.alignment = Alignment(wrap_text=True, vertical='center'); c.border = BOX
    ws.column_dimensions[get_column_letter(j)].width = w
ws.row_dimensions[1].height = 30
dv = DataValidation(type='list', formula1='"To do,In progress,Supplied,Not needed"', allow_blank=True)
ws.add_data_validation(dv)
for i, r in enumerate(ROWS, 2):
    vals = [i - 1] + list(r) + ['To do', '', '']
    for j, v in enumerate(vals, 1):
        c = ws.cell(row=i, column=j, value=v); c.font = B; c.alignment = WRAP; c.border = BOX
        if j <= 13:
            c.fill = PatternFill('solid', fgColor=GROUP_FILL[r[0]])
        else:
            c.fill = EDIT
        if j in (7, 8, 9):
            c.number_format = '0.0#'
    dv.add(f'N{i}')
last = len(ROWS) + 1
ws.freeze_panes = 'D2'
ws.auto_filter.ref = f'A1:P{last}'

# ---------------- Summary
sm = wb.create_sheet('Summary')
sm['A1'] = 'Summary'; sm['A1'].font = TITLE
hdr = ['Group', 'Files', 'Must', 'Nice', 'Supplied', 'Target total (s)', 'Target total (min)']
for j, h in enumerate(hdr, 1):
    c = sm.cell(row=3, column=j, value=h); c.font = H; c.fill = HEAD_FILL; c.border = BOX; c.alignment = Alignment(wrap_text=True)
groups = ['Music', 'Jingle', 'Effect', 'Stage sound', 'Voice']
L = "'Sound list'!"
for k, g in enumerate(groups, 4):
    sm.cell(row=k, column=1, value=g)
    sm.cell(row=k, column=2, value=f'=COUNTIF({L}$B$2:$B${last},A{k})')
    sm.cell(row=k, column=3, value=f'=COUNTIFS({L}$B$2:$B${last},A{k},{L}$L$2:$L${last},"Must")')
    sm.cell(row=k, column=4, value=f'=COUNTIFS({L}$B$2:$B${last},A{k},{L}$L$2:$L${last},"Nice")')
    sm.cell(row=k, column=5, value=f'=COUNTIFS({L}$B$2:$B${last},A{k},{L}$N$2:$N${last},"Supplied")')
    sm.cell(row=k, column=6, value=f'=SUMIF({L}$B$2:$B${last},A{k},{L}$G$2:$G${last})')
    sm.cell(row=k, column=7, value=f'=F{k}/60')
tot = 4 + len(groups)
sm.cell(row=tot, column=1, value='Total')
for j, col in ((2, 'B'), (3, 'C'), (4, 'D'), (5, 'E'), (6, 'F'), (7, 'G')):
    sm.cell(row=tot, column=j, value=f'=SUM({col}4:{col}{tot - 1})')
for r in range(4, tot + 1):
    for j in range(1, 8):
        c = sm.cell(row=r, column=j); c.font = BB if r == tot else B; c.border = BOX
        if j == 6: c.number_format = '0.0'
        if j == 7: c.number_format = '0.0'
sm.cell(row=tot + 2, column=1, value='Music to compose (Must, loops and fanfares)').font = BB
sm.cell(row=tot + 2, column=6, value=f'=SUMIFS({L}$G$2:$G${last},{L}$B$2:$B${last},"Music",{L}$L$2:$L${last},"Must")').number_format = '0.0'
sm.cell(row=tot + 2, column=7, value=f'=F{tot + 2}/60').number_format = '0.0'
sm.cell(row=tot + 3, column=1, value='Files still to do').font = BB
sm.cell(row=tot + 3, column=2, value=f'=COUNTIF({L}$N$2:$N${last},"To do")+COUNTIF({L}$N$2:$N${last},"In progress")')
sm.cell(row=tot + 5, column=1, value='Totals add up the Target column. Loops play over and over in the game, so a 90 s loop covers a whole match.').font = Font(name=F, size=9, italic=True)
for r in range(tot + 2, tot + 4):
    for j in range(1, 8): sm.cell(row=r, column=j).font = BB if j == 1 else B
for col, w in zip('ABCDEFG', [40, 8, 8, 8, 10, 16, 18]):
    sm.column_dimensions[col].width = w
wb.move_sheet('Summary', offset=-1)
out = '/home/claude/out/RocNBall-Sound-List-v1.xlsx'
wb.save(out); print(out, len(ROWS), 'rows')
