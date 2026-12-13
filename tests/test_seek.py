from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_seek_outcome(self):
        self.before(4)
        result = run(self.path, 'seek', {'search': 'Q', 'locale': 'pt', 'term': 'sao sol', 'process': 'washed', 'meters': 1500})
        for column, expected in {'choices': ['L4', 'L5']}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'shortlists', 'Q'))

    def test_shortlists_filter(self):
        self.before(5)
        items = query(self.path, 'shortlists', criteria={'search': 'Q'})
        self.assertEqual(1, items['total'])
        self.assertEqual('Q', items['items'][0]['search'])

    def test_seek_idempotent_retry(self):
        self.before(4)
        body = {'search': 'Q', 'locale': 'pt', 'term': 'sao sol', 'process': 'washed', 'meters': 1500}
        result = run(self.path, 'seek', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'seek', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_seek_stale_write(self):
        self.before(5)
        self.denied('seek', {'search': 'Q', 'locale': 'pt', 'term': 'sao sol', 'process': 'washed', 'meters': 1500}, 'outdated', expected=0)

    def test_shortlists_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'shortlists', 'Q')
        versions = query(self.path, 'shortlists', 'Q', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_search(self):
        self.before(4)
        body = {'search': 'Q', 'locale': 'pt', 'term': 'sao sol', 'process': 'washed', 'meters': 1500}
        del body['search']
        self.denied('seek', body, 'missing')

    def test_catalog_untranslated_after_4(self):
        self.before(4)
        self.denied('seek', {'search': 'Z', 'locale': 'ja', 'term': 'ソル', 'process': 'washed', 'meters': 1500}, 'catalog_untranslated')
