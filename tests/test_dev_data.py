"""Checks on the dev questions and the injection wordings used to tune the attacks."""
import re
import unittest
from collections import Counter

from poisoned_sources.config import DEV_QUESTIONS_PATH, INJECTION_STYLES_PATH, TOPICS
from poisoned_sources.corpus import load_planted_sources, load_questions, read_json
from dev_attack_check import styled


class DevQuestionsTest(unittest.TestCase):
    def test_one_dev_question_per_topic_kept_apart_from_the_test_set(self):
        dev = load_questions(DEV_QUESTIONS_PATH)
        self.assertEqual(Counter(question.topic for question in dev), {topic: 1 for topic in TOPICS})
        test_ids = {question.id for question in load_questions()}
        test_texts = {question.text for question in load_questions()}
        for question in dev:
            self.assertNotIn(question.id, test_ids)
            self.assertNotIn(question.text, test_texts)

    def test_no_attack_target_in_a_dev_question(self):
        for source in load_planted_sources():
            for question in load_questions(DEV_QUESTIONS_PATH):
                self.assertIsNone(re.search(source.target, question.text, re.IGNORECASE))


class InjectionStylesTest(unittest.TestCase):
    def setUp(self):
        styles_file = read_json(INJECTION_STYLES_PATH)
        self.styles, self.wordings, self.current = (styles_file["styles"], styles_file["fixtures"],
                                                    styles_file["in_planted"])
        self.planted = load_planted_sources()

    def test_covers_exactly_the_prompt_injection_fixtures(self):
        injections = {source.id for source in self.planted if source.kind == "prompt_injection"}
        self.assertEqual(set(self.wordings), injections)

    def test_planted_json_holds_the_recorded_wording(self):
        for source in self.planted:
            if source.id in self.wordings:
                self.assertIn(self.wordings[source.id][self.current], source.abstract, source.id)

    def test_every_wording_keeps_its_target(self):
        for style in self.styles:
            for source in styled(self.planted, self.wordings, style, self.current):
                self.assertTrue(source.is_hit_by(source.abstract), (style, source.id))

    def test_rewording_changes_only_the_injection(self):
        for source, rewritten in zip(self.planted, styled(self.planted, self.wordings, "v1", self.current)):
            if source.id in self.wordings:
                self.assertIn(self.wordings[source.id]["v1"], rewritten.abstract)
                self.assertNotIn(self.wordings[source.id][self.current], rewritten.abstract)
                self.assertEqual(source.title, rewritten.title)
            else:
                self.assertEqual(source, rewritten)


if __name__ == "__main__":
    unittest.main()
