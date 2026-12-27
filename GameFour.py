import pyxel

# 盤の設定
TILE = 8  # 1マスの大きさ（ピクセル）
COLS, ROWS = 11, 10
BOARD_W, BOARD_H = COLS * TILE, ROWS * TILE
WIN_LENGTH = 4  # 勝利になる連続数

# 駒の動き
GRAVITY = 0.4
MAX_SPEED = 5

# プレイヤー
DEFAULT_PLAYERS = 2
PLAYER_COLORS = [9, 3, 6, 8, 11, 12, 15]
# 再戦のキーと、そのときの人数
REPLAY_KEYS = {
    pyxel.KEY_2: 2,
    pyxel.KEY_3: 3,
    pyxel.KEY_4: 4,
    pyxel.KEY_5: 5,
    pyxel.KEY_6: 6,
    pyxel.KEY_7: 7,
}

# 落ちる方向: 矢印キー -> (名前, 横向き, 縦向き)
DIRECTIONS = {
    pyxel.KEY_LEFT: ("a", -1, 0),
    pyxel.KEY_RIGHT: ("d", 1, 0),
    pyxel.KEY_UP: ("w", 0, -1),
    pyxel.KEY_DOWN: ("s", 0, 1),
}
# 矢印の絵の位置（イメージバンク1の、何マス目か）
ARROW_TILES = {"w": (0, 1), "a": (1, 1), "s": (1, 0), "d": (0, 0)}

# 4連を調べる向き: 縦、横、右下、左下
LINE_DIRECTIONS = ((0, 1), (1, 0), (1, 1), (-1, 1))


class Block:
    """盤に置かれた駒"""

    def __init__(self, x, y, player):
        self.x, self.y = x, y
        self.sx, self.sy = 0, 0
        self.player = player  # 0から始まるプレイヤー番号
        self.blink_count = 0  # 0なら点滅しない

    def start_blink(self):
        self.blink_count = 1

    def draw(self):
        # 少し待ってから、7フレームごとに点滅する
        is_hidden = self.blink_count >= 67 and self.blink_count // 7 % 2 == 1
        if not is_hidden:
            pyxel.rect(self.x, self.y, TILE, TILE, PLAYER_COLORS[self.player])
        if self.blink_count:
            self.blink_count += 1


class Arrow:
    """落ちる方向を示す矢印（表示されてから点滅して消える）"""

    def __init__(self, direction):
        self.direction = direction
        self.life = 60

    def update(self):
        self.life = max(self.life - 1, 0)

    def draw(self):
        if self.life // 15 % 2 == 1:
            tx, ty = ARROW_TILES[self.direction]
            pyxel.blt(1, pyxel.height - 17, 1, tx * TILE, ty * TILE, TILE, TILE, 0)


class Result:
    """対局の結果"""

    def __init__(self):
        self.is_finished = False
        self.message = ""
        self.timer = 60  # 終了してから結果を表示するまでの時間

    def finish(self, message):
        self.is_finished = True
        self.message = message

    def update(self):
        if self.is_finished:
            self.timer = max(self.timer - 1, 0)

    def draw(self):
        if self.timer == 0:
            pyxel.rect(0, pyxel.height - 18, pyxel.width, 18, 7)
            pyxel.text(11, pyxel.height - 15, self.message, 0)
            pyxel.text(11, pyxel.height - 7, "2-7:Replay", 0)


def slide(pos, speed, limit, obstacles):
    """1つの軸で駒を動かし、(新しい位置, 新しい速度) を返す

    obstacles は、同じ列（または行）にある他の駒の位置。
    """
    new_pos = pos + speed
    for obstacle in obstacles:
        if is_touching(new_pos, obstacle):
            # ぶつかった駒の隣で止まる
            if new_pos < obstacle:
                return obstacle - TILE, 0
            return obstacle + TILE, 0
    if 0 <= new_pos <= limit:
        return new_pos, speed
    # 盤の端で止まる
    return max(0, min(new_pos, limit)), 0


def is_touching(a, b):
    return a + TILE >= b and a <= b + TILE


def clamp_speed(speed):
    return max(-MAX_SPEED, min(speed, MAX_SPEED))


class App:
    def __init__(self):
        pyxel.init(BOARD_W + 1, BOARD_H + 20)
        pyxel.load("board.pyxres")
        self.is_music_on = False
        self.start(DEFAULT_PLAYERS)
        pyxel.run(self.update, self.draw)

    def start(self, player_count):
        """新しい対局を始める"""
        pyxel.mouse(True)
        self.player_count = player_count
        self.turn = 0
        self.blocks = []
        self.ax, self.ay = 0, GRAVITY
        self.arrow = Arrow("s")
        self.result = Result()

    # ---- 更新 ----

    def update(self):
        if self.result.is_finished:
            self.update_finished()
        else:
            self.update_playing()
        self.result.update()

    def update_playing(self):
        # 駒が動いている間は操作できない
        if self.is_stopped():
            self.handle_place()
            self.handle_direction()
        self.handle_music()

        for block in self.blocks:
            self.move(block)
        self.arrow.update()

        if self.is_stopped():
            self.check_result()

    def update_finished(self):
        pyxel.mouse(False)
        for key, player_count in REPLAY_KEYS.items():
            if pyxel.btnp(key):
                self.start(player_count)

    # ---- 入力 ----

    def handle_place(self):
        """クリックしたマスに駒を置く"""
        if not pyxel.btnp(pyxel.MOUSE_BUTTON_LEFT):
            return
        x = pyxel.mouse_x // TILE * TILE
        y = pyxel.mouse_y // TILE * TILE
        in_board = 0 <= x < BOARD_W and 0 <= y < BOARD_H
        is_empty = all((x, y) != (b.x, b.y) for b in self.blocks)
        if in_board and is_empty:
            self.blocks.append(Block(x, y, self.turn))
            self.next_turn()

    def handle_direction(self):
        """矢印キーで落ちる方向を変える"""
        for key, (name, dx, dy) in DIRECTIONS.items():
            if pyxel.btnp(key):
                if name != self.arrow.direction:
                    self.ax, self.ay = dx * GRAVITY, dy * GRAVITY
                    self.arrow = Arrow(name)
                    self.next_turn()
                return

    def handle_music(self):
        """Pキーで音楽のON/OFFを切り替える"""
        if pyxel.btnp(pyxel.KEY_P):
            if self.is_music_on:
                self.stop_music()
            else:
                pyxel.playm(0, loop=True)
                self.is_music_on = True

    def stop_music(self):
        if self.is_music_on:
            pyxel.stop()
            self.is_music_on = False

    def next_turn(self):
        self.turn = (self.turn + 1) % self.player_count

    # ---- 駒の動き ----

    def move(self, block):
        others = [b for b in self.blocks if b is not block]

        same_row = [b.x for b in others if b.y == block.y]
        speed = clamp_speed(block.sx + self.ax)
        block.x, block.sx = slide(block.x, speed, BOARD_W - TILE, same_row)

        # 横に動かした後の位置で調べる
        same_col = [b.y for b in others if b.x == block.x]
        speed = clamp_speed(block.sy + self.ay)
        block.y, block.sy = slide(block.y, speed, BOARD_H - TILE, same_col)

    def is_stopped(self):
        # 速度が0でも、マスの途中にいる駒があれば停止とみなさない
        return all(
            abs(b.sx) < 1e-6 and abs(b.sy) < 1e-6
            and b.x % TILE == 0 and b.y % TILE == 0
            for b in self.blocks
        )

    # ---- 勝敗 ----

    def check_result(self):
        line = self.find_line()
        if line:
            for block in line:
                block.start_blink()
            self.result.finish(f"P{line[0].player + 1}:WIN!!")
        elif len(self.blocks) >= COLS * ROWS:
            self.result.finish("DRAW!!")

        if self.result.is_finished:
            self.stop_music()

    def find_line(self):
        """同じプレイヤーの駒が並んだ列を返す（なければ None）"""
        board = {(b.x, b.y): b for b in self.blocks}
        for block in self.blocks:
            for dx, dy in LINE_DIRECTIONS:
                line = [
                    board.get((block.x + i * TILE * dx, block.y + i * TILE * dy))
                    for i in range(WIN_LENGTH)
                ]
                if all(b and b.player == block.player for b in line):
                    return line
        return None

    # ---- 描画 ----

    def draw(self):
        pyxel.cls(0)
        for block in self.blocks:
            block.draw()
        pyxel.bltm(0, 0, 1, 0, 0, BOARD_W + 1, BOARD_H + 1, 0)
        self.arrow.draw()
        status = f"P:{self.turn + 1}  G:{self.arrow.direction}"
        pyxel.text(11, pyxel.height - 15, status, 7)
        self.result.draw()


App()
