# data/logic/zodiac_goat.py
import sys
import os

# --- Pythonista 路径修正 ---
current_path = os.path.abspath(__file__)
logic_dir = os.path.dirname(current_path)
data_dir = os.path.dirname(logic_dir)
root_dir = os.path.dirname(data_dir)

if root_dir not in sys.path:
    sys.path.append(root_dir)
# -------------------------

def apply_effect(piece, p_type, color, is_benmingnian):
    if p_type == 'N':
        # 1. 基础能力
        piece.skills.append('TRIPLE_SHEEP' if color == 'w' else 'DEATH_DESCENT')
        
        # 2. 本命年加成 (分身不消耗生命)
        if is_benmingnian:
            piece.skills.append('IMMORTAL_CLONE')
