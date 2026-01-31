# data/logic/zodiac_horse.py
import sys
import os

# --- Pythonista 路径修正 (确保能找到根目录的 config) ---
current_path = os.path.abspath(__file__)
logic_dir = os.path.dirname(current_path)
data_dir = os.path.dirname(logic_dir)
root_dir = os.path.dirname(data_dir)

if root_dir not in sys.path:
    sys.path.append(root_dir)
# ---------------------------------------------------

from chess_config import ALT_SYMBOLS

def apply_effect(piece, p_type, color, is_benmingnian):
    if p_type == 'N':
        # 1. 基础能力
        piece.skills.append('UNICORN' if color == 'w' else 'DREAD')
        
        # 2. 图标替换
        if color == 'w': 
            piece.alt_symbol = ALT_SYMBOLS.get('UNICORN_KNIGHT')
        else: 
            piece.alt_symbol = ALT_SYMBOLS.get('DREAD_KNIGHT')

        # 3. 本命年加成 (双王)
        if is_benmingnian:
            piece.skills.append('DUAL_KING')
