"""竞拍留样额度。业务写入与关联状态变更共享一个事务。"""

from domain.lots import LotsRecord as Model
from runtime.validation import require, shape, check

TABLE = 'lots'
COMMAND = 'offer_lot'
TITLE = '竞拍留样额度'
INPUTS = {
    'lot': 'str',
    'farm': 'str',
    'process': 'str',
    'grade': 'int',
    'packs': 'int',
}
OUTPUTS = ['sent']


def apply(_u, body):
    shape(body, INPUTS)
    lot = check('lot', body['lot'], str)
    farm = check('farm', body['farm'], str)
    process = check('process', body['process'], str)
    grade = check('grade', body['grade'], int)
    packs = check('packs', body['packs'], int)
    one = _u.one
    old = _u.one(TABLE, lot)
    estate = one('estates', farm)
    require(estate, 'farm_unknown')
    require(estate['certified'] or packs == 0, 'certification_pending')
    require(process in ('natural', 'washed', 'honey'), 'unlisted_process')
    require(0 <= grade <= 100 and packs >= 0, 'lot_range')
    sent = old['sent'] if old else 0
    require(packs >= sent, 'below_committed')
    if sent:
        require(farm == old['farm'] and process == old['process'], 'lot_locked')
    return _u.save(TABLE, {
        'lot': lot,
        'farm': farm,
        'process': process,
        'grade': grade,
        'packs': packs,
        'sent': sent,
    })
