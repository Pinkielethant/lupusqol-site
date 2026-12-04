from django.test import SimpleTestCase

from .scoring import calculate_score


class ScoringTests(SimpleTestCase):
    def test_control_example(self):
        scores = [4, 3, 2, 4, 4, 3, 3, 1]

        result = calculate_score(scores)

        self.assertEqual(result, 75)