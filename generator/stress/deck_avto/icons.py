# -*- coding: utf-8 -*-
"""The list of icons of the deck. Run: python3 icons.py > icons.json (then render_icons.js draws them)."""
import json

NAMES = """target clock list-check users pencil message-circle focus-2 bell-off bolt heart-handshake lock player-track-next scale
report-search stopwatch moon mood-angry alert-triangle home medical-cross battery-1 clipboard-list calculator chart-line
heartbeat lungs brain wave-sine friends hand-rock gauge player-pause gas-station steering-wheel dashboard wind stretching hand-stop
sword run snowflake flame phone-call coffee flag walk message-2 help-circle bulb tool eye ear route building stethoscope ambulance
anchor calendar-event mail palette clipboard-check car zzz notebook check x arrow-right question-mark user movie eye-off
refresh thumb-up message-question circle-dot bed sun map-pin road hourglass shield-check writing school award
salad tools-kitchen-2 cup sticker note volume-off mood-smile mood-sad mood-nervous door key pill stairs temperature baby-carriage quote
arrow-big-right circle-check circle-x users-group player-play arrows-exchange sofa window building-bank headset phone bell alarm engine
trending-up trending-down leaf yoga repeat photo heart user-heart user-question user-check message-dots ban hand-grab eye-check shield-heart
feather hourglass-high rotate-clockwise speakerphone tools""".split()
SIZE = 384
out = []
for n in NAMES:
    out.append(dict(name=n, color='0B5A1E', stroke=1.6, size=SIZE, opacity=1, out=n + '_g'))      # dark green - on light
    out.append(dict(name=n, color='FFFFFF', stroke=1.6, size=SIZE, opacity=1, out=n + '_w'))      # white - on dark
    out.append(dict(name=n, color='6BE64B', stroke=1.6, size=SIZE, opacity=1, out=n + '_l'))      # lime
for n in ['car', 'steering-wheel', 'gauge', 'gas-station', 'lungs', 'brain', 'heartbeat', 'users', 'target', 'clock', 'wave-sine',
          'hand-stop', 'coffee', 'route', 'help-circle', 'question-mark', 'alert-triangle', 'pencil', 'clipboard-list', 'mail', 'moon',
          'message-2', 'eye', 'anchor', 'list-check', 'stretching', 'wind', 'bolt', 'road', 'dashboard', 'heart-handshake', 'scale',
          'notebook', 'palette', 'flag', 'calculator', 'hand-rock', 'player-pause', 'tools-kitchen-2', 'salad', 'bulb', 'calendar-event',
          'mood-smile', 'stopwatch', 'message-question', 'bed', 'walk', 'phone-call', 'stethoscope', 'building', 'writing', 'clipboard-check']:
    out.append(dict(name=n, color='0B5A1E', stroke=0.9, size=1024, opacity=0.07, out=n + '_wm_g'))   # watermark on light
    out.append(dict(name=n, color='FFFFFF', stroke=0.9, size=1024, opacity=0.07, out=n + '_wm_w'))   # watermark on dark
print(json.dumps(out))
