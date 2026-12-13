from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_offer_lot_outcome(self):
        self.before(2)
        result = run(self.path, 'offer_lot', {'lot': 'L4', 'farm': 'Sol', 'process': 'washed', 'grade': 91, 'packs': 1})
        for column, expected in {'sent': 0}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'lots', 'L4'))

    def test_lots_filter(self):
        self.before(3)
        items = query(self.path, 'lots', criteria={'lot': 'L4'})
        self.assertEqual(1, items['total'])
        self.assertEqual('L4', items['items'][0]['lot'])

    def test_offer_lot_idempotent_retry(self):
        self.before(2)
        body = {'lot': 'L4', 'farm': 'Sol', 'process': 'washed', 'grade': 91, 'packs': 1}
        result = run(self.path, 'offer_lot', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'offer_lot', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_offer_lot_stale_write(self):
        self.before(3)
        self.denied('offer_lot', {'lot': 'L4', 'farm': 'Sol', 'process': 'washed', 'grade': 91, 'packs': 1}, 'outdated', expected=0)

    def test_lots_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'lots', 'L4')
        versions = query(self.path, 'lots', 'L4', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_lot(self):
        self.before(2)
        body = {'lot': 'L4', 'farm': 'Sol', 'process': 'washed', 'grade': 91, 'packs': 1}
        del body['lot']
        self.denied('offer_lot', body, 'missing')

    def test_below_committed_after_6(self):
        self.before(6)
        self.denied('offer_lot', {'lot': 'L4', 'farm': 'Sol', 'process': 'washed', 'grade': 92, 'packs': 0}, 'below_committed')

    def test_lot_locked_after_6(self):
        self.before(6)
        self.denied('offer_lot', {'lot': 'L4', 'farm': 'Sol', 'process': 'honey', 'grade': 92, 'packs': 2}, 'lot_locked')
