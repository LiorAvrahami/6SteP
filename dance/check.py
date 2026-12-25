"""Check every skeleton against the user's hard rules and the notation, and draw storyboards for review by eye.

    python dance/check.py                 # report (exit 1 on any error)
    python dance/check.py --storyboard    # also writes dance/out/storyboard_<element>_<state>_<free>.png
    python dance/check.py --element circle

Rules (handover-what-i-want.md): the feet alternate; a dancer's feet are never more than 70 cm apart; the two dancers' shoes
stay 4 cm apart and their body circles (diam 20) never overlap, except on a step marked exempt (a close hold); the element
ends in its end state; the counts fit into its beats. No correction layers: a failure means the data is wrong.
A touch or a kick (model.KINDS) is done by the free foot too, and leaves it free: the same foot moves again next.
A landing on both feet (two steps of one dancer on one count) needs no free foot, and leaves both free. After a step of the
kind "both" (half of the weight on each foot) either may move next too, but it is done by the free foot.
(Until 2026-10-25 it also checked the steps against their lurklurk codes; the codes are gone, see old_elements/README.md.)
"""
import sys, os, re, math, argparse
from collections import namedtuple
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model
from model import dist, right, add, norm_angle, OTHER, STANCE, MAX_SPREAD, FOOT_DIAM, BODY_DIAM, ARM_MAX, MIN_GAP
import shoe
import draw

OWN_FEET_MIN = 10.0   # own feet may touch; below this they overlap (agent threshold, warn only)
END_TOL_CM, END_TOL_DEG = 3.0, 10.0
STAYED_TOL_DEG = 35.0   # a foot with weight never turns: one who stood still while the partner turned into or out of hand to hand has it 30 degrees off
FREE_FOOT_WARN = 30.0

# after a count's landings: feet {'L.L': (x, y, h), ...}, weighted {'L': 'R', 'F': 'L'} (the foot that carries the weight; 'LR' both),
# exempt {'L.L': bool, ...}, acts {'L.L': None | 'touch' | 'kick', ...} (what each foot did last: None for a step)
Moment = namedtuple('Moment', 'count feet weighted exempt acts')

DOES = {'touch': 'touches with', 'kick': 'kicks with', 'both': 'comes onto both feet with'}
WORDS = {'both': 'both feet'}   # on a storyboard; the others are their own

def by_count(steps):
    """[(count, its rows), ...] in order"""
    out = []
    for s in steps:
        if not out or out[-1][0] != s['count']:
            out.append((s['count'], []))
        out[-1][1].append(s)
    return out

def moments(elem, states):
    """A Moment per count of the element, in order."""
    feet = dict(model.state_feet({'states': states}, elem['start_state']))
    exempt = {k: False for k in feet}
    acts = {k: None for k in feet}
    weighted = {d: OTHER[f] for d, f in model.free_start(elem).items()}
    for count, ss in by_count(elem['steps']):
        for d in 'LF':
            mine = [s for s in ss if s['dancer'] == d]
            for s in mine:
                key = f"{d}.{s['foot']}"
                feet[key] = (s['x'], s['y'], s['heading'])
                exempt[key] = bool(s.get('exempt'))
                acts[key] = None if model.takes_weight(s) else s['kind']
            on = model.carries(mine)
            if on:
                weighted[d] = on
            elif weighted[d] == 'LR' and mine:   # out of a stand on both feet: the foot that moves leaves the weight to the other
                weighted[d] = OTHER[mine[-1]['foot']]
        yield Moment(count, dict(feet), dict(weighted), dict(exempt), dict(acts))

def bodies_at(m):
    """Both dancers' body (centre and heading) at a Moment: over the standing foot while the other is out in a touch or a kick."""
    f = model.stood(m.feet, m.acts)
    return {d: draw.body({'L': f[f'{d}.L'], 'R': f[f'{d}.R']}) for d in 'LF'}

def free_words(free):
    """'leader free L' as it always was when the two mirror each other, else both"""
    return f"leader free {free['L']}" + ('' if free['F'] == OTHER[free['L']] else f", follower free {free['F']} too")

def check_element(elem, states, out):
    errs, warns = [], []
    name = f"{elem['name']} [{elem['start_state']} -> {elem['end_state']}, {free_words(model.free_start(elem))}]"
    problem = model.element_problem(elem)
    if problem:   # an element still being built in the editor: report it, check the others
        errs.append(problem)
        out.append((name, errs, warns, []))
        return errs, warns
    # 1. structure: the feet alternate (a step is on the free foot; a touch or a kick is made by it, and leaves it free)
    begins = model.free_start(elem); free = dict(begins)
    for count, ss in by_count(elem['steps']):
        for d in 'LF':
            mine = [s for s in ss if s['dancer'] == d]
            for f in 'LR':
                if sum(s['foot'] == f for s in mine) > 1:
                    errs.append(f"count {count}: {d}'s {f} foot is in two places")
            if sorted(s['foot'] for s in mine if model.takes_weight(s)) == ['L', 'R']:
                free[d] = 'LR'; continue   # down on both feet: either may move next
            for s in mine:
                f = s['foot']
                if f not in free[d]:
                    errs.append(f"count {count}: {d} {DOES.get(s.get('kind'), 'steps on')} {f} but the free foot is {free[d]}")
                free[d] = 'LR' if s.get('kind') == 'both' else OTHER[f] if model.takes_weight(s) else f
    if free['L'] == free['F'] != 'LR' and begins['L'] != begins['F']:   # they began mirrored and end on the same foot
        warns.append(f"end: both dancers end with the {'left' if free['L'] == 'L' else 'right'} foot free, so only a figure danced on the same foot can follow (or is there a step, a touch or a kick too many for one of them?)")
    # 2. geometry at every count
    exempted = []
    for m in moments(elem, states):
        count, feet, exempt = m.count, m.feet, m.exempt
        for d in 'LF':
            a, b = feet[f'{d}.L'], feet[f'{d}.R']
            sp = dist(a, b)
            if sp > MAX_SPREAD + 1e-6:
                errs.append(f"count {count}: {d}'s feet are {sp:.0f} cm apart (max {MAX_SPREAD:.0f})")
            if sp < OWN_FEET_MIN:
                warns.append(f"count {count}: {d}'s feet are only {sp:.0f} cm apart")
        anyex = any(exempt.values())
        for lf in ('L.L', 'L.R'):
            for ff in ('F.L', 'F.R'):
                # the shoe outlines stay MIN_GAP apart (user 2026-10-19; until then 20 cm circles on the foot centres)
                dd = shoe.gap(feet[lf], lf[2], feet[ff], ff[2])
                if dd < MIN_GAP - 0.05:
                    if exempt[lf] or exempt[ff]:
                        exempted.append(f"count {count}: {lf} and {ff} shoes {dd:.1f} cm apart, exempt (close hold in the notes)")
                    else:
                        errs.append(f"count {count}: feet too close: the shoes of {lf} and {ff} are {dd:.1f} cm apart (min {MIN_GAP:.0f})")
        body = bodies_at(m)
        bd = dist(body['L'], body['F'])
        if bd < BODY_DIAM - 1e-6:
            if anyex:
                exempted.append(f"count {count}: bodies {bd:.0f} cm apart, exempt (close hold in the notes)")
            else:
                errs.append(f"count {count}: bodies collide: centres {bd:.0f} cm apart (min {BODY_DIAM:.0f})")
    # 3. hands reach
    hands = list(states[elem['start_state']].get('hands', []))
    changes = {str(h['count']): h['hands'] for h in elem.get('hands', [])}
    for m in moments(elem, states):
        count, bodies = m.count, bodies_at(m)
        if count in changes:
            hands = list(changes[count])
        for conn in hands:
            for (d, hs, sh, hand, raised, ok) in draw.resolve_hand(conn, bodies):
                reach = dist(sh, hand)
                if not ok:   # hands are set aside for now (user 2026-10-19): out of reach is a warning, not an error
                    warns.append(f"count {count}: hand {conn}: {d}'s {hs} shoulder is {reach:.0f} cm from the hand point (arm max {ARM_MAX:.0f})")
    # 4. end state
    nom_end = model.state_feet({'states': states}, elem['end_state'])
    end_frame = model.element_end_frame(elem, model.state_feet({'states': states}, elem['start_state']), nom_end)
    landed = {d: max([model.count_time(s['count'], 0.5) for s in elem['steps'] if s['dancer'] == d and model.takes_weight(s)], default=0.0) for d in 'LF'}
    last = list(moments(elem, states))[-1]
    last_feet, last_w = last.feet, last.weighted
    for key, p in nom_end.items():
        wx, wy, wh = end_frame.apply(p)
        ax, ay, ah = last_feet[key]
        d, f = key.split('.')
        off = dist((wx, wy), (ax, ay)); dh = abs(norm_angle(wh - ah))
        if f in last_w[d]:
            if off > END_TOL_CM or dh > (STAYED_TOL_DEG if landed[d] < landed[model.OTHER_DANCER[d]] else END_TOL_DEG):
                errs.append(f"end: weighted foot {key} is at ({ax:.0f},{ay:.0f},{ah:.0f}) but the {elem['end_state']} state puts it at ({wx:.0f},{wy:.0f},{wh:.0f})")
        elif not last.acts[key]:   # a foot that is out in a touch or a kick is meant to be elsewhere
            if off > FREE_FOOT_WARN or dh > 45:
                warns.append(f"end: free foot {key} rests at ({ax:.0f},{ay:.0f},{ah:.0f}), {off:.0f} cm from its {elem['end_state']} spot ({wx:.0f},{wy:.0f},{wh:.0f}); the next element moves it from there")
    if not 0.3 <= elem.get('and', 0.5) <= 0.8: errs.append(f"and: {elem['and']}: an \"&\" falls between 0.3 and 0.8 of its beat")
    # 5. beats vs counts: the counts fit into the beats; beats left at the end are a hold (the Charleston's empty 8). An "&" lies inside its
    # beat, the last one too: a leg that swings back on 6& for the next figure's kick (2026-12-25)
    span = max(model.count_time(s['count'], 0.0) for s in elem['steps']) - model.element_base_count(elem) + 1
    if span > elem['beats']:
        errs.append(f"counts span {span:g} beats but the element says {elem['beats']}")
    elif span < elem['beats']:
        rest = elem['beats'] - span
        warns.append(f"end: nothing moves on the last {'beat' if rest == 1 else f'{rest:g} beats'} (a hold)")
    out.append((name, errs, warns, exempted))
    return errs, warns

def storyboard(elem, states, path):
    frames = list(moments(elem, states))
    allpts = [p for m in frames for p in m.feet.values()]
    for v in model.state_feet({'states': states}, elem['start_state']).values():
        allpts.append(v)
    xs = [p[0] for p in allpts]; ys = [p[1] for p in allpts]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    span = max(max(xs) - min(xs), max(ys) - min(ys)) + 70
    panel = 300
    scale = panel / span
    n = len(frames) + 1
    cols = min(n, 5); rows = math.ceil(n / cols)
    img = Image.new('RGBA', (cols * panel, rows * (panel + 24)), (250, 250, 248, 255))
    fnt = draw._font(14)
    hands = list(states[elem['start_state']].get('hands', []))
    changes = {str(h['count']): h['hands'] for h in elem.get('hands', [])}
    start_feet = model.state_feet({'states': states}, elem['start_state'])
    w0 = {d: OTHER[f] for d, f in model.free_start(elem).items()}
    seq = [Moment('start', start_feet, w0, {k: False for k in start_feet}, {k: None for k in start_feet})] + frames
    landing = {}   # count -> the words for what is not a step on it
    for s in elem['steps']:
        w = WORDS.get(s.get('kind'), s.get('kind'))
        if w and w not in landing.setdefault(s['count'], []):
            landing[s['count']].append(w)
    for count, ss in by_count(elem['steps']):
        if any(sorted(s['foot'] for s in ss if s['dancer'] == d and model.takes_weight(s)) == ['L', 'R'] for d in 'LF'):
            landing.setdefault(count, []).append('jump')
    for i, m in enumerate(seq):
        count, feet, weighted, exempt = m.count, m.feet, m.weighted, m.exempt
        r, c = divmod(i, cols)
        sub = Image.new('RGBA', (panel, panel), (255, 255, 255, 255))
        view = draw.View(cx, cy, scale, panel, panel)
        d = ImageDraw.Draw(sub)
        # grid every 20 cm
        g = 20
        x0 = math.floor((cx - span / 2) / g) * g
        while x0 < cx + span / 2:
            p = view.px((x0, 0)); d.line([(p[0], 0), (p[0], panel)], fill=(235, 235, 235)); x0 += g
        y0 = math.floor((cy - span / 2) / g) * g
        while y0 < cy + span / 2:
            p = view.px((0, y0)); d.line([(0, p[1]), (panel, p[1])], fill=(235, 235, 235)); y0 += g
        if count in changes and count != 'start':
            hands = list(changes[count])
        bodies = bodies_at(m)
        if draw.SHOW_BODIES:
            draw.draw_body(sub, view, bodies['L'], draw.LEADER_RGB)
            draw.draw_body(sub, view, bodies['F'], draw.FOLLOWER_RGB)
        for conn in (hands if draw.SHOW_HANDS else []):
            for (dn, hs, sh, hand, raised, ok) in draw.resolve_hand(conn, bodies):
                draw.draw_arm(sub, view, dn, hs, sh, hand, raised, ok, alpha=200)
        for key, (x, y, h) in feet.items():
            dn, f = key.split('.')
            rgb = draw.LEADER_RGB if dn == 'L' else draw.FOLLOWER_RGB
            # the start panel is the neutral stance: the weight on both feet (user 2026-10-19)
            wt = 0.5 if count == 'start' else (1.0 / len(weighted[dn]) if f in weighted[dn] else 0.0)
            outline = (200, 0, 0) if exempt.get(key) else None
            draw.draw_foot(sub, view, x, y, h, f, rgb, wt, outline=outline, act=m.acts[key])
        img.paste(sub, (c * panel, r * (panel + 24)))
        label = 'start (neutral stance)' if count == 'start' else ' '.join([f"count {count}"] + landing.get(count, []))
        ImageDraw.Draw(img).text((c * panel + 6, r * (panel + 24) + panel + 4), label, fill=(0, 0, 0), font=fnt)
    img.convert('RGB').save(path)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--storyboard', action='store_true')
    ap.add_argument('--element', default=None)
    ap.add_argument('--file', default=model.SKELETONS)
    a = ap.parse_args()
    data = model.load(a.file)
    states = data['states']
    out = []
    nerr = 0
    for e in data['elements']:
        if a.element and e['name'] != a.element:
            continue
        errs, warns = check_element(e, states, out)
        nerr += len(errs)
        if a.storyboard and not model.element_problem(e):
            os.makedirs(os.path.join(model.HERE, 'out'), exist_ok=True)
            fn = f"storyboard_{model.element_file(e)[:-5]}.png"
            storyboard(e, states, os.path.join(model.HERE, 'out', fn))
    for name, errs, warns, exempted in out:
        status = 'FAIL' if errs else 'ok'
        print(f"[{status}] {name}")
        for x in errs: print('   ERROR', x)
        for x in warns: print('   warn ', x)
        for x in exempted: print('   exempt', x)
    print(f"{nerr} errors in {len(out)} skeletons")
    sys.exit(1 if nerr else 0)

if __name__ == '__main__':
    main()
