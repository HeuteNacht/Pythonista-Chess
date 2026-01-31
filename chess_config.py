import datetime

# --- 棋盘基础 ---
COLS, ROWS = 8, 8
SQUARE_SIZE = 80
BOARD_OFFSET_X, BOARD_OFFSET_Y = 80, 80

# --- 配色方案 (护眼木纹风) ---
LIGHT_SQ = '#f0d9b5'  # 浅色格
DARK_SQ = '#b58863'   # 深色格
SELECTED_SQ = '#829769' # 选中高亮
CHECK_SQ = '#ff4d4d'    # 将军高亮
BG_COLOR = '#222'       # 背景色

# --- 羊/克隆模式 特殊高亮 ---
CLONE_HINT_COLOR = '#3498db' # 分身放置点 (蓝)
KILL_HINT_COLOR = '#e74c3c'  # 死神降临点 (红)
CONFIRM_COLOR = '#f1c40f'    # 确认按钮色 (黄)

# --- 棋子符号 (Unicode) ---
PIECES = {
    'w': {'K': '♔', 'Q': '♕', 'R': '♖', 'B': '♗', 'N': '♘', 'P': '♙'},
    'b': {'K': '♚', 'Q': '♛', 'R': '♜', 'B': '♝', 'N': '♞', 'P': '♟'}
}

# --- 特殊形态图标 (生肖模式用) ---
ALT_SYMBOLS = {
    'UNICORN_KNIGHT': '🦄', # 白方独角兽
    'DREAD_KNIGHT': '👹'    # 黑方恐惧骑士
}

# --- 技能图标 (用于调试或扩展显示) ---
SKILL_ICONS = {
    'EXPLODE': '💥', 'KING_MOVE': '👑', 'SNIPER': '🔭',
    'GHOST': '👻', 'UNICORN': '🦄', 'DREAD': '👹',
    'FREEZE': '❄️', 'BUNKER': '🛡️', 'DUAL_KING': '⚔️',
    'TRIPLE_SHEEP': '☁️', 'DEATH_DESCENT': '💀', 'IMMORTAL_CLONE': '♾️'
}

# --- 棋谱记录映射 ---
NOTATION_MAP = {'K': 'K', 'Q': 'Q', 'R': 'R', 'B': 'B', 'N': 'N', 'P': ''}
FILE_MAP = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']

# --- 棋子价值 (用于简单AI估值) ---
PIECE_VALUES = {'P': 100, 'N': 320, 'B': 330, 'R': 500, 'Q': 900, 'K': 20000}

# --- 生肖与星座数据 ---
ZODIACS = ['鼠', '牛', '虎', '兔', '龙', '蛇', '马', '羊', '猴', '鸡', '狗', '猪']
CONSTELLATIONS = ['白羊', '金牛', '双子', '巨蟹', '狮子', '处女', '天秤', '天蝎', '射手', '摩羯', '水瓶', '双鱼']

def get_current_year_zodiac():
    """计算当前年份的生肖"""
    # 1900年是鼠年
    # 2026 - 1900 = 126; 126 % 12 = 6 (马)
    idx = (datetime.datetime.now().year - 1900) % 12
    return ZODIACS[idx]

CURRENT_YEAR_ZODIAC = get_current_year_zodiac()

# --- 经典幻想模式的默认技能 (Classic Fantasy) ---
FANTASY_CONFIG = {
    'N': ['KING_MOVE'], # 骑士全能
    'R': ['SNIPER'],    # 车狙击
    'P': ['EXPLODE']    # 兵自爆
}

# --- 技能库 (用于自定义模式菜单) ---
SKILL_LIBRARY = {
    'P': {'EXPLODE': '自爆 (Explode)'},
    'N': {'KING_MOVE': '全能 (King Move)', 'UNICORN': '嘲讽 (Taunt)', 'DREAD': '恐惧 (Dread)', 'TRIPLE_SHEEP': '三羊 (Clones)', 'DEATH_DESCENT': '死神 (Reaper)'},
    'B': {'GHOST': '幽灵 (Ghost)'},
    'R': {'SNIPER': '狙击 (Sniper)'},
    'Q': {}, # 后通常不加技能,太强了
    'K': {'FREEZE': '冻结 (Freeze)', 'BUNKER': '地堡 (Bunker)'}
}
