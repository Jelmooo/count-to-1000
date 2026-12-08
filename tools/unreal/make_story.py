"""Turns a recorded run of the browser game (the list of story verbs it executed, in order) into
data/story_unreal.json: one flat list of steps that the Unreal runtime (Source/CountToAThousand) plays.
Positions become Unreal centimetres. Scenes whose place is not built in Unreal yet (car, office) are marked dark.
    python3 tools/unreal/make_story.py trace.json"""
import json, re, math, sys, html

trace = json.load(open(sys.argv[1]))
script = json.load(open('data/script.json'))
NAMES = {k: ('' if v.get('inner') else v['name']) for k, v in script['speakers'].items()}
BUILT = {'ground': (0, 0), 'up': (0, 280), 'market': (6000, 0)}
AREA_OX = {0: 'ground', 1: 'up', 2: 'market', 3: 'car', 4: 'office'}

def yaw_player(deg):
    r = math.radians(deg); return round(math.degrees(math.atan2(-math.cos(r), -math.sin(r))), 1)
def cast(snap):
    out = {}
    for k, (x, y, z, rot, pose) in snap['c'].items():
        area = AREA_OX.get(int(round(x / 100.0)))
        if area not in BUILT: continue
        ox, oz = BUILT[area]; lx = x - 100 * round(x / 100.0)
        out[k] = [round(lx * 100 + ox, 1), round(z * 100, 1), round(oz + y * 100, 1), round(-math.degrees(rot), 1)]
    return out
def plain(h):
    h = re.sub(r'<div class="photo"></div>', '', h); h = re.sub(r'<br\s*/?>|</p>|</div>|</li>', '\n', h); h = re.sub(r'<[^>]+>', '', h)
    return re.sub(r'\n{3,}', '\n\n', html.unescape(h)).strip()

steps, proofs, i = [], [], 0
def add(k, **kw): steps.append(dict(k=k, **kw))
while i < len(trace):
    e = trace[i]; k = e[0]; i += 1
    if k == 'chapter': add('chapter', id=e[1])
    elif k == 'card': add('card', t=e[1], s=e[2], ms=e[3])
    elif k == 'say':
        who, text = script['lines'][e[1]]; add('say', id=e[1], who=NAMES.get(who, ''), inner=(who == 'lisa_vo'), t=text, cast=cast(e[2]))
    elif k == 'objective': add('objective', t=e[1])
    elif k in ('use', 'clue'):
        hot, prompt, snap = e[1], e[2], e[3]
        if hot in ('stairsUp', 'stairsDown'):
            add('reach', up=(hot == 'stairsUp'), t=prompt)
            for j in range(i, min(i + 4, len(trace))):   # the browser teleports here; in Unreal the player walks the real stairs
                if trace[j][0] == 'teleport': trace[j] = ['skip']; break
        else: add('use', hot=(hot or '').replace('Hot', ''), t=prompt, cast=cast(snap))
    elif k == 'press': add('press', t=e[1])
    elif k == 'fade': add('fade', on=e[1], ms=e[2])
    elif k == 'cut': add('cut', on=e[1])
    elif k == 'teleport':
        area, x, z = e[1], e[2], e[3]; yaw = e[4] if len(e) > 4 and e[4] is not None else 0
        if area in BUILT: ox, oz = BUILT[area]; add('teleport', dark=False, loc=[round(x * 100 + ox, 1), round(z * 100, 1), oz + 100], yaw=yaw_player(yaw))
        else: add('teleport', dark=True, place=area)
    elif k == 'wait':
        if e[1] >= 300: add('wait', ms=e[1])
    elif k == 'paper': add('paper', t=plain(e[1]))
    elif k == 'letter': add('paper', t=('The envelope. Her name on the front, in a hand she knows.' if e[1] else ''))
    elif k == 'proof':
        proofs.append((e[1], e[2]))
        if not e[3]: add('note', t=e[1])
    elif k == 'strike':
        if e[1] < len(proofs): add('note', t=proofs[e[1]][0], truth=proofs[e[1]][1])
    elif k == 'choice': add('choice', opts=[o if isinstance(o, str) else str(o) for o in e[1]], pick=e[2])
    elif k == 'reach': pass
    elif k == 'free': add('move', on=True)
    elif k == 'seated': add('move', on=False)
    elif k == 'clock': add('clock', t=e[1])
    elif k == 'hunt': add('objective', t='%s' % e[1])
# drop no-op repeats (same objective/clock/paper twice in a row)
out, last = [], {}
for s in steps:
    if s['k'] in ('objective', 'clock', 'paper'):
        if last.get(s['k'], '') == s['t']: continue
        last[s['k']] = s['t']
    out.append(s)
json.dump({'steps': out}, open('data/story_unreal.json', 'w'), indent=0, ensure_ascii=False)
from collections import Counter
print(len(out), Counter(s['k'] for s in out))
