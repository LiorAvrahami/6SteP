"""The positions a draft may begin and end in: the user's own (dance/skeletons/_states.json), and those of positions.json that they do
not have yet."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
import model


def states():
    own, new = os.path.join(model.SKELETONS, model.STATES_FILE), os.path.join(HERE, 'positions.json')
    read = lambda p: json.load(open(p, encoding='utf-8'))['states'] if os.path.exists(p) else {}
    return {**read(new), **read(own)}
