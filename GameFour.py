import pyxel

class Block:
    def __init__(self, x, y, num):
        self.x = x//8*8
        self.y = y//8*8
        self.sx, self.sy = 0, 0
        self.num = num
        colors = [9,3,6,8,11,12,15,16]
        self.color = colors[min(self.num,7)]
        self.count = 0
    
    def draw(self):
        if self.count//7%2==1 and self.count>=60+7:
            pass
        else:
            pyxel.rect(self.x, self.y, 8, 8, self.color)
        if self.count:
            self.count+=1

class Allow:
    def __init__(self, dst):
        self.dst=dst
        self.x, self.y = {"w":(0,1),"a":(1,1),"s":(1,0),"d":(0,0)}[self.dst]
        self.is_life = 60
    
    def update(self):
        self.is_life = max(self.is_life-1, 0)

    def draw(self):
        if self.is_life//15%2==1:
            pyxel.blt(1,pyxel.height-17,1,self.x*8,self.y*8,8,8,0)

class GameClear:
    def __init__(self):
        self.timer = 60
        self.start = False
        self.is_draw = False
    
    def update(self):
        if self.start:
            self.timer = max(0,self.timer-1)
    
    def draw(self):
        if self.timer == 0:
            pyxel.rect(0,pyxel.height-18,pyxel.width,18,7)
            result = "DRAW!!" if self.is_draw else f"P{self.start}:WIN!!"
            pyxel.text(11,pyxel.height-15,result,0)
            pyxel.text(11,pyxel.height-7,f"2-7:Replay",0)

class App:
    def __init__(self):
        ###変数設定###
        #幅、高さ
        self.tile_w, self.tile_h = 11,10
        #勝利になる連続数
        self.win = 4
        #プレイヤーの人数
        self.p_num = 2


        self.w, self.h = self.tile_w * 8, self.tile_h * 8
        pyxel.init(self.w+1, self.h+20)
        pyxel.load("board.pyxres")
        self.start(self.p_num)
        self.play = False
        pyxel.run(self.update, self.draw)
    
    def is_stop(self):
        # 速度が0でも、マスの途中にいる駒があれば停止とみなさない
        return all(
            abs(b.sx) < 1e-6 and abs(b.sy) < 1e-6
            and b.x % 8 == 0 and b.y % 8 == 0
            for b in self.blocks
        )
    
    def nex(self, b):
        nx = b.x + b.sx
        others = [other for other in self.blocks if other is not b]
        tmp = b.sx
        b.sx = 0
        for other in others:
            if nx + 8 < other.x or nx > other.x + 8 or b.y!=other.y:
                continue
            elif nx < other.x:
                return other.x - 8
            else:
                return other.x + 8
        if 0 <= nx <= self.w-8:
            b.sx = tmp
        return max(0, min(nx, self.w-8))
    
    def start(self,num):
        pyxel.mouse(True)
        self.p_num = num
        self.blocks = []
        self.A = 0.4
        self.ax, self.ay = 0.0, self.A
        self.allow = Allow("s")
        self.max_speed = 5
        self.turn = 0
        self.gameclear = GameClear()
    
    def ney(self, b):
        ny = b.y + b.sy
        others = [other for other in self.blocks if other is not b]
        tmp = b.sy
        b.sy = 0
        for other in others:
            if ny + 8 < other.y or ny > other.y + 8 or b.x!=other.x:
                continue
            elif ny < other.y:
                return other.y - 8
            else:
                return other.y + 8
        if 0 <= ny <= self.h-8:
            b.sy = tmp
        return max(0, min(ny, self.h-8))
    
    def move(self, b):
        b.sx = max(min(b.sx + self.ax, self.max_speed), -self.max_speed)
        b.sy = max(min(b.sy + self.ay, self.max_speed), -self.max_speed)
        b.x = self.nex(b)
        b.y = self.ney(b)

    def judge(self):
        for b in self.blocks:
            other_blocks = [other for other in self.blocks if other is not b]
            others = [(other.x,other.y,other.num) for other in other_blocks]
            for jx,jy in ((0,1),(1,0),(1,1),(-1,1)):
                seq = [b]
                for i in range(1, self.win):
                    if (b.x+i*8*jx,b.y+i*8*jy,b.num) not in others:
                        break
                    else:
                        seq.append(other_blocks[others.index((b.x+i*8*jx,b.y+i*8*jy,b.num))])
                        if i == self.win - 1:
                            for s in seq:
                                s.count=1
                            return b.num+1
        return False
    
    def is_full(self):
        return len(self.blocks) >= self.tile_w * self.tile_h
    
    def proceeds(self):
        self.turn = (self.turn+1)%self.p_num

    def switch_music(self):
        if pyxel.btnp(pyxel.KEY_P):
            if self.play:
                pyxel.stop()
                self.play = False
            else:
                pyxel.playm(0,loop=True)
                self.play = True
    
    def update(self):
        if not self.gameclear.start:
            # 生成（重複禁止）
            if pyxel.btnp(pyxel.MOUSE_BUTTON_LEFT):
                gx = (pyxel.mouse_x // 8) * 8
                gy = (pyxel.mouse_y // 8) * 8

                in_board = 0 <= gx < self.w and 0 <= gy < self.h
                if in_board and all(gx != b.x or gy != b.y for b in self.blocks):
                    if self.is_stop():
                        self.blocks.append(Block(gx, gy, self.turn))
                        self.proceeds()

            # 入力（停止時のみ方向変更）
            if self.is_stop():
                if pyxel.btnp(pyxel.KEY_LEFT):
                    if self.allow.dst != "a":
                        self.ax, self.ay = -self.A, 0
                        self.allow = Allow("a")
                        self.proceeds()
                elif pyxel.btnp(pyxel.KEY_RIGHT):
                    if self.allow.dst != "d":
                        self.ax, self.ay = self.A, 0
                        self.allow = Allow("d")
                        self.proceeds()
                elif pyxel.btnp(pyxel.KEY_UP):
                    if self.allow.dst != "w":
                        self.ax, self.ay = 0, -self.A
                        self.allow = Allow("w")
                        self.proceeds()
                elif pyxel.btnp(pyxel.KEY_DOWN):
                    if self.allow.dst != "s":
                        self.ax, self.ay = 0, self.A
                        self.allow = Allow("s")
                        self.proceeds()

            self.switch_music()
            
            for b in self.blocks:
                self.move(b)
            
            self.allow.update()

            if self.is_stop():
                self.gameclear.start = self.judge()
                # 盤が全て埋まり、勝者がいなければ引き分け
                if not self.gameclear.start and self.is_full():
                    self.gameclear.start = True
                    self.gameclear.is_draw = True
                # 勝敗がつくか引き分けになったら音楽を止める
                if self.gameclear.start and self.play:
                    pyxel.stop()
                    self.play = False
                # print(self.result)
        else:
            keys = [pyxel.KEY_2,pyxel.KEY_3,pyxel.KEY_4,pyxel.KEY_5,pyxel.KEY_6,pyxel.KEY_7]
            pyxel.mouse(False)
            for k in keys:
                if pyxel.btnp(k):
                    self.start(keys.index(k)+2)

        self.gameclear.update()

    def draw(self):
        pyxel.cls(0)
        for b in self.blocks:
            b.draw()
        pyxel.bltm(0,0,1,0,0,self.w+1,self.h+1,0)
        self.allow.draw()
        pyxel.text(11,pyxel.height-15,f"P:{self.turn+1}  G:{self.allow.dst}",7)
        self.gameclear.draw()


App()