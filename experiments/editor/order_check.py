"""Frozen probe inputs used by the original dataset partitioner."""
import random
from itertools import permutations
from wirevm.tools.editor import Canvas

def probes():
    # Independent of the old templates' vocabularies. All orders per board.
    rng=random.Random(158)
    names='Delta Pine Harbor Juniper Cedar Falcon Meadow Bay Iris Orion Neptune Summit Valley Redwood Oak Rocket'.split()
    for i in range(60):
        pool=rng.sample(names,5)
        objects=pool[:3]
        rng.shuffle(pool)
        scene=Canvas.initial([(v,'blue') for v in pool])
        for x,y,z in permutations(objects):
            text=f'Arrange {x}, {y} and {z} in a column.'
            yield i,scene,(x,y,z),text
