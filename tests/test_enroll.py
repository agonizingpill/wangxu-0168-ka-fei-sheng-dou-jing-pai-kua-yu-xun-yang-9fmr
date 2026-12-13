from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_enroll_outcome(self):
        self.before(0)
        result = run(self.path, 'enroll', {'farm': 'Sol', 'country': 'BR', 'altitude': 1430, 'certified': True})
        for column, expected in {'country': 'BR'}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'estates', 'Sol'))

    def test_estates_filter(self):
        self.before(1)
        items = query(self.path, 'estates', criteria={'farm': 'Sol'})
        self.assertEqual(1, items['total'])
        self.assertEqual('Sol', items['items'][0]['farm'])

    def test_enroll_idempotent_retry(self):
        self.before(0)
        body = {'farm': 'Sol', 'country': 'BR', 'altitude': 1430, 'certified': True}
        result = run(self.path, 'enroll', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'enroll', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_enroll_stale_write(self):
        self.before(1)
        self.denied('enroll', {'farm': 'Sol', 'country': 'BR', 'altitude': 1430, 'certified': True}, 'outdated', expected=0)

    def test_estates_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'estates', 'Sol')
        versions = query(self.path, 'estates', 'Sol', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_farm(self):
        self.before(0)
        body = {'farm': 'Sol', 'country': 'BR', 'altitude': 1430, 'certified': True}
        del body['farm']
        self.denied('enroll', body, 'missing')

    def test_estate_relocation_after_1(self):
        self.before(1)
        self.denied('enroll', {'farm': 'Sol', 'country': 'PE', 'altitude': 1450, 'certified': True}, 'estate_relocation')
