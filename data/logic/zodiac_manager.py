# data/logic/zodiac_manager.py
from data.logic import zodiac_horse
from data.logic import zodiac_goat

# 注册表:将中文生肖名映射到具体模块
ZODIAC_MODULES = {
    '马': zodiac_horse,
    '羊': zodiac_goat
}

def apply_zodiac_skills(piece, p_type, color, zodiac_name, is_benmingnian):
    """
    根据生肖名称分发处理逻辑
    """
    handler = ZODIAC_MODULES.get(zodiac_name)
    if handler:
        handler.apply_effect(piece, p_type, color, is_benmingnian)
