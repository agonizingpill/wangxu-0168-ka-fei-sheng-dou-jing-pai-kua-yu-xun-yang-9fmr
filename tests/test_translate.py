from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_translate_outcome(self):
        self.before(1)
        result = run(self.path, 'translate', {'translation': 'PT', 'locale': 'pt', 'spelling': 'Fazenda São Sol', 'farm': 'Sol', 'approved': True})
        for column, expected in {'folded': 'fazendasaosol'}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'renditions', 'PT'))

    def test_renditions_filter(self):
        self.before(2)
        items = query(self.path, 'renditions', criteria={'translation': 'PT'})
        self.assertEqual(1, items['total'])
        self.assertEqual('PT', items['items'][0]['translation'])

    def test_translate_idempotent_retry(self):
        self.before(1)
        body = {'translation': 'PT', 'locale': 'pt', 'spelling': 'Fazenda São Sol', 'farm': 'Sol', 'approved': True}
        result = run(self.path, 'translate', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'translate', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_translate_stale_write(self):
        self.before(2)
        self.denied('translate', {'translation': 'PT', 'locale': 'pt', 'spelling': 'Fazenda São Sol', 'farm': 'Sol', 'approved': True}, 'outdated', expected=0)

    def test_renditions_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'renditions', 'PT')
        versions = query(self.path, 'renditions', 'PT', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_translation(self):
        self.before(1)
        body = {'translation': 'PT', 'locale': 'pt', 'spelling': 'Fazenda São Sol', 'farm': 'Sol', 'approved': True}
        del body['translation']
        self.denied('translate', body, 'missing')

    def test_duplicate_alias_after_2(self):
        self.before(2)
        self.denied('translate', {'translation': 'PT2', 'locale': 'pt', 'spelling': 'Fazenda Sao Sol', 'farm': 'Sol', 'approved': True}, 'duplicate_alias')
