"""咖啡生豆竞拍跨语寻样。按命令和资源名称注册业务入口。"""
from domain import enroll_handler
from domain import translate_handler
from domain import offer_lot_handler
from domain import seek_handler
from domain import reserve_handler

ACTIONS = {
    'enroll': enroll_handler,
    'translate': translate_handler,
    'offer_lot': offer_lot_handler,
    'seek': seek_handler,
    'reserve': reserve_handler,
}
TABLES = {module.TABLE: module.Model for module in ACTIONS.values()}
NAME = '咖啡生豆竞拍跨语寻样'
