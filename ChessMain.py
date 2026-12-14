import pygame as p
import chess
from chess.engine import SimpleEngine
BLACK = (0,0,0)
WHITE = (255,255,255)
CHARCOAL = (30,30,36)
RED = (200,0,0)
GREEN = (0,200,0)
YELLOW = (255,255,0)
BRIGHT_RED = (255,0,0)
BRIGHT_GREEN = (0,255,0)
LIGHT_YELLOW = (255,255,51)
NEON_YELLOW = (255,221,0)
AQUA = (0, 128, 128)
GRAY = (190, 190, 190)
player_one = True
player_two = False
p.init()
board_width = board_height = 680
dimension = 8
sq_size = board_height // dimension
max_fps = 15  # For animations
images = {}
colours = [p.Color('#EBEBD0'), p.Color('#769455')]
move_log_panel_width = 210
move_log_panel_height = board_height
############################################################################################
#ENGINE
engine = SimpleEngine.popen_uci("C:\\Users\\SY252556\\OneDrive - Xaverian College\\Downloads\\NEA\\stockfish\\stockfish-windows-x86-64-universal.exe")  # path to your engine
stockfish_difficulty = 1  # Default difficulty level
def set_difficulty(level):
    global stockfish_difficulty
    stockfish_difficulty = level
def get_difficulty():
    return stockfish_difficulty
def convert_stockfish_move(sf_move, game_state):
    start_square = sf_move.from_square
    end_square = sf_move.to_square

    start_row = 7 - chess.square_rank(start_square)
    start_col = chess.square_file(start_square)
    end_row = 7 - chess.square_rank(end_square)
    end_col = chess.square_file(end_square)
    is_promotion = sf_move.promotion is not None
    return Move((start_row, start_col), (end_row, end_col), game_state.board, pawn_promotion=is_promotion)

def find_best_move(game_state, valid_moves):
    engine.configure({"Skill Level": stockfish_difficulty})
    board = game_state.to_chess_board()
    result = engine.play(board, chess.engine.Limit(depth=12))
    return convert_stockfish_move(result.move, game_state)
class GameState:
    def to_chess_board(self):
        board = chess.Board(None)  # start with empty board

        for row in range(8):
            for col in range(8):
                piece = self.board[row][col]
                if piece != "--":
                    color = chess.WHITE if piece[0] == "w" else chess.BLACK
                    ptype = piece[1].lower()
                    square = chess.square(col, 7 - row)
                    board.set_piece_at(square, chess.Piece.from_symbol(
                        piece[1].upper() if color else piece[1].lower()
                    ))
        board.turn = chess.WHITE if self.white_to_move else chess.BLACK
        return board
    def __init__(self):
        self.board = [
            ['bR', 'bN', 'bB', 'bQ', 'bK', 'bB', 'bN', 'bR'],
            ['bP', 'bP', 'bP', 'bP', 'bP', 'bP', 'bP', 'bP'],
            ['--', '--', '--', '--', '--', '--', '--', '--'],
            ['--', '--', '--', '--', '--', '--', '--', '--'],
            ['--', '--', '--', '--', '--', '--', '--', '--'],
            ['--', '--', '--', '--', '--', '--', '--', '--'],
            ['wP', 'wP', 'wP', 'wP', 'wP', 'wP', 'wP', 'wP'],
            ['wR', 'wN', 'wB', 'wQ', 'wK', 'wB', 'wN', 'wR']]
        self.move_functions = {'P': self.get_pawn_moves, 'R': self.get_rook_moves, 'N': self.get_knight_moves,
                               'B': self.get_bishop_moves, 'Q': self.get_queen_moves, 'K': self.get_king_moves}
        self.white_to_move = True
        self.move_log = []
        self.white_king_location = (7, 4)
        self.black_king_location = (0, 4)
        self.checkmate = False
        self.stalemate = False
        self.in_check = False
        self.pins = []
        self.checks = []
        # En passant
        self.en_passant_possible = ()  # Coordinates for square where en passant possible
        self.en_passant_possible_log = [self.en_passant_possible]
        # Castling
        self.white_castle_king_side = True
        self.white_castle_queen_side = True
        self.black_castle_king_side = True
        self.black_castle_queen_side = True
        self.castle_rights_log = [CastleRights(self.white_castle_king_side, self.black_castle_king_side,
                                               self.white_castle_queen_side, self.black_castle_queen_side)]
    def make_move(self, move):
        global promoted_piece
        self.board[move.start_row][move.start_column] = '--'  # When a piece is moved, the square it leaves is blank
        self.board[move.end_row][move.end_column] = move.piece_moved  # Moves piece to new location
        self.move_log.append(move)  # Logs move
        if move.piece_moved == 'wK':
            self.white_king_location = (move.end_row, move.end_column)
        elif move.piece_moved == 'bK':
            self.black_king_location = (move.end_row, move.end_column)
        # Pawn promotion
        if move.is_pawn_promotion:
            # Player turn
            if (self.white_to_move and player_one) or (not self.white_to_move and player_two):
                promoted_piece = input('Promote to Q(ueen), R(ook), B(ishop), or (k)N(ight):').upper()
            else:  # AI turn
                promoted_piece = 'Q'
            self.board[move.end_row][move.end_column] = move.piece_moved[0] + promoted_piece
        # En passant
        if move.is_en_passant_move:
            self.board[move.start_row][move.end_column] = '--'  # Capturing the pawn
        # Updates the en_passant_possible variable
        if move.piece_moved[1] == 'P' and abs(move.start_row - move.end_row) == 2:  # Only valid for 2 square pawn moves
            self.en_passant_possible = ((move.start_row + move.end_row) // 2, move.start_column)
        else:
            self.en_passant_possible = ()
        self.en_passant_possible_log.append(self.en_passant_possible)
        # Castling
        if move.is_castle_move:
            if move.end_column - move.start_column == 2:  # King side castle
                self.board[move.end_row][move.end_column - 1] = self.board[move.end_row][
                    move.end_column + 1]  # Moves rook
                self.board[move.end_row][move.end_column + 1] = '--'  # Erases old rook
            else:  # Queen side castle
                self.board[move.end_row][move.end_column + 1] = self.board[move.end_row][
                    move.end_column - 2]  # Moves rook
                self.board[move.end_row][move.end_column - 2] = '--'  # Erases old rook
        # Updates castling rights
        self.update_castle_rights(move)
        self.castle_rights_log.append(CastleRights(self.white_castle_king_side, self.black_castle_king_side,
                                                   self.white_castle_queen_side, self.black_castle_queen_side))
        self.white_to_move = not self.white_to_move  # Switches turns
    def undo_move(self):
        if len(self.move_log) != 0:  # Makes sure that there is a move to undo
            move = self.move_log.pop()
            self.board[move.start_row][move.start_column] = move.piece_moved
            self.board[move.end_row][move.end_column] = move.piece_captured
            self.white_to_move = not self.white_to_move  # Switches turn back
            if move.piece_moved == 'wK':
                self.white_king_location = (move.start_row, move.start_column)
            elif move.piece_moved == 'bK':
                self.black_king_location = (move.start_row, move.start_column)
            # En passant
            if move.is_en_passant_move:
                self.board[move.end_row][move.end_column] = '--'  # Leaves landing square blank
                self.board[move.start_row][move.end_column] = move.piece_captured  # Allows en passant on the next move
            self.en_passant_possible_log.pop()
            self.en_passant_possible = self.en_passant_possible_log[-1]
            # Castling rights
            self.castle_rights_log.pop()  # Gets rid of new castle rights from move undoing
            castle_rights = self.castle_rights_log[-1]
            self.white_castle_king_side = castle_rights.white_king_side
            self.black_castle_king_side = castle_rights.black_king_side
            self.white_castle_queen_side = castle_rights.white_queen_side
            self.black_castle_queen_side = castle_rights.black_queen_side
            # Castling
            if move.is_castle_move:
                if move.end_column - move.start_column == 2:  # King side
                    self.board[move.end_row][move.end_column + 1] = self.board[move.end_row][move.end_column - 1]
                    self.board[move.end_row][move.end_column - 1] = '--'
                else:  # Queen side
                    self.board[move.end_row][move.end_column - 2] = self.board[move.end_row][move.end_column + 1]
                    self.board[move.end_row][move.end_column + 1] = '--'
            self.checkmate = False
            self.stalemate = False
    def get_valid_moves(self):
        valid_moves = []
        self.in_check, self.pins, self.checks = self.check_for_pins_and_checks()
        # Updates king locations
        if self.white_to_move:
            king_row, king_column = self.white_king_location[0], self.white_king_location[1]
        else:
            king_row, king_column = self.black_king_location[0], self.black_king_location[1]
        if self.in_check:
            if len(self.checks) == 1:  # Only 1 check: block check or move king
                valid_moves = self.get_all_possible_moves()
                check = self.checks[0]
                check_row, check_column = check[0], check[1]
                piece_checking = self.board[check_row][check_column]  # Enemy piece causing check
                valid_squares = []
                if piece_checking == 'N':
                    valid_squares = [(check_row, check_column)]
                else:
                    for i in range(1, len(self.board)):
                        valid_square = (king_row + check[2] * i, king_column + check[3] * i)  # 2 & 3 = check directions
                        valid_squares.append(valid_square)
                        if valid_square[0] == check_row and valid_square[1] == check_column:
                            break
                for i in range(len(valid_moves) - 1, -1, -1):  # Gets rid of move not blocking, checking, or moving king
                    if valid_moves[i].piece_moved[1] != 'K':
                        if not (valid_moves[i].end_row, valid_moves[i].end_column) in valid_squares:
                            valid_moves.remove(valid_moves[i])
            else:  # Double check, king must move
                self.get_king_moves(king_row, king_column, valid_moves)
        else:  # Not in check
            valid_moves = self.get_all_possible_moves()
        if len(valid_moves) == 0:  # Either checkmate or stalemate
            if self.in_check:
                self.checkmate = True
            else:
                self.stalemate = True
        else:
            self.checkmate = False
            self.stalemate = False
        return valid_moves
    def get_all_possible_moves(self):
        moves = []
        for row in range(len(self.board)):  # Number of rows
            for column in range(len(self.board[row])):  # Number of columns in each row
                turn = self.board[row][column][0]
                if (turn == 'w' and self.white_to_move) or (turn == 'b' and not self.white_to_move):
                    piece = self.board[row][column][1]
                    self.move_functions[piece](row, column, moves)  # Calls move function based on piece type
        return moves
    def get_pawn_moves(self, row, column, moves):
        piece_pinned = False
        pin_direction = ()
        for i in range(len(self.pins) - 1, -1, -1):
            if self.pins[i][0] == row and self.pins[i][1] == column:
                piece_pinned = True
                pin_direction = (self.pins[i][2], self.pins[i][3])
                self.pins.remove(self.pins[i])
                break
        if self.white_to_move:
            move_amount = -1
            start_row = 6
            back_row = 0
            opponent = 'b'
            king_row, king_column = self.white_king_location
        else:
            move_amount = 1
            start_row = 1
            back_row = 7
            opponent = 'w'
            king_row, king_column = self.black_king_location
        pawn_promotion = False
        if self.board[row + move_amount][column] == '--':  # 1 square move
            if not piece_pinned or pin_direction == (move_amount, 0):
                if row + move_amount == back_row:  # If piece gets to back rank, it is a pawn promotion
                    pawn_promotion = True
                moves.append(
                    Move((row, column), (row + move_amount, column), self.board, pawn_promotion=pawn_promotion))
                if row == start_row and self.board[row + 2 * move_amount][column] == '--':  # 2 square advance
                    moves.append(Move((row, column), (row + 2 * move_amount, column), self.board))
        if column - 1 >= 0:  # Captures left
            if not piece_pinned or pin_direction == (move_amount, -1):
                if self.board[row + move_amount][column - 1][0] == opponent:
                    if row + move_amount == back_row:  # If piece gets to back rank, it is a pawn promotion
                        pawn_promotion = True
                    moves.append(Move((row, column), (row + move_amount, column - 1),
                                      self.board, pawn_promotion=pawn_promotion))
                if (row + move_amount, column - 1) == self.en_passant_possible:
                    attacking_piece = blocking_piece = False
                    if king_row == row:
                        if king_column < column:  # King is left of pawn
                            # inside_range between king and pawn; outside_range between pawn and border
                            inside_range = range(king_column + 1, column - 1)
                            outside_range = range(column + 1, len(self.board))
                        else:  # King is right of pawn
                            inside_range = range(king_column - 1, column, -1)
                            outside_range = range(column - 2, -1, -1)
                        for i in inside_range:
                            if self.board[row][i] != '--':
                                blocking_piece = True
                        for i in outside_range:
                            square = self.board[row][i]
                            if square[0] == opponent and (square[1] == 'R' or square[1] == 'Q'):
                                attacking_piece = True
                            elif square != '--':
                                blocking_piece = True
                    if not attacking_piece or blocking_piece:
                        moves.append(Move((row, column), (row + move_amount, column - 1), self.board, en_passant=True))
        if column + 1 <= len(self.board) - 1:  # Captures right
            if not piece_pinned or pin_direction == (move_amount, 1):
                if self.board[row + move_amount][column + 1][0] == opponent:
                    if row + move_amount == back_row:  # If piece gets to back rank, it is a pawn promotion
                        pawn_promotion = True
                    moves.append(Move((row, column), (row + move_amount, column + 1),
                                      self.board, pawn_promotion=pawn_promotion))
                if (row + move_amount, column + 1) == self.en_passant_possible:
                    attacking_piece = blocking_piece = False
                    if king_row == row:
                        if king_column < column:  # King is left of pawn
                            # inside_range between king and pawn; outside_range between pawn and border
                            inside_range = range(king_column + 1, column)
                            outside_range = range(column + 2, len(self.board))
                        else:  # King is right of pawn
                            inside_range = range(king_column - 1, column + 1, -1)
                            outside_range = range(column - 1, -1, -1)
                        for i in inside_range:
                            if self.board[row][i] != '--':
                                blocking_piece = True
                        for i in outside_range:
                            square = self.board[row][i]
                            if square[0] == opponent and (square[1] == 'R' or square[1] == 'Q'):
                                attacking_piece = True
                            elif square != '--':
                                blocking_piece = True
                    if not attacking_piece or blocking_piece:
                        moves.append(Move((row, column), (row + move_amount, column + 1), self.board, en_passant=True))
    def get_rook_moves(self, row, column, moves):
        """Gets all rook moves for the rook located at (row, column) and adds moves to move log"""
        opponent = 'b' if self.white_to_move else 'w'

        piece_pinned = False
        pin_direction = ()
        for i in range(len(self.pins) - 1, -1, -1):
            if self.pins[i][0] == row and self.pins[i][1] == column:
                piece_pinned = True
                pin_direction = (self.pins[i][2], self.pins[i][3])
                if self.board[row][column][1] != 'Q':  # Can't remove queen from pin on rook moves (only bishop moves)
                    self.pins.remove(self.pins[i])
                break
        directions = [(-1, 0), (0, -1), (1, 0), (0, 1)]  # Tuples indicate (row, column) movements possible
        for d in directions:
            for i in range(1, len(self.board)):
                end_row = row + d[0] * i  # Potentially moves up/down to 7 rows
                end_column = column + d[1] * i  # Potentially moves up/down to 7 columns
                if 0 <= end_row < len(self.board) and 0 <= end_column < len(self.board):  # Makes sure on the board
                    if not piece_pinned or pin_direction == d or pin_direction == (-d[0], -d[1]):
                        end_piece = self.board[end_row][end_column]
                        if end_piece == '--':  # Valid move to empty space
                            moves.append(Move((row, column), (end_row, end_column), self.board))
                        elif end_piece[0] == opponent:  # Valid move to capture
                            moves.append(Move((row, column), (end_row, end_column), self.board))
                            break
                        else:  # Cannot take friendly piece
                            break
                else:  # Cannot move off board
                    break
    def get_knight_moves(self, row, column, moves):
        """Gets all knight moves for the knight located at (row, column) and adds moves to move log"""
        opponent = 'b' if self.white_to_move else 'w'
        piece_pinned = False
        for i in range(len(self.pins) - 1, -1, -1):
            if self.pins[i][0] == row and self.pins[i][1] == column:
                piece_pinned = True
                self.pins.remove(self.pins[i])
                break
        # Tuples indicate (row, column) movements possible
        directions = [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]
        for d in directions:
            end_row = row + d[0]
            end_column = column + d[1]
            if 0 <= end_row < len(self.board) and 0 <= end_column < len(self.board):  # Makes sure on the board
                if not piece_pinned:
                    end_piece = self.board[end_row][end_column]
                    if end_piece[0] == opponent:  # Valid move to capture
                        moves.append(Move((row, column), (end_row, end_column), self.board))
                    elif end_piece == '--':  # Valid move to empty space
                        moves.append(Move((row, column), (end_row, end_column), self.board))
    def get_bishop_moves(self, row, column, moves):
        """Gets all bishop moves for the bishop located at (row, column) and adds moves to move log"""
        opponent = 'b' if self.white_to_move else 'w'
        piece_pinned = False
        pin_direction = ()
        for i in range(len(self.pins) - 1, -1, -1):
            if self.pins[i][0] == row and self.pins[i][1] == column:
                piece_pinned = True
                pin_direction = (self.pins[i][2], self.pins[i][3])
                self.pins.remove(self.pins[i])
                break
        directions = [(-1, -1), (-1, 1), (1, 1), (1, -1)]  # Tuples indicate (row, column) movements possible
        for d in directions:
            for i in range(1, len(self.board)):
                # See get_rook_moves for explanation; same here but for diagonals
                end_row = row + d[0] * i
                end_column = column + d[1] * i

                if 0 <= end_row < len(self.board) and 0 <= end_column < len(self.board):  # Makes sure on the board
                    if not piece_pinned or pin_direction == d or pin_direction == (-d[0], -d[1]):
                        end_piece = self.board[end_row][end_column]
                        if end_piece == '--':  # Valid move to empty space
                            moves.append(Move((row, column), (end_row, end_column), self.board))
                        elif end_piece[0] == opponent:  # Valid move to capture
                            moves.append(Move((row, column), (end_row, end_column), self.board))
                            break
                        else:  # Cannot take friendly piece
                            break
                else:  # Cannot move off board
                    break
    def get_queen_moves(self, row, column, moves):
        """Gets all queen moves for the queen located at (row, column) and adds moves to move log"""
        self.get_bishop_moves(row, column, moves)
        self.get_rook_moves(row, column, moves)
    def get_king_moves(self, row, column, moves):
        """Gets all king moves for the king located at (row, column) and adds moves to move log"""
        ally = 'w' if self.white_to_move else 'b'
        row_moves = (-1, -1, -1, 0, 0, 1, 1, 1)
        column_moves = (-1, 0, 1, -1, 1, -1, 0, 1)
        for i in range(len(self.board)):
            end_row = row + row_moves[i]
            end_column = column + column_moves[i]
            if 0 <= end_row < len(self.board) and 0 <= end_column < len(self.board):  # Makes sure on the board
                end_piece = self.board[end_row][end_column]
                if end_piece[0] != ally:  # Empty or enemy piece
                    # Places king on end square and checks for checks
                    if ally == 'w':
                        self.white_king_location = (end_row, end_column)
                    else:
                        self.black_king_location = (end_row, end_column)
                    in_check, pins, checks = self.check_for_pins_and_checks()
                    if not in_check:
                        moves.append(Move((row, column), (end_row, end_column), self.board))
                    # Places king back on original location
                    if ally == 'w':
                        self.white_king_location = (row, column)
                    else:
                        self.black_king_location = (row, column)
        self.get_castle_moves(row, column, moves, ally)
    def get_castle_moves(self, row, column, moves, ally):
        if self.square_under_attack(row, column, ally):
            return  # Can't castle while in check
        if (self.white_to_move and self.white_castle_king_side) or \
                (not self.white_to_move and self.black_castle_king_side):
            self.get_king_side_castle_moves(row, column, moves, ally)
        if (self.white_to_move and self.white_castle_queen_side) or \
                (not self.white_to_move and self.black_castle_queen_side):
            self.get_queen_side_castle_moves(row, column, moves, ally)
    def get_king_side_castle_moves(self, row, column, moves, ally):
        if self.board[row][column + 1] == '--' and self.board[row][column + 2] == '--' and \
                not self.square_under_attack(row, column + 1, ally) and not self.square_under_attack(row, column + 2,
                                                                                                     ally):
            moves.append(Move((row, column), (row, column + 2), self.board, castle=True))
    def get_queen_side_castle_moves(self, row, column, moves, ally):
        if self.board[row][column - 1] == '--' and self.board[row][column - 2] == '--' and \
                self.board[row][column - 3] == '--' and not self.square_under_attack(row, column - 1, ally) and \
                not self.square_under_attack(row, column - 2, ally):
            moves.append(Move((row, column), (row, column - 2), self.board, castle=True))
    def update_castle_rights(self, move):
        # If king or rook moved
        if move.piece_moved == 'wK':
            self.white_castle_queen_side = False
            self.white_castle_king_side = False
        elif move.piece_moved == 'bK':
            self.black_castle_queen_side = False
            self.black_castle_king_side = False
        elif move.piece_moved == 'wR':
            if move.start_row == 7:
                if move.start_column == 7:
                    self.white_castle_king_side = False
                elif move.start_column == 0:
                    self.white_castle_queen_side = False
        elif move.piece_moved == 'bR':
            if move.start_row == 0:
                if move.start_column == 7:
                    self.black_castle_king_side = False
                elif move.start_column == 0:
                    self.black_castle_queen_side = False
        # If rook is captured
        if move.piece_captured == 'wR':
            if move.end_row == 7:
                if move.end_column == 0:
                    self.white_castle_queen_side = False
                elif move.end_column == 7:
                    self.white_castle_king_side = False
        elif move.piece_captured == 'bR':
            if move.end_row == 0:
                if move.end_column == 0:
                    self.black_castle_queen_side = False
                elif move.end_column == 7:
                    self.black_castle_king_side = False
    def square_under_attack(self, row, column, ally):
        opponent = 'b' if self.white_to_move else 'w'
        directions = ((-1, 0), (0, -1), (1, 0), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1))
        for j in range(len(directions)):
            d = directions[j]
            for i in range(1, len(self.board)):
                end_row = row + d[0] * i
                end_column = column + d[1] * i
                if 0 <= end_row < len(self.board) and 0 <= end_column < len(self.board):
                    end_piece = self.board[end_row][end_column]
                    if end_piece[0] == ally:  # no attack from that direction
                        break
                    elif end_piece[0] == opponent:
                        piece_type = end_piece[1]
                        if (0 <= j <= 3 and piece_type == 'R') or (4 <= j <= 7 and piece_type == 'B') or \
                                (i == 1 and piece_type == 'P' and ((opponent == 'w' and 6 <= j <= 7)
                                                                   or (opponent == 'b' and 4 <= j <= 5))) or \
                                (piece_type == 'Q') or (i == 1 and piece_type == 'K'):
                            return True
                        else:  # Enemy piece but not applying check
                            break
                else:  # Off board
                    break
        knight_moves = ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1))
        for move in knight_moves:
            end_row = row + move[0]
            end_column = column + move[1]
            if 0 <= end_row < len(self.board) and 0 <= end_column < len(self.board):
                end_piece = self.board[end_row][end_column]
                if end_piece[0] == opponent and end_piece[1] == 'N':
                    return True
        return False
    def check_for_pins_and_checks(self):
        pins = []
        checks = []
        in_check = False
        if self.white_to_move:
            opponent = 'b'
            ally = 'w'
            start_row, start_column = self.white_king_location[0], self.white_king_location[1]
        else:
            opponent = 'w'
            ally = 'b'
            start_row, start_column = self.black_king_location[0], self.black_king_location[1]
        directions = ((-1, 0), (0, -1), (1, 0), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1))
        for j in range(len(directions)):
            d = directions[j]
            possible_pin = ()  # Resets possible pins
            for i in range(1, len(self.board)):
                end_row = start_row + d[0] * i
                end_column = start_column + d[1] * i
                if 0 <= end_row < len(self.board) and 0 <= end_column < len(self.board):
                    end_piece = self.board[end_row][end_column]
                    if end_piece[0] == ally and end_piece[1] != 'K':
                        if possible_pin == ():  # 1st ally piece can be pinned
                            possible_pin = (end_row, end_column, d[0], d[1])
                        else:  # 2nd ally piece, so no pin or check possible
                            break
                    elif end_piece[0] == opponent:
                        piece_type = end_piece[1]
                        if (0 <= j <= 3 and piece_type == 'R') or (4 <= j <= 7 and piece_type == 'B') or \
                                (i == 1 and piece_type == 'P' and ((opponent == 'w' and 6 <= j <= 7)
                                                                   or (opponent == 'b' and 4 <= j <= 5))) or \
                                (piece_type == 'Q') or (i == 1 and piece_type == 'K'):
                            if possible_pin == ():  # no piece blocking, so check
                                in_check = True
                                checks.append((end_row, end_column, d[0], d[1]))
                                break
                            else:  # Piece blocking, so pin
                                pins.append(possible_pin)
                                break
                        else:  # Enemy piece but not applying check
                            break
                else:  # Off board
                    break
        knight_moves = ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1))
        for move in knight_moves:
            end_row = start_row + move[0]
            end_column = start_column + move[1]
            if 0 <= end_row < len(self.board) and 0 <= end_column < len(self.board):
                end_piece = self.board[end_row][end_column]
                if end_piece[0] == opponent and end_piece[1] == 'N':
                    in_check = True
                    checks.append((end_row, end_column, move[0], move[1]))
        return in_check, pins, checks
class CastleRights:
    def __init__(self, white_king_side, black_king_side, white_queen_side, black_queen_side):
        self.white_king_side = white_king_side
        self.black_king_side = black_king_side
        self.white_queen_side = white_queen_side
        self.black_queen_side = black_queen_side
class Move:
    ranks_to_rows = {'1': 7, '2': 6, '3': 5, '4': 4,
                     '5': 3, '6': 2, '7': 1, '8': 0}
    rows_to_ranks = {v: k for k, v in ranks_to_rows.items()}
    files_to_columns = {'a': 0, 'b': 1, 'c': 2, 'd': 3,
                        'e': 4, 'f': 5, 'g': 6, 'h': 7}
    columns_to_files = {v: k for k, v in files_to_columns.items()}
    def __init__(self, start_square, end_square, board, en_passant=False, pawn_promotion=False, castle=False):
        self.start_row, self.start_column = start_square[0], start_square[1]
        self.end_row, self.end_column = end_square[0], end_square[1]
        self.piece_moved = board[self.start_row][self.start_column]
        self.piece_captured = board[self.end_row][self.end_column]
        self.is_pawn_promotion = pawn_promotion
        # En passant
        self.is_en_passant_move = en_passant
        if self.is_en_passant_move:
            self.piece_captured = 'wP' if self.piece_moved == 'bP' else 'bP'
        self.is_castle_move = castle
        self.is_capture = self.piece_captured != '--'
        self.move_id = self.start_row * 1000 + self.start_column * 100 + self.end_row * 10 + self.end_column
    def __eq__(self, other):
        if isinstance(other, Move):
            return self.move_id == other.move_id
        return False
    def get_chess_notation(self):
        return self.get_rank_file(self.start_row, self.start_column) + self.get_rank_file(self.end_row, self.end_column)
    def get_rank_file(self, rank, column):
        return self.columns_to_files[column] + self.rows_to_ranks[rank]
    def __str__(self):
        # Castling
        if self.is_castle_move:
            return 'O-O' if self.end_column == 6 else 'O-O-O'
        end_square = self.get_rank_file(self.end_row, self.end_column)
        # Pawn moves
        if self.piece_moved[1] == 'P':
            if self.is_capture and self.is_pawn_promotion:  # Pawn promotion
                return f'{end_square}={promoted_piece}'
            elif self.is_capture and not self.is_pawn_promotion:  # Capture move
                return f'{self.columns_to_files[self.start_column]}x{end_square}'
            else:  # Normal movement
                return end_square
        # Other piece moves
        move_string = self.piece_moved[1]
        if self.is_capture:
            move_string += 'x'
        return f'{move_string}{end_square}'
############################################################################################
def text_objects(text, font):
    textSurface = font.render(text, True, RED)
    return textSurface, textSurface.get_rect()
def load_images():
    pieces = ['bR', 'bN', 'bB', 'bQ', 'bK', 'bB', 'bN', 'bR', 'bP',
              'wR', 'wN', 'wB', 'wQ', 'wK', 'wB', 'wN', 'wR', 'wP']
    for piece in pieces:
        images[piece] = p.transform.smoothscale(p.image.load(f'C:\\Users\\SY252556\\OneDrive - Xaverian College\\Downloads\\NEA\\images\\{piece}.png'), (sq_size, sq_size))
def draw_button(screen, rect, text, font, colour, hover_colour):
    import pygame as p
    mouse_pos = p.mouse.get_pos()
    is_hover = rect.collidepoint(mouse_pos)
    p.draw.rect(screen, hover_colour if is_hover else colour, rect)
    label = font.render(text, True, BLACK)
    screen.blit(label, (rect.x + (rect.width - label.get_width()) // 2,
                        rect.y + (rect.height - label.get_height()) // 2))
    return is_hover
def get_user_input(prompt_text):
    import pygame as p
    screen = p.display.get_surface()
    font = p.font.SysFont("twcen", 28)
    input_box = p.Rect(300, 300, 300, 40)
    text = ""
    active = True
    while active:
        for event in p.event.get():
            if event.type == p.QUIT:
                return None
            if event.type == p.KEYDOWN:
                if event.key == p.K_RETURN:
                    return text
                elif event.key == p.K_BACKSPACE:
                    text = text[:-1]
                else:
                    text += event.unicode
        screen.fill(BLACK)
        prompt_surface = font.render(prompt_text, True, WHITE)
        screen.blit(prompt_surface, (300, 250))
        txt_surface = font.render(text, True, p.Color("white"))
        screen.blit(txt_surface, (input_box.x + 5, input_box.y + 5))
        p.draw.rect(screen, p.Color("white"), input_box, 2)
        p.display.flip()
def settings_menu():
    import pygame as p
    screen = p.display.get_surface()
    font = p.font.SysFont("twcen", 32)
    button_rect = p.Rect(200, 200, 400, 60)
    back_rect = p.Rect(200, 300, 400, 60)
    running = True
    while running:
        stockfish_difficulty = get_difficulty()
        for event in p.event.get():
            if event.type == p.MOUSEBUTTONDOWN:
                if button_rect.collidepoint(event.pos):
                    value = get_user_input("Enter Stockfish difficulty (0–20):")
                    if value.isdigit():
                        difficulty = max(0, min(20, int(value)))
                        set_difficulty(difficulty)
            if event.type == p.MOUSEBUTTONDOWN:
                if back_rect.collidepoint(event.pos):
                    return
        button_width = 400
        button_height = 60
        centre_x = (board_width + move_log_panel_width) // 2
        back_rect=p.Rect(centre_x - button_width // 2, 400, button_width, button_height)
        button_rect=p.Rect(centre_x - button_width // 2, 300, button_width, button_height)
        screen.fill(BLACK)
        draw_button(screen, button_rect, "Set Stockfish Difficulty", font,
                    RED, WHITE)
        draw_button(screen, back_rect, "Back", font,
                    RED, WHITE)
        diff_label = font.render(f"Current difficulty: {stockfish_difficulty}", True, p.Color("white"))
        screen.blit(diff_label, (300, 200))
        p.display.flip()
def main():
    """Main function which handles user input and updates graphics"""
    screen = p.display.set_mode((board_width + move_log_panel_width, board_height))
    clock = p.time.Clock()
    screen.fill(p.Color('white'))
    move_log_font = p.font.SysFont('twcen', 14, False, False)
    game_state = GameState()
    valid_moves = game_state.get_valid_moves()
    move_made = False  # Flag variable for when a move is made
    animate = False  # Flag variable for when a move should be animated
    load_images()
    running = True
    square_selected = ()  # Keeps track of the last click by user (tuple: (row, column))
    player_clicks = []  # Keeps track of player clicks (two tuples: ex. [(6, 4), (4, 4)])
    game_over = False
    while running:
        human_turn = (game_state.white_to_move and player_one) or (not game_state.white_to_move and player_two)
        for event in p.event.get():
            if event.type == p.QUIT:
                running = False
            elif event.type == p.MOUSEBUTTONDOWN:
                if not game_over and human_turn:
                    location = p.mouse.get_pos()  # (x, y) location of mouse
                    column = location[0] // sq_size
                    row = location[1] // sq_size
                    if square_selected == (row, column) or column >= dimension:  # User clicks same square or move log
                        square_selected = ()  # Deselects
                        player_clicks = []  # Clears player clicks
                    else:
                        square_selected = (row, column)
                        player_clicks.append(square_selected)  # Appends both 1st and 2nd clicks
                    if len(player_clicks) == 2:
                        move = Move(player_clicks[0], player_clicks[1], game_state.board)
                        for i in range(len(valid_moves)):
                            if move == valid_moves[i]:
                                game_state.make_move(valid_moves[i])
                                move_made = True
                                animate = True
                                square_selected = ()  # Resets user clicks
                                player_clicks = []
                        if not move_made:
                            player_clicks = [square_selected]
            elif event.type == p.KEYDOWN:
                if event.key == p.K_z:  # Undo move when 'z' is pressed
                    game_state.undo_move()
                    move_made = True
                    animate = False
                    game_over = False
                if event.key == p.K_r:  # Reset board when 'r is pressed
                    game_state = GameState()
                    valid_moves = game_state.get_valid_moves()
                    square_selected = ()
                    player_clicks = []
                    move_made = False
                    animate = False
                    game_over = False
        if not game_over and not human_turn:
            AI_move = find_best_move(game_state, valid_moves)
            game_state.make_move(AI_move)
            move_made = True
            animate = True
        if move_made:
            if animate:
                animate_move(game_state.move_log[-1], screen, game_state.board, clock)
            valid_moves = game_state.get_valid_moves()
            move_made = False
            animate = False
        draw_game_state(screen, game_state, square_selected, move_log_font)
        if game_state.checkmate or game_state.stalemate:
            game_over = True
            if game_state.stalemate:
                text = 'Stalemate'
            else:
                text = 'Black wins by checkmate' if game_state.white_to_move else 'White wins by checkmate'
            draw_endgame_text(screen, text)
        clock.tick(max_fps)
        p.display.flip()
def draw_game_state(screen, game_state, square_selected, move_log_font):
    draw_board(screen)  # Draws squares on the board
    highlight_squares(screen, game_state, square_selected)  # Adds highlighting
    draw_pieces(screen, game_state.board)  # Draws pieces on the board
    draw_move_log(screen, game_state, move_log_font)  # Draws the move log
def draw_board(screen):
    for row in range(dimension):
        for column in range(dimension):
            colour = colours[((row + column) % 2)]
            p.draw.rect(screen, colour, p.Rect(column * sq_size, row * sq_size, sq_size, sq_size))
def highlight_squares(screen, game_state, square_selected):
    if square_selected != ():
        row, column = square_selected
        if game_state.board[row][column][0] == ('w' if game_state.white_to_move else 'b'):  # Clicks on own piece
            s = p.Surface((sq_size, sq_size))
            s.set_alpha(70)  # Transperancy value; 0 transparent; 255 opaque
            s.fill(p.Color('yellow'))
            screen.blit(s, (column * sq_size, row * sq_size))
    if len(game_state.move_log) != 0:
        last_move = game_state.move_log[-1]
        start_row, start_column = last_move.start_row, last_move.start_column
        end_row, end_column = last_move.end_row, last_move.end_column
        s = p.Surface((sq_size, sq_size))
        s.set_alpha(70)
        s.fill(p.Color('yellow'))
        screen.blit(s, (start_column * sq_size, start_row * sq_size))
        screen.blit(s, (end_column * sq_size, end_row * sq_size))
def draw_pieces(screen, board):
    for row in range(dimension):
        for column in range(dimension):
            piece = board[row][column]
            if piece != '--':  # Add pieces if not an empty square
                screen.blit(images[piece], p.Rect(column * sq_size, row * sq_size, sq_size, sq_size))
def draw_move_log(screen, game_state, font):
    move_log_area = p.Rect(board_width, 0, move_log_panel_width, move_log_panel_height)
    p.draw.rect(screen, p.Color('#2d2d2e'), move_log_area)
    move_log = game_state.move_log
    move_texts = []
    for i in range(0, len(move_log), 2):
        move_string = f'{i // 2 + 1}. {str(move_log[i])} '
        if i + 1 < len(move_log):  # Makes sure black has made a move
            move_string += f'{str(move_log[i + 1])} '
        move_texts.append(move_string)
    move_per_row = 2
    padding = 5
    line_spacing = 2
    text_y = padding
    for i in range(0, len(move_texts), move_per_row):
        text = ''
        for j in range(move_per_row):
            if i + j < len(move_texts):
                text += move_texts[i + j]
        text_object = font.render(text, True, p.Color('whitesmoke'))
        text_location = move_log_area.move(padding, text_y)
        screen.blit(text_object, text_location)
        text_y += text_object.get_height() + line_spacing
def animate_move(move, screen, board, clock):
    delta_row = move.end_row - move.start_row
    delta_column = move.end_column - move.start_column
    frames_per_square = 5
    frame_count = (abs(delta_row) + abs(delta_column)) * frames_per_square
    for frame in range(frame_count + 1):
        row, column = (move.start_row + delta_row*frame/frame_count, move.start_column + delta_column*frame/frame_count)
        draw_board(screen)
        draw_pieces(screen, board)
        colour = colours[(move.end_row + move.end_column) % 2]
        end_square = p.Rect(move.end_column * sq_size, move.end_row * sq_size, sq_size, sq_size)
        p.draw.rect(screen, colour, end_square)
        if move.piece_captured != '--':
            if move.is_en_passant_move:
                en_passant_row = move.end_row + 1 if move.piece_captured[0] == 'b' else move.end_row - 1
                end_square = p.Rect(move.end_column * sq_size, en_passant_row * sq_size, sq_size, sq_size)
            screen.blit(images[move.piece_captured], end_square)
        screen.blit(images[move.piece_moved], p.Rect(column * sq_size, row * sq_size, sq_size, sq_size))
        p.display.flip()
        clock.tick(60)
def draw_endgame_text(screen, text):
    font = p.font.SysFont('twcen', 32, True, False)
    text_object = font.render(text, True, p.Color('gray'), p.Color('mintcream'))
    text_location = p.Rect(0, 0, board_width, board_height).move(board_width/2 - text_object.get_width()/2,board_height/2 - text_object.get_height()/2)
    screen.blit(text_object, text_location)
    text_object = font.render(text, True, p.Color('black'))
    screen.blit(text_object, text_location.move(2, 2))
if __name__ == "__main__":
    import pygame as p
    screen = p.display.set_mode((board_width + move_log_panel_width, board_height))
    font = p.font.SysFont("twcen", 32)
    button_width = 400
    button_height = 60
    centre_x = (board_width + move_log_panel_width) // 2
    settings_rect=p.Rect(centre_x - button_width // 2, 400, button_width, button_height)
    play_rect=p.Rect(centre_x - button_width // 2, 300, button_width, button_height)
    quit_rect=p.Rect(centre_x - button_width // 2, 500, button_width, button_height)
    running = True
    while running:
        for event in p.event.get():
            if event.type == p.MOUSEBUTTONDOWN:
                if settings_rect.collidepoint(event.pos):
                    settings_menu()
                if play_rect.collidepoint(event.pos):
                    main()
                if quit_rect.collidepoint(event.pos):
                    running = False
        screen.fill(BLACK)
        largeText = p.font.SysFont("twcen", 72)
        TextSurf, TextRect = text_objects("CHESS", largeText)
        TextRect.center = ((board_width + move_log_panel_width) / 2, (board_height / 5))
        screen.blit(TextSurf, TextRect)
        draw_button(screen, play_rect, "Play", font,
                    RED, WHITE)
        draw_button(screen, settings_rect, "Settings", font,
                    RED, WHITE)
        draw_button(screen, quit_rect, "Quit", font,
                    RED, WHITE)
        p.display.flip()
    p.quit()
