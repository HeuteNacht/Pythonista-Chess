import scene
import ui
import os
import gc
from functools import partial
from chess_config import *
from chess_model import Board

class ChessScene(scene.Scene):
    def setup(self):
        self.background_color = globals().get('BG_COLOR', '#222')
        self.game_mode = 'PvP'
        self.board_logic = None
        self.selected_pos = None
        self.valid_moves = []
        self.promoting = False 
        self.game_over = False
        self.overlay = None
        self.busy = False
        self.custom_selection = {'w': {}, 'b': {}}
        
        self.goat_stage = None
        self.goat_start_pos = None
        self.goat_end_pos = None
        self.goat_options = []
        self.goat_selections = []
        self.goat_max_select = 0
        
        self.status_label = None
        self.mode_btn = None
        self.log_title = None
        
        self.show_mode_selection()

    # --- UI 管理 ---
    def close_overlay(self):
        if self.overlay:
            try:
                if self.overlay.superview == self.view:
                    self.view.remove_subview(self.overlay)
                else:
                    self.overlay.superview.remove_subview(self.overlay)
            except: pass
            self.overlay = None

    def clear_overlay_content(self):
        if self.overlay:
            for sv in list(self.overlay.subviews):
                self.overlay.remove_subview(sv)

    def close_overlay_and_start(self, mode, w_data=None, b_data=None, custom_config=None):
        self.close_overlay()
        self.start_game(mode, w_data, b_data, custom_config)

    def create_menu_button(self, title, bg_color, action, y_pos):
        btn = ui.Button()
        btn.frame = (self.size.w/2 - 150, y_pos, 300, 60)
        btn.title = title
        btn.background_color = bg_color
        btn.tint_color = 'white'
        btn.corner_radius = 10
        btn.action = action
        return btn

    # --- 菜单页面 ---
    def show_mode_selection(self):
        self.close_overlay()
        self.overlay = ui.View()
        self.overlay.frame = self.view.bounds
        self.overlay.background_color = '#333'
        self.view.add_subview(self.overlay)
        
        lbl = ui.Label()
        lbl.frame = (0, 80, self.size.w, 50)
        lbl.text = "CHESS REVOLUTION"
        lbl.text_color = 'white'
        lbl.alignment = ui.ALIGN_CENTER
        lbl.font = ('<system-bold>', 40)
        self.overlay.add_subview(lbl)
        
        self.overlay.add_subview(self.create_menu_button("经典模式 (Classic)", '#555', lambda s: self.close_overlay_and_start('CLASSIC'), 200))
        self.overlay.add_subview(self.create_menu_button("经典幻想 (Fantasy)", '#d35400', lambda s: self.close_overlay_and_start('CLASSIC_FANTASY'), 280))
        self.overlay.add_subview(self.create_menu_button("完全自定义 (Sandbox)", '#8e44ad', lambda s: self.show_custom_setup('w'), 360))
        self.overlay.add_subview(self.create_menu_button("更多模式 (Zodiac)", '#2980b9', lambda s: self.show_fantasy_mode_menu(), 440))

    def show_fantasy_mode_menu(self):
        self.clear_overlay_content()
        lbl = ui.Label()
        lbl.frame = (0, 80, self.size.w, 50)
        lbl.text = "更多模式"
        lbl.text_color = 'white'
        lbl.alignment = ui.ALIGN_CENTER
        lbl.font = ('<system-bold>', 30)
        self.overlay.add_subview(lbl)
        
        self.overlay.add_subview(self.create_menu_button("生肖对决 (Zodiac)", '#e67e22', lambda s: self.show_personal_duel_menu(), 200))
        self.overlay.add_subview(self.create_menu_button("懂王 vs 拜登", '#c0392b', lambda s: self.close_overlay_and_start('TRUMP_VS_BIDEN'), 280))
        
        btn_back = ui.Button()
        btn_back.frame = (20, 20, 80, 40)
        btn_back.title = "返回"
        btn_back.tint_color = 'white'
        btn_back.action = lambda s: self.show_mode_selection()
        self.overlay.add_subview(btn_back)

    def show_personal_duel_menu(self):
        self.clear_overlay_content()
        lbl = ui.Label()
        lbl.frame = (0, 80, self.size.w, 50)
        lbl.text = "生肖/星座"
        lbl.text_color = 'white'
        lbl.alignment = ui.ALIGN_CENTER
        lbl.font = ('<system-bold>', 30)
        self.overlay.add_subview(lbl)
        
        self.overlay.add_subview(self.create_menu_button("生肖模式", '#e67e22', lambda s: self.show_list_selection('ZODIAC', ZODIACS, 'w'), 200))
        self.overlay.add_subview(self.create_menu_button("星座模式", '#9b59b6', lambda s: self.show_list_selection('CONSTELLATION', CONSTELLATIONS, 'w'), 280))
        
        btn_back = ui.Button()
        btn_back.frame = (20, 20, 80, 40)
        btn_back.title = "返回"
        btn_back.tint_color = 'white'
        btn_back.action = lambda s: self.show_fantasy_mode_menu()
        self.overlay.add_subview(btn_back)

    def show_list_selection(self, game_mode, data_list, picking_for_color):
        self.clear_overlay_content()
        role = "白方 (You)" if picking_for_color == 'w' else "黑方 (Opponent)"
        lbl = ui.Label()
        lbl.frame = (0, 50, self.size.w, 40)
        lbl.text = f"请选择 {role}"
        lbl.text_color = 'white'
        lbl.alignment = ui.ALIGN_CENTER
        lbl.font = ('<system-bold>', 24)
        self.overlay.add_subview(lbl)
        
        cols = 4
        btn_w, btn_h = 160, 60
        gap = 20
        start_x = (self.size.w - (cols*btn_w + (cols-1)*gap)) / 2
        
        for i, item in enumerate(data_list):
            r, c = i // cols, i % cols
            btn = ui.Button()
            btn.frame = (start_x + c*(btn_w+gap), 120 + r*(btn_h+gap), btn_w, btn_h)
            btn.title = item
            
            is_special = (game_mode == 'ZODIAC' and item == CURRENT_YEAR_ZODIAC)
            btn.background_color = '#2ecc71' if is_special else '#3498db'
            btn.tint_color = 'white'
            btn.corner_radius = 8
            if is_special: btn.title += " (本命年)"
            
            btn.action = partial(self.on_list_item_picked, game_mode, data_list, picking_for_color, item)
            self.overlay.add_subview(btn)

    def on_list_item_picked(self, game_mode, data_list, color, item, sender):
        if color == 'w':
            self.temp_w_data = item
            self.show_list_selection(game_mode, data_list, 'b')
        else:
            self.close_overlay_and_start(game_mode, w_data=self.temp_w_data, b_data=item)

    # --- 自定义配置 UI ---
    def show_custom_setup(self, active_color):
        self.clear_overlay_content()
        title = ui.Label(frame=(0, 30, self.size.w, 40))
        title.text = "自定义配置"
        title.text_color = 'white'
        title.alignment = ui.ALIGN_CENTER
        title.font = ('<system-bold>', 24)
        self.overlay.add_subview(title)
        
        seg = ui.SegmentedControl(frame=(self.size.w/2-100, 80, 200, 30))
        seg.segments = ['White', 'Black']
        seg.selected_index = 0 if active_color == 'w' else 1
        seg.action = lambda s: self.show_custom_setup('w' if s.selected_index == 0 else 'b')
        self.overlay.add_subview(seg)
        
        scroll = ui.ScrollView(frame=(50, 130, self.size.w - 100, self.size.h - 250))
        scroll.background_color = '#444'
        scroll.corner_radius = 8
        self.overlay.add_subview(scroll)
        
        y_offset = 10
        piece_types = ['P', 'N', 'B', 'R', 'Q', 'K']
        for p_type in piece_types:
            lbl = ui.Label(frame=(10, y_offset, 50, 40))
            lbl.text = PIECES[active_color][p_type]
            lbl.font = ('Arial', 30)
            lbl.text_color = 'white'
            scroll.add_subview(lbl)
            
            x_offset = 70
            avail = SKILL_LIBRARY.get(p_type, {})
            for code, name in avail.items():
                btn = ui.Button(frame=(x_offset, y_offset, 200, 40))
                btn.title = name
                btn.corner_radius = 5
                
                is_sel = code in self.custom_selection[active_color].get(p_type, [])
                btn.background_color = '#27ae60' if is_sel else '#7f8c8d'
                btn.tint_color = '#ddd'
                btn.action = partial(self.toggle_custom, active_color, p_type, code)
                scroll.add_subview(btn)
                x_offset += 210
            y_offset += 50
        scroll.content_size = (x_offset, y_offset)
        
        btn_start = ui.Button(frame=(self.size.w/2 - 100, self.size.h - 100, 200, 60))
        btn_start.title = "开始游戏"
        btn_start.background_color = '#e74c3c'
        btn_start.tint_color = 'white'
        btn_start.corner_radius = 10
        btn_start.action = lambda s: self.close_overlay_and_start('CUSTOM', custom_config=self.custom_selection)
        self.overlay.add_subview(btn_start)

    def toggle_custom(self, c, p, s, sender):
        lst = self.custom_selection[c].get(p, [])
        if s in lst: lst.remove(s)
        else: lst.append(s)
        self.custom_selection[c][p] = lst
        self.show_custom_setup(c)

    # --- 游戏引擎 ---
    def start_game(self, mode, w_data=None, b_data=None, custom_config=None):
        self.board_logic = Board(mode=mode, w_data=w_data, b_data=b_data, custom_config=custom_config)
        if self.status_label: self.status_label.remove_from_parent()
        if self.mode_btn: self.mode_btn.remove_from_parent()
        if self.log_title: self.log_title.remove_from_parent()
        
        mode_str = mode
        if mode == 'ZODIAC': mode_str = f"生肖: {w_data} vs {b_data}"
        
        self.status_label = scene.LabelNode(f"Mode: {mode_str}")
        self.status_label.position = (BOARD_OFFSET_X + SQUARE_SIZE * 4, self.size.h - 40)
        self.add_child(self.status_label)
        
        self.mode_btn = scene.LabelNode("[ 重置 ]")
        self.mode_btn.font = ('DEFAULT', 20)
        self.mode_btn.position = (BOARD_OFFSET_X + SQUARE_SIZE * 4, self.size.h - 80)
        self.add_child(self.mode_btn)
        
        self.log_title = scene.LabelNode("Move Log")
        self.log_title.font = ('Arial-Bold', 20)
        self.log_title.position = (BOARD_OFFSET_X + SQUARE_SIZE * 8 + 100, self.size.h - 80)
        self.add_child(self.log_title)
        
        self.draw_board()

    def draw_board(self):
        if not self.board_logic: return
        for node in list(self.children):
            if getattr(node, 'name', None) in ['piece', 'highlight', 'coord', 'log_entry', 'goat_hint']:
                node.remove_from_parent()

        # 坐标
        for i in range(8):
            l = scene.LabelNode(FILE_MAP[i])
            l.font = ('Arial', 14)
            l.color = '#888'
            l.position = (BOARD_OFFSET_X + i * 80 + 40, BOARD_OFFSET_Y - 20)
            l.name = 'coord'
            self.add_child(l)
            l2 = scene.LabelNode(str(i + 1))
            l2.font = ('Arial', 14)
            l2.color = '#888'
            l2.position = (BOARD_OFFSET_X - 20, BOARD_OFFSET_Y + i * 80 + 40)
            l2.name = 'coord'
            self.add_child(l2)

        # 日志
        log_x = BOARD_OFFSET_X + SQUARE_SIZE * 8 + 100
        start_y = self.size.h - 120
        visible_logs = self.board_logic.move_log[-14:]
        for i, move_str in enumerate(visible_logs):
            l = scene.LabelNode(move_str)
            l.font = ('Courier', 18)
            l.color = 'white'
            l.position = (log_x, start_y - i * 25)
            l.name = 'log_entry'
            self.add_child(l)
            
        if self.goat_stage == 'MOVE_SELECTED':
            msg = f"请选择 {self.goat_max_select} 个目标,再次点击羊确认"
            l = scene.LabelNode(msg)
            l.font = ('Arial-Bold', 24)
            l.color = '#f1c40f'
            l.position = (self.size.w/2, self.size.h - 120)
            l.name = 'log_entry'
            self.add_child(l)

        check_pos = None
        if self.board_logic.is_in_check(self.board_logic.turn):
            check_pos = self.board_logic.find_king(self.board_logic.turn)

        # 棋盘
        for x in range(8):
            for y in range(8):
                sx, sy = BOARD_OFFSET_X + x * 80 + 40, BOARD_OFFSET_Y + y * 80 + 40
                color = LIGHT_SQ if (x + y) % 2 == 0 else DARK_SQ
                if (x, y) == check_pos: color = CHECK_SQ
                elif self.selected_pos == (x, y): color = SELECTED_SQ
                if self.goat_stage and self.goat_start_pos == (x, y): color = CONFIRM_COLOR
                
                sq = scene.ShapeNode(ui.Path.rect(0, 0, 80, 80))
                sq.color = color
                sq.position = (sx, sy)
                self.add_child(sq)
                
                p = self.board_logic.grid[x][y]
                if p:
                    pl = scene.LabelNode(p.get_symbol())
                    pl.font = ('Arial', 60)
                    pl.color = 'black' if p.color=='b' else 'white'
                    pl.position = (sx, sy)
                    pl.z_position = 10
                    pl.name = 'piece'
                    self.add_child(pl)

        # 高亮
        if not self.goat_stage:
            for mx, my in self.valid_moves:
                dot = scene.ShapeNode(ui.Path.oval(0, 0, 20, 20))
                dot.color = '#4cd137'
                dot.position = (BOARD_OFFSET_X + mx * 80 + 40, BOARD_OFFSET_Y + my * 80 + 40)
                dot.z_position = 20
                dot.name = 'highlight'
                self.add_child(dot)
                
        # 羊选项
        if self.goat_stage == 'MOVE_SELECTED':
            for ox, oy in self.goat_options:
                sx, sy = BOARD_OFFSET_X + ox * 80 + 40, BOARD_OFFSET_Y + oy * 80 + 40
                is_selected = (ox, oy) in self.goat_selections
                fill_color = CLONE_HINT_COLOR if self.board_logic.turn == 'w' else KILL_HINT_COLOR
                
                ring = scene.ShapeNode(ui.Path.oval(0, 0, 40, 40))
                ring.color = None
                ring.stroke_color = 'white'
                ring.position = (sx, sy)
                ring.z_position = 25
                ring.name = 'goat_hint'
                self.add_child(ring)
                
                if is_selected:
                    core = scene.ShapeNode(ui.Path.oval(0, 0, 30, 30))
                    core.color = fill_color
                    core.position = (sx, sy)
                    core.z_position = 26
                    core.name = 'goat_hint'
                    self.add_child(core)
                else:
                    dot = scene.ShapeNode(ui.Path.oval(0, 0, 10, 10))
                    dot.color = fill_color
                    dot.position = (sx, sy)
                    dot.z_position = 26
                    dot.name = 'goat_hint'
                    self.add_child(dot)

    def touch_began(self, touch):
        # 忙碌锁
        if self.busy or self.promoting or self.game_over: return
        
        if touch.location.y > self.size.h - 100:
            self.setup()
            return
            
        if not self.board_logic: return
        
        grid_x = int((touch.location.x - BOARD_OFFSET_X) // SQUARE_SIZE)
        grid_y = int((touch.location.y - BOARD_OFFSET_Y) // SQUARE_SIZE)
        in_bounds = self.board_logic.in_bounds(grid_x, grid_y)
        
        if self.goat_stage == 'MOVE_SELECTED':
            if in_bounds and (grid_x, grid_y) in self.goat_options:
                if (grid_x, grid_y) in self.goat_selections:
                    self.goat_selections.remove((grid_x, grid_y))
                else:
                    if len(self.goat_selections) < self.goat_max_select:
                        self.goat_selections.append((grid_x, grid_y))
                self.draw_board()
                return

            if in_bounds and (grid_x, grid_y) == self.goat_start_pos:
                self.board_logic.execute_goat_move(self.goat_start_pos, self.goat_end_pos, self.goat_selections)
                self.finish_turn_logic()
                self.reset_goat_state()
                return
            
            self.reset_goat_state()
            self.draw_board()
            return

        if not in_bounds:
            self.deselect()
            return
            
        clicked_piece = self.board_logic.grid[grid_x][grid_y]
        
        # AI 回合屏蔽
        if self.game_mode == 'PvAI' and self.board_logic.turn == 'b': return

        if self.selected_pos:
            if (grid_x, grid_y) in self.valid_moves:
                self.handle_move_attempt(self.selected_pos, (grid_x, grid_y))
                return
            if (grid_x, grid_y) == self.selected_pos:
                self.deselect()
                return
            if clicked_piece and clicked_piece.color == self.board_logic.turn:
                self.select_piece(grid_x, grid_y)
                return
            self.deselect()
        else:
            if clicked_piece and clicked_piece.color == self.board_logic.turn:
                self.select_piece(grid_x, grid_y)

    def handle_move_attempt(self, start, end):
        piece = self.board_logic.grid[start[0]][start[1]]
        skills = self.board_logic.get_piece_skills(piece)
        
        if 'TRIPLE_SHEEP' in skills or 'DEATH_DESCENT' in skills:
            options, max_sel = self.board_logic.get_goat_options(start, end)
            if options and max_sel > 0:
                self.goat_stage = 'MOVE_SELECTED'
                self.goat_start_pos = start
                self.goat_end_pos = end
                self.goat_options = options
                self.goat_max_select = max_sel
                self.goat_selections = []
                self.draw_board()
                return

        self.perform_standard_move(start, end)

    def perform_standard_move(self, start, end):
        self.board_logic.execute_goat_move(start, end, [])
        self.finish_turn_logic(end)

    def finish_turn_logic(self, end_pos=None):
        promoted = False
        for x in range(8):
            p = self.board_logic.grid[x][7]
            if p and p.color == 'w' and p.type == 'P':
                self.show_promotion_menu(x, 7, 'w')
                promoted = True
            p = self.board_logic.grid[x][0]
            if p and p.color == 'b' and p.type == 'P':
                self.show_promotion_menu(x, 0, 'b')
                promoted = True
        
        if not promoted:
            self.board_logic.switch_turn()
            self.deselect()
            self.draw_board()
            
            # [关键修复] 先清理内存
            gc.collect()
            
            # 再判断胜负
            self.check_win_condition()
            
            if self.game_mode == 'PvAI' and self.board_logic.turn == 'b' and not self.game_over:
                self.busy = True
                ui.delay(self.process_ai_turn, 0.1)

    def reset_goat_state(self):
        self.goat_stage = None
        self.goat_start_pos = None
        self.goat_end_pos = None
        self.goat_options = []
        self.goat_selections = []

    def select_piece(self, x, y):
        self.selected_pos = (x, y)
        self.valid_moves = self.board_logic.get_valid_moves(x, y)
        self.draw_board()

    def deselect(self):
        self.selected_pos = None
        self.valid_moves = []
        self.draw_board()

    def show_promotion_menu(self, x, y, color):
        self.promoting = True
        self.close_overlay()
        self.overlay = ui.View()
        self.overlay.frame = self.view.bounds
        self.overlay.background_color = (0, 0, 0, 0.5)
        self.view.add_subview(self.overlay)
        
        menu = ui.View()
        menu.frame = (0, 0, 320, 100)
        menu.center = self.overlay.center
        menu.background_color = 'white'
        menu.corner_radius = 10
        self.overlay.add_subview(menu)
        
        lbl = ui.Label()
        lbl.frame = (0,0,320,30)
        lbl.text = "Promote:"
        lbl.alignment = ui.ALIGN_CENTER
        menu.add_subview(lbl)
        
        for i, t in enumerate(['Q', 'R', 'B', 'N']):
            btn = ui.Button()
            btn.frame = (i * 80, 30, 80, 70)
            btn.title = PIECES[color][t]
            btn.font = ('Arial', 40)
            btn.action = partial(self.on_promote_selected, x, y, t)
            menu.add_subview(btn)

    def on_promote_selected(self, x, y, t, sender):
        self.close_overlay()
        self.board_logic.promote_piece(x, y, t)
        self.promoting = False
        self.board_logic.switch_turn()
        self.deselect()
        self.draw_board()
        self.check_win_condition()

    def check_win_condition(self):
        state = self.board_logic.check_game_state()
        if state != 'PLAYING':
            self.game_over = True
            self.show_game_over_menu(f"GAME OVER\\n{state}")

    def show_game_over_menu(self, msg):
        self.close_overlay()
        self.overlay = ui.View()
        self.overlay.frame = self.view.bounds
        self.overlay.background_color = (0, 0, 0, 0.7)
        self.view.add_subview(self.overlay)
        
        panel = ui.View()
        panel.frame = (0, 0, 300, 220)
        panel.center = self.overlay.center
        panel.background_color = 'white'
        panel.corner_radius = 12
        self.overlay.add_subview(panel)
        
        lbl = ui.Label()
        lbl.frame = (0, 20, 300, 80)
        lbl.text = msg
        lbl.text_color = '#333'
        lbl.font = ('<system-bold>', 28)
        lbl.alignment = ui.ALIGN_CENTER
        lbl.number_of_lines = 0
        panel.add_subview(lbl)
        
        btn_restart = ui.Button()
        btn_restart.frame = (30, 110, 240, 40)
        btn_restart.title = "Reset"
        btn_restart.background_color = '#4cd137'
        btn_restart.tint_color = 'white'
        btn_restart.corner_radius = 8
        btn_restart.action = self.action_restart_game
        panel.add_subview(btn_restart)
        
        btn_exit = ui.Button()
        btn_exit.frame = (30, 160, 240, 40)
        btn_exit.title = "Exit"
        btn_exit.background_color = '#e84118'
        btn_exit.tint_color = 'white'
        btn_exit.corner_radius = 8
        btn_exit.action = lambda s: self.view.close()
        panel.add_subview(btn_exit)

    def action_restart_game(self, sender):
        self.close_overlay()
        self.setup()
        
    def process_ai_turn(self):
        try:
            ai_move = self.board_logic.get_ai_move()
            if ai_move:
                self.perform_move(ai_move[0], ai_move[1])
            else:
                self.check_win_condition()
        except:
            pass
        finally:
            self.busy = False

    def perform_move(self, start, end):
        self.perform_standard_move(start, end)
