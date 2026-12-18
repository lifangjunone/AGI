"""Text-analysis unit tests."""

from __future__ import annotations

import unittest

from quizlint.textutil import (
    BLOOM_ALIASES,
    closest_match,
    contains_token_run,
    content_tokens,
    infer_bloom,
    jaccard,
    negation_cues,
    normalize_text,
    readability,
    similarity,
    syllables,
    tokens,
    vague_quantifiers,
    visible_text,
)


class NormalisationTests(unittest.TestCase):
    def test_normalize_text(self):
        self.assertEqual(normalize_text("  Mars.  "), "mars")
        self.assertEqual(normalize_text("Plants   use   sunlight."), "plants use sunlight")
        self.assertEqual(normalize_text("“Quoted”"), "quoted")

    def test_tokens_and_content_tokens(self):
        self.assertEqual(tokens("The red planet!"), ["the", "red", "planet"])
        self.assertEqual(content_tokens("The red planet"), ["red", "planet"])

    def test_jaccard(self):
        self.assertEqual(jaccard("a b c", "a b c"), 1.0)
        self.assertEqual(jaccard("a b", "c d"), 0.0)
        self.assertAlmostEqual(jaccard("a b c", "b c d"), 0.5)
        self.assertEqual(jaccard("", ""), 1.0)

    def test_similarity_and_closest(self):
        self.assertGreater(similarity("colour", "color"), 0.7)
        best = closest_match("Paris, Texas", ["Paris", "London", "Berlin"])
        self.assertIsNotNone(best)
        self.assertEqual(best[0], "Paris")

    def test_token_run_containment(self):
        self.assertTrue(contains_token_run("Paris", "Paris, France"))
        self.assertTrue(contains_token_run("the red planet", "the red planet Mars"))
        self.assertFalse(contains_token_run("Mars", "the red planet"))
        self.assertFalse(contains_token_run("Mars", "Mars"))


class VisibleTextTests(unittest.TestCase):
    def test_markdown_and_urls_removed(self):
        text = "See ![A labelled diagram](diagram.png) and [the guide](https://example.com)."
        visible = visible_text(text)
        self.assertIn("A labelled diagram", visible)
        self.assertIn("the guide", visible)
        self.assertNotIn("diagram.png", visible)
        self.assertNotIn("https://", visible)


class ReadabilityTests(unittest.TestCase):
    def test_simple_text_is_easier_than_dense_text(self):
        simple = readability("The cat sat on the mat. The dog ran fast.")
        dense = readability(
            "Notwithstanding the considerable heterogeneity characterizing contemporary "
            "atmospheric stratification, anthropogenic amplification of radiative forcing "
            "constitutes the predominant mechanism underlying observed perturbations."
        )
        self.assertLess(simple.grade_level, dense.grade_level)
        self.assertGreater(simple.reading_ease, dense.reading_ease)
        self.assertGreaterEqual(dense.words, 20)

    def test_syllable_heuristic(self):
        self.assertEqual(syllables("cat"), 1)
        self.assertEqual(syllables("planet"), 2)
        self.assertGreaterEqual(syllables("photosynthesis"), 4)
        self.assertEqual(syllables(""), 0)

    def test_empty_text(self):
        stats = readability("")
        self.assertEqual(stats.words, 0)
        self.assertEqual(stats.grade_level, 0.0)


class CueTests(unittest.TestCase):
    def test_negation_cues(self):
        self.assertEqual(len(negation_cues("This is not a reason and never was.")), 2)
        self.assertEqual(negation_cues("Cells don't divide here."), ["don't"])
        self.assertEqual(negation_cues("Not only plants but also animals."), [])
        self.assertEqual(negation_cues("No student was absent."), ["No"])

    def test_vague_quantifiers(self):
        self.assertEqual(len(vague_quantifiers("Many students often guess.")), 2)
        self.assertEqual(vague_quantifiers("Which colour absorbs the most light?"), [])
        self.assertEqual(vague_quantifiers("Most of the ozone is here."), [])
        self.assertTrue(vague_quantifiers("Several species are endangered."))

    def test_bloom_aliases(self):
        self.assertEqual(BLOOM_ALIASES["application"], "apply")
        self.assertEqual(BLOOM_ALIASES["synthesis"], "create")


class BloomInferenceTests(unittest.TestCase):
    def test_imperative_directives(self):
        level, verbs, confidence = infer_bloom(
            "Evaluate which instrument is best and justify your choice."
        )
        self.assertEqual(level, "evaluate")
        self.assertEqual(confidence, "high")
        self.assertIn("evaluate", verbs)
        self.assertEqual(infer_bloom("Design a water filter.")[0], "create")
        self.assertEqual(infer_bloom("Explain why ice floats.")[0], "understand")

    def test_short_definitional_question(self):
        level, verbs, confidence = infer_bloom("Which planet is known as the Red Planet?")
        self.assertEqual(level, "remember")
        self.assertEqual(confidence, "low")
        self.assertEqual(verbs, [])

    def test_no_signal(self):
        self.assertIsNone(infer_bloom("Notwithstanding the complexity of the system.")[0])
        self.assertIsNone(
            infer_bloom(
                "Which statement about the considerable heterogeneity of atmospheric "
                "stratification, radiative forcing and observed meteorological "
                "perturbations in the contemporary scientific literature is correct?"
            )[0]
        )
        self.assertIsNone(infer_bloom("Which is the best answer?")[0])


if __name__ == "__main__":
    unittest.main()
