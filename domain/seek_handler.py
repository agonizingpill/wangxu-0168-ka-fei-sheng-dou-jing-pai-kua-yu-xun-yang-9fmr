"""跨语寻样。业务写入与关联状态变更共享一个事务。"""
import unicodedata
from domain.shortlists import ShortlistsRecord as Model
from runtime.validation import require, shape, check

TABLE = 'shortlists'
COMMAND = 'seek'
TITLE = '跨语寻样'
INPUTS = {
    'search': 'str',
    'locale': 'str',
    'term': 'str',
    'process': 'str',
    'meters': 'int',
}
OUTPUTS = ['choices', 'proofs']


def apply(_u, body):
    shape(body, INPUTS)
    search = check('search', body['search'], str)
    locale = check('locale', body['locale'], str)
    term = check('term', body['term'], str)
    process = check('process', body['process'], str)
    meters = check('meters', body['meters'], int)
    one = _u.one
    rows = _u.rows

    require(0 < meters <= 3500, 'altitude_target')
    require(any((t['locale'] == locale for t in rows('renditions'))), 'catalog_untranslated')
    require(process in ('natural', 'washed', 'honey'), 'unlisted_process')
    needle = ''.join((c for c in unicodedata.normalize('NFKD', term.casefold()) if c.isalnum()))
    require(needle, 'empty_query')
    matching = {}
    for alias in rows('renditions'):
        if alias['approved'] and alias['locale'] == locale and (needle in alias['folded']):
            penalty = len(alias['folded']) - len(needle)
            matching[alias['farm']] = min((penalty, alias['translation'], alias['rev']), matching.get(alias['farm'], (penalty + 1,)))
    ranked = []
    proofs = {}
    for sample in rows('lots'):
        if sample['farm'] not in matching or sample['process'] != process or sample['sent'] >= sample['packs']:
            continue
        estate = one('estates', sample['farm'])
        if not estate['certified']:
            continue
        distance, name, version = matching[sample['farm']]
        score = sample['grade'] * 50 - abs(estate['altitude'] - meters)
        ranked.append((distance, -score, sample['lot']))
        proofs[sample['lot']] = [name, version, estate['rev'], sample['rev']]
    choices = [item[2] for item in sorted(ranked)]
    return _u.save(TABLE, {
        'search': search,
        'locale': locale,
        'term': term,
        'process': process,
        'meters': meters,
        'choices': choices,
        'proofs': proofs,
    })
