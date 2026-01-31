from chess_config import *
# 引入生肖管理器 (模块化设计的核心)
from data.logic import zodiac_manager 

class BaseStrategy:
    def assign(self, piece, p_type, color, **kwargs):
        pass

class ClassicFantasyStrategy(BaseStrategy):
    """
    处理 'CLASSIC' (无技能) 和 'CLASSIC_FANTASY' (默认技能)
    """
    def assign(self, piece, p_type, color, **kwargs):
        mode = kwargs.get('mode', 'CLASSIC')
        
        if mode == 'CLASSIC':
            # 纯经典模式:清空所有技能
            piece.skills = []
        else:
            # 经典幻想模式:加载 config 中的默认配置
            piece.skills = list(FANTASY_CONFIG.get(p_type, []))

class CustomStrategy(BaseStrategy):
    """自定义模式:从 UI 传递的字典中读取配置"""
    def assign(self, piece, p_type, color, **kwargs):
        custom_config = kwargs.get('custom_config')
        if custom_config:
            player_conf = custom_config.get(color, {})
            piece.skills = list(player_conf.get(p_type, []))

class TrumpBidenStrategy(BaseStrategy):
    """剧情模式"""
    def assign(self, piece, p_type, color, **kwargs):
        # 基础兵种继承经典幻想能力
        piece.skills = list(FANTASY_CONFIG.get(p_type, []))
        # 特殊王
        if p_type == 'K':
            if color == 'b': piece.skills.append('FREEZE') # 懂王
            if color == 'w': piece.skills.append('BUNKER') # 拜登

class ZodiacStrategy(BaseStrategy):
    """
    生肖模式 (净化版)
    逻辑:不加载任何默认技能,完全委托给 zodiac_manager 处理。
    """
    def assign(self, piece, p_type, color, **kwargs):
        w_data = kwargs.get('w_data') # 白方选的生肖 (如 '马')
        b_data = kwargs.get('b_data') # 黑方选的生肖
        
        # 确定当前棋子归属方的生肖
        user_zodiac = w_data if color == 'w' else b_data
        
        # 判断是否本命年
        is_benmingnian = (user_zodiac == CURRENT_YEAR_ZODIAC)
        
        # 调用 data/logic 下的具体模块
        zodiac_manager.apply_zodiac_skills(piece, p_type, color, user_zodiac, is_benmingnian)

class ConstellationStrategy(BaseStrategy):
    """星座模式 (预留接口)"""
    def assign(self, piece, p_type, color, **kwargs):
        pass

# --- 工厂函数 ---
def get_strategy(mode):
    if mode == 'CUSTOM': return CustomStrategy()
    if mode == 'TRUMP_VS_BIDEN': return TrumpBidenStrategy()
    if mode == 'ZODIAC': return ZodiacStrategy()
    if mode == 'CONSTELLATION': return ConstellationStrategy()
    
    # 默认返回经典/经典幻想策略
    return ClassicFantasyStrategy()
