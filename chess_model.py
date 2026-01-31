from chess_config import *
import random
import uuid
import gc  # 引入垃圾回收
from copy import deepcopy
from chess_fantasy import FantasyManager

class Piece:
    def __init__(self, color, p_type):
        self.color = color
        self.type = p_type
        self.has_moved = False
        self.frozen_turns = 0 
        self.skills = []
        self.group_id = str(uuid.uuid4())
        self.alt_symbol = None

    def get_symbol(self):
        if self.alt_symbol: return self.alt_symbol
        return PIECES[self.color][self.type]

class Board:
    def __init__(self, mode='CLASSIC', w_data=None, b_data=None, custom_config=None):
        self.grid = [[None for _ in range(COLS)] for _ in range(ROWS)]
        self.turn = 'w'
        self.mode = mode 
        self.winner = None
        self.move_log = [] 
        self.fantasy = FantasyManager(self)
        self.init_params = (w_data, b_data, custom_config)
        self.setup_board()

    def setup_board(self):
        self.fantasy.reset_state()
        w_data, b_data, custom_config = self.init_params
        layout = ['R', 'N', 'B', 'Q', 'K', 'B', 'N', 'R']
        for x in range(8):
            self.grid[x][0] = self._create_piece('w', layout[x], w_data, b_data, custom_config)
            self.grid[x][1] = self._create_piece('w', 'P', w_data, b_data, custom_config)
            self.grid[x][7] = self._create_piece('b', layout[x], w_data, b_data, custom_config)
            self.grid[x][6] = self._create_piece('b', 'P', w_data, b_data, custom_config)

    def _create_piece(self, color, p_type, w_data, b_data, custom_config):
        p = Piece(color, p_type)
        self.fantasy.assign_skills(p, p_type, color, self.mode, w_data, b_data, custom_config)
        return p

    def in_bounds(self, x, y):
        return 0 <= x < 8 and 0 <= y < 8

    def get_piece_skills(self, piece):
        if not piece: return []
        return piece.skills

    def get_knight_jumps(self, x, y):
        jumps = []
        for dx, dy in [(1,2),(1,-2),(-1,2),(-1,-2),(2,1),(2,-1),(-2,1),(-2,-1)]:
            nx, ny = x + dx, y + dy
            if self.in_bounds(nx, ny): jumps.append((nx, ny))
        return jumps
    
    def clear_clones_by_id(self, group_id, exclude_pos=None):
        for x in range(COLS):
            for y in range(ROWS):
                if (x, y) == exclude_pos: continue
                p = self.grid[x][y]
                if p and p.group_id == group_id:
                    self.grid[x][y] = None

    def get_pseudo_moves(self, x, y):
        piece = self.grid[x][y]
        if not piece: return []
        moves = []
        directions = {'straight':[(0,1),(0,-1),(1,0),(-1,0)], 'diag':[(1,1),(1,-1),(-1,1),(-1,-1)], 'knight':[(1,2),(1,-2),(-1,2),(-1,-2),(2,1),(2,-1),(-2,1),(-2,-1)]}
        def scan(dirs, max_steps=8):
            for dx, dy in dirs:
                for i in range(1, max_steps + 1):
                    nx, ny = x + dx * i, y + dy * i
                    if not self.in_bounds(nx, ny): break
                    target = self.grid[nx][ny]
                    if target is None: moves.append((nx, ny))
                    else:
                        if target.color != piece.color: moves.append((nx, ny))
                        break
        if piece.type == 'R': scan(directions['straight'])
        elif piece.type == 'B': scan(directions['diag'])
        elif piece.type == 'Q': scan(directions['straight'] + directions['diag'])
        elif piece.type == 'K': scan(directions['straight'] + directions['diag'], 1)
        elif piece.type == 'N': 
            for nx, ny in self.get_knight_jumps(x, y):
                target = self.grid[nx][ny]
                if target is None or target.color != piece.color: moves.append((nx, ny))
        elif piece.type == 'P':
            dy = 1 if piece.color == 'w' else -1
            if self.in_bounds(x, y+dy) and self.grid[x][y+dy] is None:
                moves.append((x, y+dy))
                if (piece.color == 'w' and y == 1) or (piece.color == 'b' and y == 6):
                     if self.grid[x][y+dy*2] is None: moves.append((x, y+dy*2))
            for dx in [-1, 1]:
                if self.in_bounds(x+dx, y+dy):
                    target = self.grid[x+dx][y+dy]
                    if target and target.color != piece.color: moves.append((x+dx, y+dy))
        return self.fantasy.apply_move_modifiers(piece, moves, x, y)

    # --- [核心修复] 优化后的攻击判定 (复用计算结果,防止内存溢出) ---
    def is_square_attacked(self, target_x, target_y, attacker_color):
        for x in range(COLS):
            for y in range(ROWS):
                attacker = self.grid[x][y]
                if attacker and attacker.color == attacker_color:
                    if attacker.frozen_turns > 0: continue
                    
                    # 1. 地堡技能检测 (Bunker) - 提前剪枝
                    target = self.grid[target_x][target_y]
                    if target and 'BUNKER' in target.skills:
                        if abs(x - target_x) > 1 or abs(y - target_y) > 1: continue
                    
                    # 2. [关键] 只调用一次 get_pseudo_moves
                    moves = self.get_pseudo_moves(x, y)
                    
                    if (target_x, target_y) in moves:
                        # 3. 生肖模式下的“嘲讽(Unicorn)”检测
                        if self.mode != 'CLASSIC':
                            is_distracted = False
                            # 直接遍历已生成的 moves,不要再次调用函数
                            for px, py in moves:
                                p_target = self.grid[px][py]
                                if p_target and 'UNICORN' in p_target.skills:
                                    # 如果攻击范围内有 Unicorn,且不是当前目标,则被吸引
                                    if not (px == target_x and py == target_y): 
                                        is_distracted = True
                                        break
                            if is_distracted: continue
                        
                        return True
        return False

    def count_attackers(self, x, y, attacker_color):
        count = 0
        for i in range(COLS):
            for j in range(ROWS):
                p = self.grid[i][j]
                if p and p.color == attacker_color:
                    if p.frozen_turns > 0: continue
                    if (x, y) in self.get_pseudo_moves(i, j): count += 1
        return count

    def find_king(self, color):
        original_alive = self.fantasy.white_king_alive if color == 'w' else self.fantasy.black_king_alive
        if original_alive:
            for x in range(COLS):
                for y in range(ROWS):
                    p = self.grid[x][y]
                    if p and p.type == 'K' and p.color == color: return (x, y)
        if not original_alive:
            for x in range(COLS):
                for y in range(ROWS):
                    p = self.grid[x][y]
                    if p and p.color == color and 'DUAL_KING' in p.skills: return (x, y)
        return None

    def has_active_saber(self, color):
        for x in range(COLS):
            for y in range(ROWS):
                p = self.grid[x][y]
                if p and p.color == color and 'DUAL_KING' in p.skills: return True
        return False

    def is_in_check(self, color):
        k_pos = self.find_king(color)
        if not k_pos: return False
        return self.is_square_attacked(k_pos[0], k_pos[1], 'b' if color == 'w' else 'w')

    def get_valid_moves(self, x, y):
        piece = self.grid[x][y]
        if not piece or piece.frozen_turns > 0: return []
        raw_moves = self.get_pseudo_moves(x, y)
        legal_moves = []
        
        orig_alive = self.fantasy.white_king_alive if piece.color == 'w' else self.fantasy.black_king_alive
        saber_exists = self.has_active_saber(piece.color)
        can_ignore_check = (orig_alive and saber_exists)

        for move in raw_moves:
            tx, ty = move
            t_piece = self.grid[tx][ty]
            
            if t_piece and 'DREAD' in t_piece.skills:
                if self.count_attackers(tx, ty, piece.color) < 2: continue
            
            self.grid[tx][ty] = piece
            self.grid[x][y] = None
            
            if can_ignore_check:
                legal_moves.append(move)
            else:
                if not self.is_in_check(piece.color): legal_moves.append(move)
            
            self.grid[x][y] = piece
            self.grid[tx][ty] = t_piece
            
        unicorn_targets = []
        for move in legal_moves:
            tx, ty = move
            target = self.grid[tx][ty]
            if target and 'UNICORN' in target.skills: unicorn_targets.append(move)
        if unicorn_targets: return unicorn_targets
        
        if piece.type == 'K' and not piece.has_moved:
            if not self.is_in_check(piece.color):
                opp = 'b' if piece.color == 'w' else 'w'
                if self.in_bounds(x+3, y): 
                    r = self.grid[x+3][y]
                    if r and r.type == 'R' and not r.has_moved:
                        if self.grid[x+1][y] is None and self.grid[x+2][y] is None:
                            if not self.is_square_attacked(x+1, y, opp) and not self.is_square_attacked(x+2, y, opp):
                                legal_moves.append((x+2, y))
                if self.in_bounds(x-4, y):
                    r = self.grid[x-4][y]
                    if r and r.type == 'R' and not r.has_moved:
                        if self.grid[x-1][y] is None and self.grid[x-2][y] is None and self.grid[x-3][y] is None:
                            if not self.is_square_attacked(x-1, y, opp) and not self.is_square_attacked(x-2, y, opp):
                                legal_moves.append((x-2, y))
        return legal_moves

    def has_any_legal_moves(self, color):
        for x in range(COLS):
            for y in range(ROWS):
                p = self.grid[x][y]
                if p and p.color == color and self.get_valid_moves(x, y): return True
        return False

    def check_game_state(self):
        if not self.has_any_legal_moves(self.turn):
            if self.is_in_check(self.turn):
                self.winner = 'b' if self.turn == 'w' else 'w'
                return 'CHECKMATE'
            else:
                k_pos = self.find_king(self.turn)
                if k_pos:
                    k = self.grid[k_pos[0]][k_pos[1]]
                    if k.frozen_turns > 0: 
                        self.winner = 'b' if self.turn == 'w' else 'w'
                        return 'CHECKMATE (FROZEN)'
                self.winner = 'draw'; return 'STALEMATE'
        return 'PLAYING'

    def generate_move_notation(self, start, end, p_type, capture, castling):
        sx, sy = start; ex, ey = end
        if castling: return "O-O" if ex > sx else "O-O-O"
        s = NOTATION_MAP.get(p_type, '')
        if p_type == 'P' and capture: s += FILE_MAP[sx]
        if capture: s += 'x'
        s += f"{FILE_MAP[ex]}{ey + 1}"
        return s

    def execute_goat_move(self, start, end, extra_targets):
        return self._internal_move(start, end, extra_targets)

    def move_piece(self, start, end):
        return self._internal_move(start, end, [])

    def _internal_move(self, start, end, extra_targets):
        sx, sy = start; ex, ey = end
        piece = self.grid[sx][sy]
        target = self.grid[ex][ey]
        is_capture = target is not None
        is_castling = (piece.type == 'K' and abs(ex-sx) == 2)
        
        move_str = self.generate_move_notation(start, end, piece.type, is_capture, is_castling)
        extra_note = self.fantasy.execute_goat_logic(piece, start, end, extra_targets)
        
        if target and target.type == 'K':
            if target.color == 'w': self.fantasy.white_king_alive = False
            else: self.fantasy.black_king_alive = False
            move_str += " (KING FALLS!)"

        if is_castling:
            if ex > sx: r_src, r_dst = (7, sy), (5, sy)
            else:       r_src, r_dst = (0, sy), (3, sy)
            self.grid[r_dst[0]][r_dst[1]] = self.grid[r_src[0]][r_src[1]]
            self.grid[r_src[0]][r_src[1]] = None
            self.grid[r_dst[0]][r_dst[1]].has_moved = True

        self.grid[ex][ey] = piece
        self.grid[sx][sy] = None
        piece.has_moved = True
        
        move_str += self.fantasy.on_move_complete(piece, start, end, target)
        move_str += extra_note
        self.move_log.append(move_str)
        return True

    def get_goat_options(self, start, end):
        return self.fantasy.get_goat_interaction(start, end)

    def switch_turn(self):
        self.turn = 'b' if self.turn == 'w' else 'w'
        for x in range(COLS):
            for y in range(ROWS):
                p = self.grid[x][y]
                if p and p.frozen_turns > 0 and p.color == self.turn:
                    p.frozen_turns -= 1

    def promote_piece(self, x, y, new_type):
        if self.grid[x][y]:
            self.move_log[-1] += f"={new_type}"
            self.grid[x][y].type = new_type
            self.fantasy.assign_skills(self.grid[x][y], new_type, self.grid[x][y].color, **self.fantasy.ctx)

    def evaluate_board(self):
        score = 0
        for x in range(COLS):
            for y in range(ROWS):
                p = self.grid[x][y]
                if p:
                    val = PIECE_VALUES.get(p.type, 0)
                    pst_val = 0
                    if p.type == 'P': pst_val = PST_PAWN[y*8+x] if p.color == 'w' else PST_PAWN[(7-y)*8+x]
                    if p.type == 'N': pst_val = PST_KNIGHT[y*8+x] if p.color == 'w' else PST_KNIGHT[(7-y)*8+x]
                    if p.color == 'w': score += (val + pst_val)
                    else: score -= (val + pst_val)
        return score

    def get_all_moves(self, color):
        moves = []
        for x in range(COLS):
            for y in range(ROWS):
                p = self.grid[x][y]
                if p and p.color == color:
                    for dest in self.get_valid_moves(x, y): moves.append(((x, y), dest))
        return moves

    def minimax(self, depth, alpha, beta, maximizing_player):
        if depth == 0: return self.evaluate_board()
        current_turn = 'w' if maximizing_player else 'b'
        possible_moves = self.get_all_moves(current_turn)
        if not possible_moves: return self.evaluate_board()
        
        if maximizing_player:
            max_eval = -99999
            for start, end in possible_moves:
                backup_grid = deepcopy(self.grid)
                self.move_piece(start, end)
                eval = self.minimax(depth - 1, alpha, beta, False)
                self.grid = backup_grid
                del backup_grid
                max_eval = max(max_eval, eval)
                alpha = max(alpha, eval)
                if beta <= alpha: break
            return max_eval
        else:
            min_eval = 99999
            for start, end in possible_moves:
                backup_grid = deepcopy(self.grid)
                self.move_piece(start, end)
                eval = self.minimax(depth - 1, alpha, beta, True)
                self.grid = backup_grid
                del backup_grid
                min_eval = min(min_eval, eval)
                beta = min(beta, eval)
                if beta <= alpha: break
            return min_eval

    def get_ai_move(self):
        best_move = None
        best_value = -99999 if self.turn == 'w' else 99999
        alpha = -100000
        beta = 100000
        depth = 2 
        
        moves = self.get_all_moves(self.turn)
        random.shuffle(moves)
        
        gc.collect()

        for start, end in moves:
            backup_grid = deepcopy(self.grid)
            self.move_piece(start, end)
            
            is_max = (self.turn == 'w')
            board_val = self.minimax(depth - 1, alpha, beta, is_max)
            
            self.grid = backup_grid
            del backup_grid 
            
            if self.turn == 'w':
                if board_val > best_value:
                    best_value = board_val
                    best_move = (start, end)
                alpha = max(alpha, board_val)
            else:
                if board_val < best_value:
                    best_value = board_val
                    best_move = (start, end)
                beta = min(beta, board_val)
                
            if beta <= alpha: break
            
        return best_move
