import unittest

from disaster_assistant.localization import (
    contains_term,
    expand_localized_terms,
    normalize_area,
    normalize_token,
)


class TestLocalization(unittest.TestCase):
    def test_normalize_token(self):
        self.assertEqual(normalize_token(" Blocked-Route "), "blocked_route")
        self.assertEqual(normalize_token("Temporary Shelter"), "temporary_shelter")

    def test_normalize_area_aliases(self):
        self.assertEqual(normalize_area("Colombo"), "colombo")
        self.assertEqual(normalize_area("කොළඹ"), "colombo")
        self.assertEqual(normalize_area("Rathnapura"), "ratnapura")
        self.assertEqual(normalize_area("රත්නපුර"), "ratnapura")
        self.assertEqual(normalize_area("කෑගල්ල"), "kegalle")

    def test_expand_localized_terms(self):
        expanded = expand_localized_terms("කොළඹ ගංවතුර තත්ත්වය කොහොමද?")
        self.assertIn("flood", expanded)

    def test_contains_term_word_boundary_and_negation(self):
        self.assertFalse(contains_term("check facebook page", "book"))
        self.assertFalse(contains_term("there is no flood here", "flood"))
        self.assertTrue(contains_term("there is a flood in colombo", "flood"))


if __name__ == "__main__":
    unittest.main()
