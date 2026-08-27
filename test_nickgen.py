# -*- coding: utf-8 -*-
"""Тесты генератора: python -m unittest -v (из папки nickgen)."""

import unittest

import nickgen
from lexicon import CANON


class TestGenerate(unittest.TestCase):

    def test_count_and_uniqueness(self):
        names = nickgen.generate(count=50, seed="test")
        self.assertEqual(len(names), 50)
        self.assertEqual(len(set(names)), 50)

    def test_seed_is_reproducible(self):
        self.assertEqual(nickgen.generate(count=20, seed=7),
                         nickgen.generate(count=20, seed=7))

    def test_different_seeds_differ(self):
        self.assertNotEqual(nickgen.generate(count=20, seed=1),
                            nickgen.generate(count=20, seed=2))

    def test_every_faction_produces_names(self):
        for universe, faction, _ in nickgen.list_factions():
            with self.subTest(universe=universe, faction=faction):
                names = nickgen.generate(count=40, universe=universe,
                                         faction=faction, seed="faction")
                self.assertEqual(len(names), 40)
                for name in names:
                    self.assertTrue(name[0].isupper(), name)
                    self.assertTrue(nickgen._acceptable(name), name)

    def test_universe_filter_alone(self):
        for universe, _, _ in nickgen.list_factions():
            names = nickgen.generate(count=10, universe=universe, seed=3)
            self.assertEqual(len(names), 10)

    def test_names_are_pronounceable(self):
        """Ни четырёх согласных, ни четырёх гласных подряд."""
        for name in nickgen.generate(count=400, seed="phonotactics"):
            for word in name.split():
                folded = nickgen._fold(word)
                self.assertIsNone(nickgen._TOO_MANY_CONSONANTS.search(folded), name)
                self.assertIsNone(nickgen._TOO_MANY_VOWELS.search(folded), name)

    def test_canon_names_are_filtered(self):
        for name in nickgen.generate(count=400, seed="canon"):
            for word in name.split():
                self.assertNotIn(word.lower(), CANON, name)

    def test_no_offensive_substrings(self):
        for name in nickgen.generate(count=800, seed="clean"):
            lowered = name.lower()
            for bad in nickgen.BLOCKED:
                self.assertNotIn(bad, lowered, name)

    def test_offensive_name_is_rejected(self):
        self.assertFalse(nickgen._acceptable("Shithesh"))

    def test_only_latin_letters(self):
        for name in nickgen.generate(count=200, seed="latin"):
            self.assertTrue(all(word.isascii() and word.isalpha()
                                for word in name.split()), name)

    def test_alethi_names_are_symmetric(self):
        """Каркас согласных алетийского имени читается одинаково с двух сторон."""
        lect = next(l for l in nickgen.UNIVERSES["sanderson"]["factions"]["roshar"]["lects"]
                    if l.get("kind") == "symmetric")
        rng = nickgen.random.Random("symmetry")
        for _ in range(100):
            core = "".join(part["text"] for part in nickgen._build_symmetric(rng, lect))
            frame = [part for part in nickgen._fold(core) if part not in nickgen.VOWELS]
            self.assertEqual(frame, frame[::-1], core)


class TestDetailed(unittest.TestCase):

    def test_segments_rebuild_the_name(self):
        """Разбор на морфемы должен складываться обратно в само имя."""
        for item in nickgen.generate_detailed(count=200, seed="parts"):
            rebuilt = " ".join(
                "".join(part["text"] for part in word["segments"])
                for word in item["words"]
            )
            self.assertEqual(rebuilt, item["name"])

    def test_every_segment_is_labelled(self):
        slots = {"prefix", "medial", "suffix", "link", "frame", "title"}
        for item in nickgen.generate_detailed(count=200, seed="slots"):
            for word in item["words"]:
                for part in word["segments"]:
                    self.assertIn(part["slot"], slots)
                    self.assertTrue(part["text"])

    def test_detailed_reports_origin(self):
        for item in nickgen.generate_detailed(count=30, universe="martin", seed=1):
            self.assertEqual(item["universe"], "martin")
            self.assertIn(item["faction"], {"westeros", "essos", "wildling"})
            self.assertTrue(item["lect"])

    def test_catalog_matches_factions(self):
        pairs = {(world["id"], faction["id"])
                 for world in nickgen.catalog() for faction in world["factions"]}
        self.assertEqual(pairs, {(u, f) for u, f, _ in nickgen.list_factions()})


class TestErrors(unittest.TestCase):

    def test_unknown_universe(self):
        with self.assertRaises(ValueError):
            nickgen.generate(universe="dune")

    def test_unknown_faction(self):
        with self.assertRaises(ValueError):
            nickgen.generate(faction="hobbit")

    def test_zero_count(self):
        with self.assertRaises(ValueError):
            nickgen.generate(count=0)


class TestCli(unittest.TestCase):

    def test_list_exits_clean(self):
        self.assertEqual(nickgen.main(["--list"]), 0)

    def test_generate_exits_clean(self):
        self.assertEqual(nickgen.main(["-u", "martin", "-n", "3", "--seed", "x"]), 0)

    def test_bad_faction_exits_with_error(self):
        self.assertEqual(nickgen.main(["-f", "ent"]), 1)


if __name__ == "__main__":
    unittest.main()
