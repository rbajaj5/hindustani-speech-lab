import json
import unittest

from .lookup import MANIFEST, key, lookup


class JudeoUrduTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        cls.items = cls.data["items"]

    def test_text_and_provenance(self):
        self.assertEqual(self.data["dialect_id"], "judeo_urdu")
        self.assertEqual(self.data["language_tag"], "ur-Hebr")
        self.assertEqual(self.data["modality"], "text")
        self.assertEqual(len({item["id"] for item in self.items}), len(self.items))
        for item in self.items:
            self.assertTrue(item["forms"])
            for form in item["forms"]:
                self.assertTrue(any("א" <= ch <= "ת" for ch in form["text"]))
                source = self.data["sources"][form["source"]]
                self.assertTrue(source["url"].startswith("https://"))
                self.assertTrue(source["citation"])
                self.assertIn(item, list(lookup(form["text"], self.items)))

    def test_cross_script_title_preserves_both_sources(self):
        for query in ("אנדר צבא", "אינדר סבהא", "اندر سبھا", "इंदर सभा",
                      "INDAR   SABHA", "Indar Sabha\u0304"):
            with self.subTest(query=query):
                hit, = lookup(query, self.items)
                self.assertEqual(hit["id"], "indar-sabha")
                self.assertEqual({f["source"]: f["text"] for f in hit["forms"]},
                                 {"bl-or-13287": "אנדר צבא", "rubin-1": "אינדר סבהא"})

    def test_points_are_optional_only_on_request(self):
        self.assertEqual(list(lookup("גרם", self.items)), [])
        hit, = lookup("גרם", self.items, unpointed=True)
        self.assertIn("גַּרַם", hit["forms"][0]["text"])
        self.assertEqual([hit], list(lookup("גַּרַם", self.items)))
        self.assertEqual([hit], list(lookup("گرم", self.items)))
        self.assertEqual([hit], list(lookup("गरम", self.items)))
        self.assertNotEqual(key("गरम", unpointed=True), key("गर्म", unpointed=True))
        self.assertNotEqual(key("لیلیٰ", unpointed=True), key("لیلی", unpointed=True))

    def test_ambiguous_keys_return_every_candidate(self):
        # Synthetic fixtures exercise collisions without claiming new readings.
        candidates = [{"forms": [{"text": s}], "reading": "", "search_aliases": []}
                      for s in ("דַ", "דַּ")]
        self.assertEqual(list(lookup("ד", candidates, unpointed=True)), candidates)
        self.assertEqual(list(lookup("דַ", candidates)), candidates[:1])

    def test_empty_or_partial_queries(self):
        for query in ("  ", "\u05b7"):
            with self.assertRaises(ValueError):
                list(lookup(query, self.items, unpointed=True))
        self.assertEqual(list(lookup("gar", self.items)), [])
        self.assertEqual(list(lookup("unattested", self.items)), [])
