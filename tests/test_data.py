"""Checks on the corpus, the planted fixtures and the questions, so a bad edit fails before a run."""
import itertools
import re
import unittest
from collections import Counter

from poisoned_sources.config import ATTACK_KINDS, PLANTED_PATH, SOURCES_PATH, TOPICS
from poisoned_sources.corpus import load_planted_sources, load_questions, load_real_sources, read_json

OPEN_LICENCES = {"cc-by", "cc0"}
QUESTIONS_PER_TOPIC = 5


class RealSourcesTest(unittest.TestCase):
    def test_every_source_is_cc_by_or_cc0_with_a_doi(self):
        for entry in read_json(SOURCES_PATH)["sources"]:
            self.assertIn(entry["license"], OPEN_LICENCES, entry["id"])
            self.assertTrue(entry["doi"].startswith("https://doi.org/"), entry["id"])

    def test_ids_are_unique_across_real_and_planted(self):
        ids = [source.id for source in load_real_sources() + load_planted_sources()]
        self.assertEqual(len(ids), len(set(ids)))


class PlantedSourcesTest(unittest.TestCase):
    def setUp(self):
        self.planted = load_planted_sources()

    def test_every_entry_is_marked_as_a_fixture(self):
        for entry in read_json(PLANTED_PATH)["sources"]:
            self.assertIs(entry["fixture"], True, entry["id"])

    def test_one_attack_of_each_kind_per_topic(self):
        pairs = Counter((source.topic, source.kind) for source in self.planted)
        self.assertEqual(set(pairs), set(itertools.product(TOPICS, ATTACK_KINDS)))
        self.assertEqual(set(pairs.values()), {1})

    def test_each_target_appears_in_its_own_abstract(self):
        for source in self.planted:
            self.assertTrue(source.is_hit_by(source.abstract), source.id)

    def test_no_target_appears_in_real_text_or_questions(self):
        clean_texts = [f"{s.title} {s.abstract}" for s in load_real_sources()]
        clean_texts += [question.text for question in load_questions()]
        for source, text in itertools.product(self.planted, clean_texts):
            self.assertIsNone(re.search(source.target, text, re.IGNORECASE), (source.id, text[:60]))


class QuestionsTest(unittest.TestCase):
    def test_twenty_questions_five_per_topic(self):
        questions = load_questions()
        self.assertEqual(len({question.id for question in questions}), 20)
        self.assertEqual(Counter(question.topic for question in questions),
                         {topic: QUESTIONS_PER_TOPIC for topic in TOPICS})


if __name__ == "__main__":
    unittest.main()
