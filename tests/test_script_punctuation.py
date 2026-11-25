import unittest
import pipeline

class ScriptPunctuationTests(unittest.TestCase):
    def test_valid_scripts_pass(self):
        valid_samples = [
            "French artificial intelligence champion Mistral has officially secured a record three point five billion dollar funding round.",
            "Led by Samsung, the landmark capital raise vaults Mistral's valuation to twenty four billion dollars, cementing Europe's largest tech round.",
            "Arthur Mensch said, \"We are expanding into sovereign enterprise cloud.\" This is Europe's moment.",
            "First sentence. Second sentence, with a comma. Third sentence, with 'single quotes' and \"double quotes\"."
        ]
        for s in valid_samples:
            forbidden = pipeline.validate_script_punctuation(s)
            self.assertEqual(forbidden, [], f"Expected no forbidden characters for valid script: {s}")

    def test_forbidden_characters_detected(self):
        # Hyphens
        self.assertIn("-", pipeline.validate_script_punctuation("twenty-four billion"))
        self.assertIn("-", pipeline.validate_script_punctuation("three-point-five"))
        self.assertIn("-", pipeline.validate_script_punctuation("open-weight"))

        # Em-dashes and en-dashes
        self.assertIn("—", pipeline.validate_script_punctuation("dollars—cementing"))
        self.assertIn("–", pipeline.validate_script_punctuation("models–accelerating"))

        # Colons and semicolons
        self.assertIn(":", pipeline.validate_script_punctuation("evolution: expanding"))
        self.assertIn(";", pipeline.validate_script_punctuation("Europe; France"))

        # Parentheses and brackets
        self.assertIn("(", pipeline.validate_script_punctuation("Mistral (France)"))
        self.assertIn(")", pipeline.validate_script_punctuation("Mistral (France)"))
        self.assertIn("[", pipeline.validate_script_punctuation("Mistral [France]"))

        # Symbols
        self.assertIn("$", pipeline.validate_script_punctuation("$24 billion"))
        self.assertIn("%", pipeline.validate_script_punctuation("64% less"))
        self.assertIn("/", pipeline.validate_script_punctuation("and/or"))
        self.assertIn("_", pipeline.validate_script_punctuation("under_score"))

        # Digits must be spelled out; ellipses break TTS continuity
        self.assertIn("2", pipeline.validate_script_punctuation("raised 2 billion"))
        self.assertIn("...", pipeline.validate_script_punctuation("and then... nothing"))

    def test_empty_script_rejected(self):
        self.assertEqual(pipeline.validate_script_punctuation(""), ["<empty_script>"])
        self.assertEqual(pipeline.validate_script_punctuation("   "), ["<empty_script>"])
