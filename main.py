import os
import sys
import math
from array import array
import pygame as pg

# 実行するディレクトリを変更
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# pygameの初期化
pg.mixer.pre_init(22050, -16, 1, 512, allowedchanges=0)
pg.init()

# 画面サイズ
WIDTH = 800
HEIGHT = 700

# 画面の作成
screen = pg.display.set_mode((WIDTH, HEIGHT))
pg.display.set_caption("Rhythm Tile")

# フレームレートの設定
clock = pg.time.Clock()

# 色の設定
WHITE = (255, 255, 255)
BLACK = (15, 15, 25)
GRAY = (70, 70, 90)
BLUE = (80, 180, 255)
PINK = (255, 100, 180)
YELLOW = (255, 220, 80)

# レーンごとの色
colors = [BLUE, PINK, PINK, BLUE]

# キーボードの初期設定
keys = [pg.K_d, pg.K_f, pg.K_j, pg.K_k]

# レーンの設定
LANE_WIDTH = 120
START_X = 160
LINE_Y = 580

# 曲名、BPM、タイルの配置
songs = [
    ("Song 1", 100, [0, 1, 2, 3, 2, 1, 0, 2] * 4),
    ("Song 2", 140, [0, 2, 1, 3, 1, 2, 3, 0] * 4)
]


def draw_text(text, size, x, y, color=WHITE):
    """文字を画面に表示する"""
    font = pg.font.Font(None, size)
    image = font.render(text, True, color)
    rect = image.get_rect(center=(x, y))
    screen.blit(image, rect)


def draw_background():
    """背景を描画する"""
    screen.fill(BLACK)

    # 背景に縦線を描画
    for x in range(0, WIDTH, 50):
        pg.draw.line(screen, (25, 25, 40), (x, 0), (x, HEIGHT))

    # 背景に横線を描画
    for y in range(0, HEIGHT, 50):
        pg.draw.line(screen, (25, 25, 40), (0, y), (WIDTH, y))


def make_music(bpm, pattern):
    """練習用の音楽を作成する"""
    rate = 22050

    # 1拍分のデータ数を計算
    n = round(rate * 60 / bpm)

    # 最初の4拍はタイルが落下するための待ち時間
    data = array("h", [0]) * (4 * n)

    # レーンごとの音程
    frequencies = [262, 330, 392, 523]

    for lane in pattern:
        freq = frequencies[lane]

        # 音の波形を作成
        for i in range(n):
            wave = math.sin(2 * math.pi * freq * i / rate)
            volume = (1 - i / n) ** 3
            data.append(int(9000 * wave * volume))

    return pg.mixer.Sound(buffer=data)


class Tile:
    """落下するタイルを管理するクラス"""

    def __init__(self, lane, hit_time):
        # タイルが落下するレーン
        self.lane = lane

        # 判定ラインに到達する時間
        self.hit_time = hit_time

        # タイルの横位置
        self.x = START_X + lane * LANE_WIDTH

        # タイルの縦位置
        self.y = 0

    def update(self, elapsed, beat):
        """曲の拍に合わせてタイルを移動する"""
        remaining = self.hit_time - elapsed
        self.y = LINE_Y - remaining * LINE_Y / (beat * 4)

    def draw(self):
        """タイルを描画する"""
        if -30 <= self.y <= HEIGHT:
            pg.draw.rect(
                screen,
                colors[self.lane],
                (self.x + 5, int(self.y) - 15, 110, 30),
                border_radius=5
            )


class HP:
    """
    HPに関するクラス
    """
    def __init__(self):
        self.num = 100
        self.damage_flash_until = 0
        self.processed_judges = 0

    def damage(self, amount=0):
        """HPを減らし、0未満にならないようにする"""
        self.num = max(0, self.num - amount)
        if amount > 0:
            self.damage_flash_until = pg.time.get_ticks() + 180

    def heal(self, amount=0):
        """HPを回復し、100を超えないようにする"""
        self.num = min(100, self.num + amount)

    def apply_judge(self, judge):
        """判定結果に応じてHPを変化させる"""
        hp_changes = {
            "perfect": 3,
            "good": 1,
            "miss": -10,
        }
        change = hp_changes.get(judge, 0)
        if change >= 0:
            self.heal(change)
        else:
            self.damage(-change)

    def apply_judge_list(self, judge_list):
        """蓄積された判定リストの未処理分だけHPへ反映する"""
        if len(judge_list) < self.processed_judges:
            self.processed_judges = 0

        for judge in judge_list[self.processed_judges:]:
            self.apply_judge(judge)

        self.processed_judges = len(judge_list)

    def update(self, screen: pg.Surface):
        """画面右上にHPゲージを表示する"""
        if pg.time.get_ticks() < self.damage_flash_until:
            flash = pg.Surface((WIDTH, HEIGHT), pg.SRCALPHA)
            flash.fill((255, 0, 0, 55))
            screen.blit(flash, (0, 0))

        x = WIDTH - 150
        y = 25
        bar_width = 140
        pg.draw.rect(screen, GRAY, (x, y, bar_width, 20), 2)
        pg.draw.rect(
            screen,
            (255, 80, 80),
            (x + 2, y + 2, int((bar_width - 4) * self.num / 100), 16)
        )
        draw_text(f"HP {self.num}", 30, x + bar_width // 2, y + 38)

            
def draw_lanes():
    """4つのレーンを描画する"""

    for i in range(4):
        x = START_X + i * LANE_WIDTH

        # レーンの背景
        pg.draw.rect(
            screen, (30, 30, 45),
            (x, 0, LANE_WIDTH, HEIGHT)
        )

        # レーンの枠線
        pg.draw.rect(
            screen, GRAY,
            (x, 0, LANE_WIDTH, HEIGHT), 2
        )

        # キーが押されているときに色を変更
        if pg.key.get_pressed()[keys[i]]:
            pg.draw.rect(
                screen, colors[i],
                (x + 3, 600, 114, 90)
            )

        # 対応するキーを表示
        draw_text(
            pg.key.name(keys[i]).upper(),
            40, x + 60, 645
        )

    # 判定ライン
    pg.draw.line(
        screen, YELLOW,
        (START_X, LINE_Y),
        (START_X + 480, LINE_Y), 5
    )


def main():
    """ゲーム全体の処理"""

    # 最初はスタート画面
    scene = "start"

    # 選択中の曲
    song_index = 0

    # キー設定用の番号
    key_index = 0

    # タイルを管理するリスト
    tiles = []

    # 残機を管理するクラス
    hp = HP()

    # 音楽と時間の初期設定
    music = None
    start_time = 0
    beat = 0
    elapsed = 0
    hit_until = 0
    judge_HP = []

    while True:
        draw_background()

        # ゲーム開始からの経過時間
        if scene == "game":
            elapsed = pg.time.get_ticks() - start_time

        # イベント処理
        for event in pg.event.get():

            # ウィンドウを閉じる
            if event.type == pg.QUIT:
                pg.quit()
                sys.exit()

            if event.type == pg.KEYDOWN:

                # ESCキーでタイトルに戻る
                if event.key == pg.K_ESCAPE:
                    pg.mixer.stop()
                    scene = "start"
                    continue

                # スタート画面
                if scene == "start":

                    # Enterキーで曲選択
                    if event.key == pg.K_RETURN:
                        scene = "select"

                    # Sキーでキーボード設定
                    elif event.key == pg.K_s:
                        key_index = 0
                        new_keys = []
                        scene = "setting"

                # キーボード設定画面
                elif scene == "setting":

                    # 同じキーの重複を防ぐ
                    if event.key not in new_keys:
                        new_keys.append(event.key)
                        key_index += 1

                    # 4つのキーを設定したら戻る
                    if key_index == 4:
                        keys[:] = new_keys
                        scene = "start"

                # 曲選択画面
                elif scene == "select":

                    # 上下キーで曲を変更
                    if event.key == pg.K_UP:
                        song_index = (song_index - 1) % len(songs)

                    elif event.key == pg.K_DOWN:
                        song_index = (song_index + 1) % len(songs)

                    # Enterキーでゲーム開始
                    elif event.key == pg.K_RETURN:
                        name, bpm, pattern = songs[song_index]

                        # 1拍の時間をミリ秒で計算
                        beat = round(22050 * 60 / bpm) * 1000 / 22050

                        # タイルを作成
                        tiles = []

                        for i, lane in enumerate(pattern):
                            tiles.append(Tile(lane, (i + 4) * beat))

                        # 音楽の作成と再生
                        music = make_music(bpm, pattern)
                        music.play()

                        start_time = pg.time.get_ticks()
                        elapsed = 0
                        hit_until = 0
                        judge_HP.clear()
                        hp.num = 100
                        hp.damage_flash_until = 0
                        hp.processed_judges = 0
                        scene = "game"

                # ゲーム画面
                elif scene == "game":

                    if event.key in keys:
                        lane = keys.index(event.key)

                        # 押したレーンのタイルを確認
                        for tile in tiles:

                            # 判定ラインとの時間差を確認
                            if tile.lane == lane:
                                if abs(tile.hit_time - elapsed) <= 150:

                                    # 成功したタイルを削除
                                    tiles.remove(tile)
                                    hit_until = elapsed + 150

                                    # 判定クラスがjudge_HPへ判定結果を追加
                                    break

                # クリア画面
                elif scene == "clear":
                    if event.key == pg.K_RETURN:
                        scene = "start"

                elif scene == "gameover":
                    if event.key == pg.K_RETURN:
                        scene = "start"

        # スタート画面の描画
        if scene == "start":
            draw_text("RHYTHM TILE", 95, 400, 200, BLUE)
            draw_text("ENTER : START", 45, 400, 350)
            draw_text("S : KEY SETTING", 45, 400, 420)

            # 現在のキー設定
            key_text = "   ".join(
                pg.key.name(k).upper() for k in keys
            )
            draw_text(key_text, 40, 400, 550, PINK)

        # キーボード設定画面の描画
        elif scene == "setting":
            draw_text("KEY SETTING", 70, 400, 180, BLUE)
            draw_text(
                f"Press Key : Lane {key_index + 1}",
                45, 400, 330
            )
            draw_text("ESC : BACK", 35, 400, 550)

        # 曲選択画面の描画
        elif scene == "select":
            draw_text("SONG SELECT", 75, 400, 150, BLUE)

            for i, song in enumerate(songs):
                color = YELLOW if i == song_index else WHITE
                draw_text(
                    f"{song[0]}   BPM {song[1]}",
                    45, 400, 300 + i * 80, color
                )

            draw_text("UP / DOWN : SELECT", 35, 400, 520)
            draw_text("ENTER : PLAY", 35, 400, 570)
            draw_text("ESC : BACK", 35, 400, 620)

        # ゲーム画面の描画
        elif scene == "game":
            draw_lanes()
            hp.update(screen)

            # タイルの移動と描画
            for tile in tiles[:]:
                tile.update(elapsed, beat)
                tile.draw()

                # 判定時間を過ぎたタイルを削除
                if elapsed > tile.hit_time + 150:
                    tiles.remove(tile)
                    judge_HP.append("miss")

            # 入力成功時の表示
            if elapsed < hit_until:
                draw_text("HIT!", 50, 400, 480, YELLOW)

            # 曲名を表示
            draw_text(songs[song_index][0], 35, 80, 40)
            hp.apply_judge_list(judge_HP)
            if hp.num == 0:
                pg.mixer.stop()
                scene = "gameover"

            # 曲が終了したらクリア画面へ
            if scene == "game" and not tiles and not pg.mixer.get_busy():
                scene = "clear"

        # クリア画面の描画
        elif scene == "clear":
            draw_text("GAME CLEAR!", 90, 400, 270, YELLOW)
            draw_text("ENTER : TITLE", 45, 400, 420)

        # ゲームオーバー画面の描画
        elif scene == "gameover":
            draw_text("GAME OVER", 90, 400, 270, (255, 80, 80))
            draw_text("ENTER : TITLE", 45, 400, 420)

        # 画面の更新
        pg.display.update()

        # 60FPSに設定
        clock.tick(60)


if __name__ == "__main__":
    main()