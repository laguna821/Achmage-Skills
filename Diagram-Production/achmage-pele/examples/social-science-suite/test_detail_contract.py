import copy,json,unittest
from pathlib import Path
from detail_contract import validate_details

class DetailContractTests(unittest.TestCase):
    def setUp(self):
        base={'source':'data','n':10,'meaning':'Meaning','method':'Method','caveat':'Limit'}
        self.a={'datasets':{'data':{}},'details':{'e':dict(base,id='e',value=1,ci=[0,2]),'c':dict(base,id='c',type='concept',label='Role',related=['e'])}}
    def test_concept_and_estimate(self):
        self.assertEqual(validate_details(self.a),{'records':2,'concepts':1})
    def test_missing_estimate_ci_is_not_silently_skipped(self):
        del self.a['details']['e']['ci']
        with self.assertRaisesRegex(AssertionError,'missing estimate'):validate_details(self.a)
    def test_unknown_concept_link(self):
        self.a['details']['c']['related']=['unknown']
        with self.assertRaisesRegex(AssertionError,'unknown related'):validate_details(self.a)
    def test_current_completed_benchmark(self):
        a=json.loads((Path(__file__).parent/'output/analyses.json').read_text(encoding='utf-8'))
        self.assertEqual(validate_details(a)['concepts'],88)

if __name__=='__main__':unittest.main()
