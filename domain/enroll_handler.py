"""庄园溯源。业务写入与关联状态变更共享一个事务。"""
import re
from domain.estates import EstatesRecord as Model
from runtime.validation import require, shape, check

TABLE = 'estates'
COMMAND = 'enroll'
TITLE = '庄园溯源'
INPUTS = {
    'farm': 'str',
    'country': 'str',
    'altitude': 'int',
    'certified': 'bool',
}
OUTPUTS = []


def apply(_u, body):
    shape(body, INPUTS)
    farm = check('farm', body['farm'], str)
    country = check('country', body['country'], str)
    altitude = check('altitude', body['altitude'], int)
    certified = check('certified', body['certified'], bool)

    old = _u.one(TABLE, farm)
    require(0 < altitude <= 3500, 'elevation_range')
    require(re.fullmatch('[A-Z]{2}', country), 'country_format')
    if old:
        require(old['country'] == country, 'estate_relocation')
    return _u.save(TABLE, {
        'farm': farm,
        'country': country,
        'altitude': altitude,
        'certified': certified,
    })
