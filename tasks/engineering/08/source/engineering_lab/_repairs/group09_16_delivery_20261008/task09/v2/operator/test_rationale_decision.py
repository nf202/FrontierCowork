"""Generic public-requirement tests; no actual solver candidate is inspected."""
import unittest
from rationale_decision import rationale_decision


class RationaleTests(unittest.TestCase):
    def test_short_substantive_string(self):
        self.assertTrue(rationale_decision('Use datum A; reject scan noise.')['accepted'])

    def test_plain_string(self):
        text = 'Use the top-face datum from the drawing. Scan residuals indicate noise, so retain nominal pocket dimensions.'
        self.assertTrue(rationale_decision(text)['accepted'])

    def test_generic_source_paraphrase(self):
        self.assertTrue(rationale_decision('The origin stays at the top surface; optical samples reveal a local defect, not a translated part.')['accepted'])

    def test_nested_object(self):
        value = {'rationale': {'datum': 'Use top face at Z14 and left fixture shoulder.',
                              'metrology': 'Reject scan outliers because drawing dimensions govern.'}}
        self.assertTrue(rationale_decision(value)['accepted'])

    def test_contextual_keys(self):
        value = {'datum_A': 'top face at Z14', 'metrology': 'nominal drawing is preferred over scan noise'}
        self.assertTrue(rationale_decision(value)['accepted'])

    def test_list(self):
        self.assertTrue(rationale_decision(['Use datum A at the top face.', 'Scan residuals are noise.'])['accepted'])

    def test_metadata_does_not_contribute(self):
        self.assertTrue(rationale_decision({'notes': 'Use drawing datum; reject scan noise.',
                                            'count': 10, 'verified': True, 'optional': None})['accepted'])

    def test_chinese(self):
        self.assertTrue(rationale_decision('采用顶面为基准，依据图纸公差忽略扫描噪声。')['accepted'])

    def test_empty_structures_rejected(self):
        for value in ('', '  ', None, True, False, 42, 3.1, {}, [], {'datum': '', 'metrology': []},
                      {'rationale': {'more': [None, {}, [], ' ']}}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                rationale_decision(value)

    def test_irrelevant_even_with_semantic_keys(self):
        for value in ('I enjoyed reading this novel and making dinner for my friends.' * 8,
                      {'datum': 'The cats are sleeping by the window.', 'metrology': 'I choose pizza for dinner.'},
                      {'datum': True, 'metrology': 9000}, ['datum', 'scan', 'nominal'],
                      {'datum': 'top face', 'metrology': 'scan'}, {'datum': 'Use top face at Z14', 'unrelated': 'Good weather'}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                rationale_decision(value)


if __name__ == '__main__':
    unittest.main()
