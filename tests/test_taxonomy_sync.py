"""Re-aligning a course's tree to a CED has to read the difference correctly.

A new CED sometimes keeps a topic and changes its number -- AP Physics 1 moved
Circular Motion from 2.10 to 2.9, where 2.9 used to be Resistive Forces.  Seen
only by id that looks like a rename plus a deletion, which would report the
teaching of resistive forces as having become circular motion.  These tests pin
the classification that tells the two apart.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from apply_taxonomy import classify  # noqa: E402


class ClassifyTest(unittest.TestCase):
    def test_a_topic_that_moved_number_is_not_reported_as_a_rename(self) -> None:
        old = {"2.9": (2, "Resistive Forces"), "2.10": (2, "Circular Motion")}
        new = {"2.9": (2, "Circular Motion")}
        diff = classify(old, new)
        self.assertEqual(diff["renamed"], [])
        self.assertEqual(diff["removed"], [])
        self.assertEqual(diff["renumbered"],
                         [("2.9", "2.10", "Circular Motion", "Resistive Forces")])

    def test_a_plain_rename_keeps_its_number(self) -> None:
        diff = classify({"2.7": (2, "Friction")},
                        {"2.7": (2, "Kinetic and Static Friction")})
        self.assertEqual(diff["renamed"], [("2.7", "Friction", "Kinetic and Static Friction")])
        self.assertEqual(diff["renumbered"], [])

    def test_a_topic_without_a_successor_is_removed(self) -> None:
        diff = classify({"7.5": (7, "Simple and Physical Pendulums")},
                        {"7.4": (7, "Energy of Simple Harmonic Oscillators")})
        self.assertEqual(diff["removed"], ["7.5"])
        self.assertEqual(diff["added"], ["7.4"])

    def test_an_unchanged_tree_reports_nothing(self) -> None:
        tree = {"3.1": (3, "Translational Kinetic Energy")}
        diff = classify(tree, dict(tree))
        self.assertEqual({k: v for k, v in diff.items() if v}, {})


if __name__ == "__main__":
    unittest.main()
