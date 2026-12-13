"""样包寄发。业务写入与关联状态变更共享一个事务。"""

from domain.shipments import ShipmentsRecord as Model
from runtime.validation import require, shape, check

TABLE = 'shipments'
COMMAND = 'reserve'
TITLE = '样包寄发'
INPUTS = {
    'parcel': 'str',
    'search': 'str',
    'lot': 'str',
    'buyer': 'str',
}
OUTPUTS = ['remaining']


def apply(_u, body):
    shape(body, INPUTS)
    parcel = check('parcel', body['parcel'], str)
    search = check('search', body['search'], str)
    lot = check('lot', body['lot'], str)
    buyer = check('buyer', body['buyer'], str)
    one = _u.one
    save = _u.save
    old = _u.one(TABLE, parcel)
    require(not old, 'already_shipped')
    short = one('shortlists', search)
    require(short and lot in short['choices'], 'not_shortlisted')
    name, version, estate_revision, lot_revision = short['proofs'][lot]
    sample = one('lots', lot)
    require(one('renditions', name)['rev'] == version, 'translation_changed')
    require(one('estates', sample['farm'])['rev'] == estate_revision, 'estate_changed')
    require(sample['rev'] == lot_revision and sample['sent'] < sample['packs'], 'resample')
    sample['sent'] += 1
    remaining = sample['packs'] - sample['sent']
    save('lots', sample)
    return _u.save(TABLE, {
        'parcel': parcel,
        'search': search,
        'lot': lot,
        'buyer': buyer,
        'remaining': remaining,
    })
