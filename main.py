import random
from dataclasses import dataclass

import pygame


CELL = 30
BOARD_W = 10
BOARD_H = 20

SIDE_W = 6  # side panel in cells
TOP_PAD = 1

FPS = 60
DROP_MS_START = 650
DROP_MS_MIN = 90
LINES_PER_LEVEL = 10

BG = (18, 18, 22)
GRID = (40, 40, 48)
TEXT = (235, 235, 245)
GHOST = (140, 140, 160)

PIECE_COLORS = {
    "I": (0, 220, 220),
    "O": (240, 220, 0),
    "T": (180, 70, 210),
    "S": (0, 210, 90),
    "Z": (220, 70, 70),
    "J": (70, 110, 240),
    "L": (240, 150, 40),
}


def rotate_cw(cells):
    # rotate around origin (0,0) using matrix (x,y)->(y,-x)
    return [(y, -x) for (x, y) in cells]


SHAPES = {
    # coordinates in a local 4x4-ish space
    "I": [(0, 0), (-1, 0), (1, 0), (2, 0)],
    "O": [(0, 0), (1, 0), (0, 1), (1, 1)],
    "T": [(0, 0), (-1, 0), (1, 0), (0, 1)],
    "S": [(0, 0), (1, 0), (0, 1), (-1, 1)],
    "Z": [(0, 0), (-1, 0), (0, 1), (1, 1)],
    "J": [(0, 0), (-1, 0), (1, 0), (-1, 1)],
    "L": [(0, 0), (-1, 0), (1, 0), (1, 1)],
}


@dataclass(frozen=True)
class Piece:
    kind: str
    rot: int
    x: int
    y: int

    @property
    def color(self):
        return PIECE_COLORS[self.kind]

    def cells(self):
        cells = SHAPES[self.kind]
        if self.kind == "O":
            return [(self.x + cx, self.y + cy) for (cx, cy) in cells]
        r = self.rot % 4
        for _ in range(r):
            cells = rotate_cw(cells)
        return [(self.x + cx, self.y + cy) for (cx, cy) in cells]


def empty_board():
    return [[None for _ in range(BOARD_W)] for _ in range(BOARD_H)]


def in_bounds(x, y):
    return 0 <= x < BOARD_W and y < BOARD_H


def collides(board, piece: Piece):
    for (x, y) in piece.cells():
        if not in_bounds(x, y):
            return True
        if y >= 0 and board[y][x] is not None:
            return True
    return False


def lock_piece(board, piece: Piece):
    for (x, y) in piece.cells():
        if y >= 0:
            board[y][x] = piece.color


def clear_lines(board):
    new_rows = []
    cleared = 0
    for row in board:
        if all(cell is not None for cell in row):
            cleared += 1
        else:
            new_rows.append(row)
    while len(new_rows) < BOARD_H:
        new_rows.insert(0, [None for _ in range(BOARD_W)])
    return new_rows, cleared


def spawn(bag):
    if not bag:
        bag = list(SHAPES.keys())
        random.shuffle(bag)
    kind = bag.pop()
    # spawn near top center; y can be negative
    return Piece(kind=kind, rot=0, x=BOARD_W // 2, y=-1), bag


def soft_drop_delay(level):
    drop = DROP_MS_START - (level * 55)
    return max(DROP_MS_MIN, drop)


def try_move(board, piece, dx, dy):
    moved = Piece(piece.kind, piece.rot, piece.x + dx, piece.y + dy)
    if collides(board, moved):
        return piece, False
    return moved, True


def try_rotate(board, piece):
    if piece.kind == "O":
        return piece, True
    # basic wall kicks (small set)
    candidates = [
        (0, 0),
        (-1, 0),
        (1, 0),
        (-2, 0),
        (2, 0),
        (0, -1),
    ]
    rotated = Piece(piece.kind, (piece.rot + 1) % 4, piece.x, piece.y)
    for (kx, ky) in candidates:
        kicked = Piece(rotated.kind, rotated.rot, rotated.x + kx, rotated.y + ky)
        if not collides(board, kicked):
            return kicked, True
    return piece, False


def hard_drop(board, piece):
    p = piece
    while True:
        nxt, ok = try_move(board, p, 0, 1)
        if not ok:
            return p
        p = nxt


def piece_ghost(board, piece):
    return hard_drop(board, piece)


def draw_cell(surface, x, y, color, offset_x, offset_y, alpha=255):
    px = offset_x + x * CELL
    py = offset_y + y * CELL
    rect = pygame.Rect(px, py, CELL, CELL)
    if alpha == 255:
        pygame.draw.rect(surface, color, rect, border_radius=6)
    else:
        s = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
        s.fill((*color, alpha))
        surface.blit(s, (px, py))


def draw_board(screen, board, ox, oy):
    for y in range(BOARD_H):
        for x in range(BOARD_W):
            c = board[y][x]
            if c is None:
                continue
            draw_cell(screen, x, y, c, ox, oy)


def draw_grid(screen, ox, oy, w_px, h_px):
    for x in range(BOARD_W + 1):
        px = ox + x * CELL
        pygame.draw.line(screen, GRID, (px, oy), (px, oy + h_px))
    for y in range(BOARD_H + 1):
        py = oy + y * CELL
        pygame.draw.line(screen, GRID, (ox, py), (ox + w_px, py))


def render_text(font, text, color=TEXT):
    return font.render(text, True, color)


def main():
    pygame.init()
    pygame.display.set_caption("Tetris - demo_game")

    board_px_w = BOARD_W * CELL
    board_px_h = BOARD_H * CELL
    side_px_w = SIDE_W * CELL
    pad = TOP_PAD * CELL

    w = board_px_w + side_px_w + pad * 2
    h = board_px_h + pad * 2

    screen = pygame.display.set_mode((w, h))
    clock = pygame.time.Clock()

    font = pygame.font.SysFont("Menlo", 18)
    big = pygame.font.SysFont("Menlo", 28, bold=True)

    ox = pad
    oy = pad
    sx = ox + board_px_w + CELL
    sy = oy

    board = empty_board()
    bag = []
    cur, bag = spawn(bag)
    nxt, bag = spawn(bag)

    score = 0
    lines = 0
    level = 0
    paused = False
    game_over = False

    drop_acc = 0

    def add_score(cleared, lvl):
        # classic-ish scoring
        base = {1: 100, 2: 300, 3: 500, 4: 800}.get(cleared, 0)
        return base * (lvl + 1)

    while True:
        dt = clock.tick(FPS)
        drop_acc += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    return
                if event.key == pygame.K_p:
                    if not game_over:
                        paused = not paused
                if game_over:
                    if event.key == pygame.K_r:
                        board = empty_board()
                        bag = []
                        cur, bag = spawn(bag)
                        nxt, bag = spawn(bag)
                        score = 0
                        lines = 0
                        level = 0
                        paused = False
                        game_over = False
                        drop_acc = 0
                    continue
                if paused:
                    continue

                if event.key == pygame.K_LEFT:
                    cur, _ = try_move(board, cur, -1, 0)
                elif event.key == pygame.K_RIGHT:
                    cur, _ = try_move(board, cur, 1, 0)
                elif event.key == pygame.K_DOWN:
                    cur2, ok = try_move(board, cur, 0, 1)
                    if ok:
                        cur = cur2
                        score += 1
                elif event.key == pygame.K_UP:
                    cur, _ = try_rotate(board, cur)
                elif event.key == pygame.K_SPACE:
                    dropped = hard_drop(board, cur)
                    score += max(0, dropped.y - cur.y) * 2
                    cur = dropped
                    lock_piece(board, cur)
                    board, cleared = clear_lines(board)
                    if cleared:
                        lines += cleared
                        level = lines // LINES_PER_LEVEL
                        score += add_score(cleared, level)
                    cur = nxt
                    nxt, bag = spawn(bag)
                    if collides(board, cur):
                        game_over = True

        if not paused and not game_over:
            delay = soft_drop_delay(level)
            if drop_acc >= delay:
                drop_acc = 0
                cur2, ok = try_move(board, cur, 0, 1)
                if ok:
                    cur = cur2
                else:
                    lock_piece(board, cur)
                    board, cleared = clear_lines(board)
                    if cleared:
                        lines += cleared
                        level = lines // LINES_PER_LEVEL
                        score += add_score(cleared, level)
                    cur = nxt
                    nxt, bag = spawn(bag)
                    if collides(board, cur):
                        game_over = True

        screen.fill(BG)

        # board frame
        frame = pygame.Rect(ox - 6, oy - 6, board_px_w + 12, board_px_h + 12)
        pygame.draw.rect(screen, (28, 28, 34), frame, border_radius=12)

        # draw locked blocks
        draw_board(screen, board, ox, oy)

        # ghost
        if not game_over:
            g = piece_ghost(board, cur)
            for (x, y) in g.cells():
                if y >= 0:
                    draw_cell(screen, x, y, GHOST, ox, oy, alpha=90)

        # current piece
        if not game_over:
            for (x, y) in cur.cells():
                if y >= 0:
                    draw_cell(screen, x, y, cur.color, ox, oy)

        # grid overlay
        draw_grid(screen, ox, oy, board_px_w, board_px_h)

        # side panel
        screen.blit(render_text(big, "NEXT"), (sx, sy))
        # draw next piece preview in a 4x4 box
        preview_ox = sx
        preview_oy = sy + 40
        box = pygame.Rect(preview_ox, preview_oy, 4 * CELL, 4 * CELL)
        pygame.draw.rect(screen, (28, 28, 34), box, border_radius=10)
        p = Piece(nxt.kind, 0, 2, 1)  # local coords
        for (x, y) in p.cells():
            draw_cell(screen, x, y, nxt.color, preview_ox, preview_oy)

        info_y = preview_oy + 4 * CELL + 18
        screen.blit(render_text(font, f"Score: {score}"), (sx, info_y))
        screen.blit(render_text(font, f"Lines: {lines}"), (sx, info_y + 24))
        screen.blit(render_text(font, f"Level: {level}"), (sx, info_y + 48))
        screen.blit(render_text(font, "P: Pause"), (sx, info_y + 90))
        screen.blit(render_text(font, "Esc: Quit"), (sx, info_y + 114))

        if paused and not game_over:
            overlay = render_text(big, "PAUSED", (255, 255, 255))
            screen.blit(overlay, (ox + board_px_w // 2 - overlay.get_width() // 2, oy + board_px_h // 2 - 18))

        if game_over:
            over = render_text(big, "GAME OVER", (255, 120, 120))
            hint = render_text(font, "Press R to restart", (255, 255, 255))
            screen.blit(over, (ox + board_px_w // 2 - over.get_width() // 2, oy + board_px_h // 2 - 28))
            screen.blit(hint, (ox + board_px_w // 2 - hint.get_width() // 2, oy + board_px_h // 2 + 10))

        pygame.display.flip()


if __name__ == "__main__":
    main()

