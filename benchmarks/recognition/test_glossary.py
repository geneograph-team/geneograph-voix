"""Run with: python -m unittest (from this folder)."""

import unittest

from glossary import Hints, count, current_rules, key


class HintsTest(unittest.TestCase):
    def total(self, words, *pieces):
        hints, state, score = Hints(words, 1.0), Hints.START, 0.0
        for piece in pieces:
            state, change = hints.add(state, piece)
            score += change
        return score + hints.finish(state)

    def test_only_complete_glossary_words_keep_their_reward(self):
        words = {"иван", "семен"}
        self.assertEqual(self.total(words, " ив", "ан"), 4)
        self.assertEqual(self.total(words, " ив", "анов"), 0)
        self.assertEqual(self.total(words, " ива"), 0)
        self.assertEqual(self.total(words, " Семён", " иван"), 9)
        self.assertEqual(self.total(words, " петр", " иван"), 4)

    def test_word_and_longer_word(self):
        self.assertEqual(self.total({"иван", "иванов"}, " иван", "ов"), 6)
        self.assertEqual(self.total({"иван", "иванов"}, " иван"), 4)
        self.assertEqual(self.total({"иван", "иванов"}, " ивано"), 0)


class CountTest(unittest.TestCase):
    def test_fixed_broken_and_unseen(self):
        def row(covered, plain, *new):
            return {
                "accepted": {"иван"},
                "shown": {"иван", "ивон"},
                "covered": covered,
                "outputs": {"plain": [plain], "new": list(new)},
            }

        rows = [row(True, "ивон", "иван"), row(True, "иван", "диван", "иван"), row(False, "иван", "ивон")]
        totals = count(rows, "new")
        self.assertEqual(
            totals["covered"],
            {"total": 2, "right": 1, "fixed": 1, "broken": 1, "in_top_3": 2, "never_reviewed": 1},
        )
        self.assertEqual((totals["not_covered"]["broken"], totals["not_covered"]["never_reviewed"]), (1, 0))


class RulesTest(unittest.TestCase):
    def test_current_rules_use_the_given_terms(self):
        correct = current_rules(["Прасковья"])
        self.assertEqual(key(correct("просковья", 3)), "прасковья")
        self.assertEqual(correct("николай", 5), "николай")


if __name__ == "__main__":
    unittest.main()
