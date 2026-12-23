"""Run with: python -m unittest (from this folder)."""

import unittest

import scoring


class ScoringTest(unittest.TestCase):
    def test_normalize_keeps_yo_and_ignores_case_and_punctuation(self):
        self.assertEqual(scoring.normalize(" Семёнъ,  Петров-Водкин. "), "семёнъ петров водкин")
        self.assertNotEqual(scoring.normalize("Семён"), scoring.normalize("Семен"))

    def test_options_merge_equal_texts_and_do_not_depend_on_engine_order(self):
        texts = ["Иванов.", "иванов", "", "Ивонов", "Иваном"]
        self.assertEqual(set(scoring.options(3, texts)), {"иванов", "ивонов", "иваном"})
        self.assertEqual(scoring.options(3, texts), scoring.options(3, texts[::-1]))

    def test_category_guess(self):
        for text in ("двенадцатое марта", "1847", "тысяча восемьсот", "сорок седьмого года", "пять"):
            self.assertEqual(scoring.guess_category([text]), "number", text)
        for text in ("Марфа Семёнова", "Трифон", "Столяров", "Шестаков", "Третьяков", "Мартынов", "Матвей"):
            self.assertEqual(scoring.guess_category([text]), "name", text)

    def test_distance(self):
        self.assertEqual(scoring.distance("иванов", "ивонова"), 2)
        self.assertEqual(scoring.distance("", "abc"), 3)

    def test_share_range(self):
        self.assertEqual(scoring.share(0, 0), {"right": 0, "total": 0})
        result = scoring.share(10, 10)
        self.assertAlmostEqual(result["low"], 0.722, places=3)
        self.assertEqual(result["high"], 1.0)

    def test_totals(self):
        phrases = [{"id": i, "found": i < 5} for i in range(7)]
        reviews = {
            "0": {"status": "field", "category": "name", "right": ["Иванов"], "typed": ""},
            "1": {"status": "field", "category": "number", "right": ["1847", "тысяча"], "typed": ""},
            "2": {"status": "field", "category": "name", "right": [], "typed": "Пряхин"},
            "3": {"status": "noise", "category": "name", "right": [], "typed": ""},
            "4": {"status": "cut", "category": "name", "right": [], "typed": ""},
            "5": {"status": "field", "category": "name", "right": [], "typed": ""},
        }
        meta = {"load_s": 1.0, "ram_mb": 5, "vram_mb": None}

        def result(*texts):
            return {"rows": [{"id": i, "text": t, "ms": 10.0 * (i + 1)} for i, t in enumerate(texts)], **meta}

        results = {
            "a": result("иванов.", "1847", "Пряхен", "", "x"),
            "b": result("Иваном", "Тысяча", "Пряхин", "Спасибо", "x"),
            "c": {"error": "secret text"},
        }
        totals = scoring.totals(phrases, reviews, results)
        a, b = totals["engines"]["a"], totals["engines"]["b"]
        self.assertEqual((a["overall"]["right"], a["overall"]["total"]), (2, 3))
        self.assertEqual((b["name"]["right"], b["number"]["right"]), (1, 1))
        self.assertAlmostEqual(a["character_errors"], 1 / 12)
        self.assertEqual((a["text_on_noise"], b["text_on_noise"]), (0, 1))
        self.assertEqual((a["median_ms"], a["slow_ms"]), (30.0, 50.0))
        self.assertEqual(totals["engines"]["c"], {"error": True})
        listening = totals["listening"]
        self.assertEqual((listening["phrases"], listening["reviewed"], listening["scored"]), (5, 5, 3))
        self.assertEqual((listening["cut"], listening["noise"], listening["missed"]), (1, 1, 1))
        for private in ("Иванов", "Пряхин", "Спасибо", "secret"):
            self.assertNotIn(private, str(totals))


if __name__ == "__main__":
    unittest.main()
