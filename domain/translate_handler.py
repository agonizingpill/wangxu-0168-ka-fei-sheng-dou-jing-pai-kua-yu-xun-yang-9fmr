"""目录译名。业务写入与关联状态变更共享一个事务。"""
import unicodedata
from domain.renditions import RenditionsRecord as Model
from runtime.validation import require, shape, check

TABLE = 'renditions'
COMMAND = 'translate'
TITLE = '目录译名'
INPUTS = {
    'translation': 'str',
    'locale': 'str',
    'spelling': 'str',
    'farm': 'str',
    'approved': 'bool',
}
OUTPUTS = ['folded']


def apply(_u, body):
    shape(body, INPUTS)
    translation = check('translation', body['translation'], str)
    locale = check('locale', body['locale'], str)
    spelling = check('spelling', body['spelling'], str)
    farm = check('farm', body['farm'], str)
    approved = check('approved', body['approved'], bool)
    one = _u.one
    rows = _u.rows
    old = _u.one(TABLE, translation)
    require(one('estates', farm), 'unknown_estate')
    require(not old or old['farm'] == farm, 'alias_reassigned')
    require(locale in ('zh', 'en', 'es', 'pt', 'ja'), 'language_unsupported')
    folded = ''.join((c for c in unicodedata.normalize('NFKD', spelling.casefold()) if c.isalnum()))
    require(folded, 'empty_alias')
    if approved:
        require(not any((t['approved'] and t['translation'] != translation and (t['locale'] == locale) and (t['folded'] == folded) and (t['farm'] == farm) for t in rows('renditions'))), 'duplicate_alias')
    return _u.save(TABLE, {
        'translation': translation,
        'locale': locale,
        'spelling': spelling,
        'farm': farm,
        'approved': approved,
        'folded': folded,
    })
