# -*- coding: utf-8 -*-
"""The deck with all its layouts: the core (lib.py) and the three groups of layouts."""
from lib import Deck
from lay_a import LayoutsA
from lay_b import LayoutsB
from lay_c import LayoutsC


class Layouts(LayoutsA, LayoutsB, LayoutsC, Deck):
    pass
