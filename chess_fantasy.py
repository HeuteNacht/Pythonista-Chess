from chess_config import *
from copy import deepcopy
# 使用绝对路径导入,防止路径错误
from data.logic import zodiac_manager 
import fantasy_strategies

class FantasyManager:
    def __init__(self, board_instance):
        self.board = board_instance
        self.reset_state()

    def reset_state(self):
        self.white_king_alive = True
        self.black_king_alive = True
        self.white_goat_life = 3
        self.black_goat_life = 3
        self.ctx = {} 

    def assign_skills(self, piece, p_type, color, mode, w_data, b_data, custom_config):
        self.ctx = {
            'mode': mode, 'w_data': w_data, 'b_data': b_data, 
            'custom_config': custom_config
        }

        if mode == 'CLASSIC':
            return 

        strategy = fantasy_strategies.get_strategy(mode)
        strategy.assign(piece, p_type, color, **self.ctx)

    def apply_move_modifiers(self, piece, moves, x, y):
        if piece.frozen_turns > 0: return []
        skills = piece.skills
        
        if 'KING_MOVE' in skills:
            self._scan(moves, piece, x, y, [(0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)], 1)
        if 'SNIPER' in skills:
            self._scan(moves, piece, x, y, [(1,1),(1,-1),(-1,1),(-1,-1)], 8)
        if 'GHOST' in skills:
            for dx, dy in [(1,1),(1,-1),(-1,1),(-1,-1)]:
                nx, ny = x + dx*2, y + dy*2
                if self.board.in_bounds(nx, ny):
                    target = self.board.grid[nx][ny]
                    if target is None or target.color != piece.color:
                        moves.append((nx, ny))
        
        final_moves = []
        for mx, my in moves:
            target = self.board.grid[mx][my]
            if target and 'BUNKER' in target.skills:
                if abs(mx - x) > 1 or abs(my - y) > 1: continue
            final_moves.append((mx, my))
        return final_moves

    def _scan(self, moves, piece, x, y, dirs, max_steps):
        for dx, dy in dirs:
            for i in range(1, max_steps + 1):
                nx, ny = x + dx * i, y + dy * i
                if not self.board.in_bounds(nx, ny): break
                target = self.board.grid[nx][ny]
                dist_valid = True
                if target and 'BUNKER' in target.skills:
                    if abs(nx - x) > 1 or abs(ny - y) > 1: dist_valid = False
                
                if target is None:
                    moves.append((nx, ny))
                else:
                    if target.color != piece.color and dist_valid:
                        moves.append((nx, ny))
                    break

    def on_move_complete(self, piece, start_pos, end_pos, captured_piece):
        # [核心修复] 将变量定义移到最顶层,防止 UnboundLocalError
        sx, sy = start_pos
        ex, ey = end_pos
        
        if not piece: return ""
        
        skills = piece.skills
        
        # 1. 爆炸
        if 'EXPLODE' in skills and captured_piece:
            for dx in [-1, 0, 1]:
                for dy in [-1, 0, 1]:
                    nx, ny = ex + dx, ey + dy
                    if self.board.in_bounds(nx, ny):
                        victim = self.board.grid[nx][ny]
                        if victim:
                            self.board.grid[nx][ny] = None 
                            if nx == ex and ny == ey: piece = None 
            return "(BOOM!)"
            
        # 2. 冻结 (之前这里会因为找不到 ex 而崩溃)
        if 'FREEZE' in skills:
            affected = False
            for dx in [-1, 0, 1]:
                for dy in [-1, 0, 1]:
                    nx, ny = ex + dx, ey + dy
                    if self.board.in_bounds(nx, ny):
                        victim = self.board.grid[nx][ny]
                        if victim and victim.color != piece.color:
                            victim.frozen_turns = 2
                            affected = True
            if affected: return "(FROZEN!)"
            
        return ""

    def is_attack_valid(self, attacker, target_x, target_y):
        if attacker.frozen_turns > 0: return False
        return True

    def get_goat_interaction(self, start, end):
        sx, sy = start; ex, ey = end
        piece = self.board.grid[sx][sy]
        if not piece: return [], 0
        skills = piece.skills
        options = []; max_select = 0
        current_life = self.white_goat_life if piece.color == 'w' else self.black_goat_life
        target = self.board.grid[ex][ey]
        is_capture = target is not None
        
        if 'TRIPLE_SHEEP' in skills and not is_capture:
            possible_jumps = self.board.get_knight_jumps(ex, ey)
            for jx, jy in possible_jumps:
                if self.board.grid[jx][jy] is None: options.append((jx, jy))
            max_select = max(0, current_life - 1)
        elif 'DEATH_DESCENT' in skills and is_capture:
            start_jumps = self.board.get_knight_jumps(sx, sy)
            for jx, jy in start_jumps:
                if (jx, jy) == (ex, ey): continue
                victim = self.board.grid[jx][jy]
                if victim and victim.color != piece.color: options.append((jx, jy))
            max_select = max(0, current_life - 1)
        return options, max_select

    def execute_goat_logic(self, piece, start_pos, end_pos, extra_targets):
        move_note = ""
        skills = piece.skills
        target = self.board.grid[end_pos[0]][end_pos[1]]
        is_capture = target is not None
        
        if target:
            t_skills = target.skills
            if ('TRIPLE_SHEEP' in t_skills or 'DEATH_DESCENT' in t_skills) and 'IMMORTAL_CLONE' not in t_skills:
                if target.color == 'w': self.white_goat_life = max(0, self.white_goat_life - 1)
                else: self.black_goat_life = max(0, self.black_goat_life - 1)

        self.board.clear_clones_by_id(piece.group_id, exclude_pos=start_pos)

        if 'TRIPLE_SHEEP' in skills and not is_capture:
            count = 0
            for tx, ty in extra_targets:
                if self.board.grid[tx][ty] is None:
                    clone = deepcopy(piece)
                    self.board.grid[tx][ty] = clone
                    count += 1
            if count > 0: move_note = f"(SPLIT x{count})"
            else: move_note = "(MERGED)"

        elif 'DEATH_DESCENT' in skills and is_capture:
            count = 0
            for tx, ty in extra_targets:
                victim = self.board.grid[tx][ty]
                if victim and victim.color != piece.color:
                    clone = deepcopy(piece)
                    self.board.grid[tx][ty] = clone
                    count += 1
            if count > 0: move_note = f"(DEATH x{count+1})"
            else: move_note = "(MERGED)"
            
        return move_note
