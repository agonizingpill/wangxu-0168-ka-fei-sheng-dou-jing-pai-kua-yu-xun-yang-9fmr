from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_reserve_outcome(self):
        self.before(5)
        result = run(self.path, 'reserve', {'parcel': 'P', 'search': 'Q', 'lot': 'L4', 'buyer': 'Lin'})
        for column, expected in {'remaining': 0}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'shipments', 'P'))

    def test_shipments_filter(self):
        self.before(6)
        items = query(self.path, 'shipments', criteria={'parcel': 'P'})
        self.assertEqual(1, items['total'])
        self.assertEqual('P', items['items'][0]['parcel'])

    def test_reserve_idempotent_retry(self):
        self.before(5)
        body = {'parcel': 'P', 'search': 'Q', 'lot': 'L4', 'buyer': 'Lin'}
        result = run(self.path, 'reserve', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'reserve', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_reserve_stale_write(self):
        self.before(6)
        self.denied('reserve', {'parcel': 'P', 'search': 'Q', 'lot': 'L4', 'buyer': 'Lin'}, 'outdated', expected=0)

    def test_shipments_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'shipments', 'P')
        versions = query(self.path, 'shipments', 'P', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_parcel(self):
        self.before(5)
        body = {'parcel': 'P', 'search': 'Q', 'lot': 'L4', 'buyer': 'Lin'}
        del body['parcel']
        self.denied('reserve', body, 'missing')

    def test_already_shipped_after_6(self):
        self.before(6)
        self.denied('reserve', {'parcel': 'P', 'search': 'Q', 'lot': 'L5', 'buyer': 'Lin'}, 'already_shipped')

    def test_resample_after_6(self):
        self.before(6)
        self.denied('reserve', {'parcel': 'P2', 'search': 'Q', 'lot': 'L4', 'buyer': 'Liu'}, 'resample')

    def test_translation_changed_after_9(self):
        self.before(9)
        self.denied('reserve', {'parcel': 'P3', 'search': 'Q', 'lot': 'L5', 'buyer': 'Lin'}, 'translation_changed')
