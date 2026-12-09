import random

import pygame

from assets import load_assets


# 遊戲設定：把容易調整的數值集中放在程式最上方
FPS = 60
WIDTH = 500
HEIGHT = 600

# RGB 色彩：依序代表紅、綠、藍，範圍都是 0～255
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)

# 使用 Pygame 前，必須先初始化顯示與音效模組
pygame.init()
pygame.mixer.init()

# 建立遊戲視窗；Clock 用來控制每秒執行的畫格數
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("太空生存戰")
clock = pygame.time.Clock()

# 圖片與音效載入邏輯放在 assets.py，讓主程式更容易閱讀
images, sounds, font_name = load_assets()

# 從 images 字典取出各類別會使用的圖片
background_img = images["background"]
player_img = images["player"]
player_mini_img = images["player_mini"]
bullet_img = images["bullet"]
rock_imgs = images["rocks"]
expl_anim = images["explosions"]
power_imgs = images["powers"]

# 從 sounds 字典取出主程式會使用的音效
shoot_sound = sounds["shoot"]
gun_sound = sounds["gun"]
shield_sound = sounds["shield"]
die_sound = sounds["die"]
expl_sounds = sounds["explosions"]

pygame.display.set_icon(player_mini_img)

# 背景音樂與音效不同，只需交給 music 讀取並設定音量
pygame.mixer.music.load(sounds["music"])
pygame.mixer.music.set_volume(0.4)


# 第一組：可移動的遊戲物件
class Bullet(pygame.sprite.Sprite):
    """由玩家飛船發射，持續向上移動的子彈。"""

    def __init__(self, x, y):
        # 先建立 Sprite 的基本資料
        pygame.sprite.Sprite.__init__(self)
        self.image = bullet_img
        # 將圖片的黑色部分設為透明
        self.image.set_colorkey(BLACK)

        # rect 記錄圖片的位置與大小
        self.rect = self.image.get_rect()
        self.rect.centerx = x
        self.rect.bottom = y

        # y 座標越小越靠上，因此負數代表向上移動
        self.speedy = -10

    def update(self):
        # Sprite 群組每次 update() 都會呼叫這個方法
        self.rect.y += self.speedy

        # 子彈完全離開畫面後，從所有 Sprite 群組移除
        if self.rect.bottom < 0:
            self.kill()


class Rock(pygame.sprite.Sprite):
    """從畫面上方落下，並且會旋轉的隕石。"""

    def __init__(self):
        pygame.sprite.Sprite.__init__(self)

        # image_ori 保留未旋轉的原圖，避免旋轉後影像逐漸失真
        self.image_ori = random.choice(rock_imgs)
        self.image_ori.set_colorkey(BLACK)
        self.image = self.image_ori.copy()
        self.rect = self.image.get_rect()

        # radius 是圓形碰撞與分數計算使用的半徑
        self.radius = int(self.rect.width * 0.85 / 2)

        # 隕石先出現在畫面外，再以不同方向與速度落下
        self.rect.x = random.randrange(0, WIDTH - self.rect.width)
        self.rect.y = random.randrange(-180, -100)
        self.speedy = random.randrange(2, 5)
        self.speedx = random.randrange(-3, 3)

        # 使用目前累計角度控制旋轉
        self.total_degree = 0
        self.rot_degree = random.randrange(-3, 3)

    def rotate(self):
        # 角度維持在 0～359，避免數值持續增大
        self.total_degree += self.rot_degree
        self.total_degree = self.total_degree % 360
        self.image = pygame.transform.rotate(self.image_ori, self.total_degree)

        # 旋轉後圖片大小可能改變，重新設定 rect 並保持原中心點
        center = self.rect.center
        self.rect = self.image.get_rect()
        self.rect.center = center

    def update(self):
        self.rotate()
        self.rect.y += self.speedy
        self.rect.x += self.speedx

        # 隕石離開畫面後，移到上方並重新設定速度，重複利用物件
        if self.rect.top > HEIGHT or self.rect.left > WIDTH or self.rect.right < 0:
            self.rect.x = random.randrange(0, WIDTH - self.rect.width)
            self.rect.y = random.randrange(-100, -40)
            self.speedy = random.randrange(2, 10)
            self.speedx = random.randrange(-3, 3)


class Power(pygame.sprite.Sprite):
    """被子彈擊破隕石後，可能掉落的補血或雙槍道具。"""

    def __init__(self, center):
        pygame.sprite.Sprite.__init__(self)

        # type 同時決定道具圖片與被玩家吃到後的效果
        self.type = random.choice(["shield", "gun"])
        self.image = power_imgs[self.type]
        self.image.set_colorkey(BLACK)
        self.rect = self.image.get_rect()
        self.rect.center = center
        self.speedy = 3

    def update(self):
        self.rect.y += self.speedy
        if self.rect.top > HEIGHT:
            self.kill()


class Player(pygame.sprite.Sprite):
    """玩家控制的飛船，包含生命、移動與射擊狀態。"""

    def __init__(self, *groups):
        pygame.sprite.Sprite.__init__(self, *groups)
        self.image = pygame.transform.scale(player_img, (50, 38))
        self.image.set_colorkey(BLACK)
        self.rect = self.image.get_rect()

        # 玩家使用圓形碰撞，可以避免飛船透明區域也被判定撞到
        self.radius = 20
        self.rect.centerx = WIDTH // 2
        self.rect.bottom = HEIGHT - 10

        # 移動與生命狀態
        self.speedx = 8
        self.health = 100
        self.lives = 3

        # 玩家失去一命後，暫時隱藏飛船
        self.hidden = False
        self.hide_time = 0

        # gun=1 是單發，gun>=2 是雙發
        self.gun = 1
        self.gun_time = 0

    def update(self):
        # 每次更新取得一次目前時間，交給需要計時的方法使用
        now = pygame.time.get_ticks()
        self.update_gun(now)
        self.update_visibility(now)
        self.update_position()

    def update_gun(self, now):
        # 雙槍效果在 5000 毫秒後逐漸退回單發
        if self.gun > 1 and now - self.gun_time > 5000:
            self.gun -= 1
            self.gun_time = now

    def update_visibility(self, now):
        # 失去一命後等待 1000 毫秒，再讓玩家重新出現
        if self.hidden and now - self.hide_time > 1000:
            self.hidden = False
            self.rect.centerx = WIDTH // 2
            self.rect.bottom = HEIGHT - 10

    def update_position(self):
        # get_pressed 適合持續按住方向鍵的移動控制
        key_pressed = pygame.key.get_pressed()
        if key_pressed[pygame.K_RIGHT]:
            self.rect.x += self.speedx
        if key_pressed[pygame.K_LEFT]:
            self.rect.x -= self.speedx

        # 限制飛船左右兩側不能離開視窗
        if self.rect.right > WIDTH:
            self.rect.right = WIDTH
        if self.rect.left < 0:
            self.rect.left = 0

    def shoot(self, all_sprites, bullets):
        # 飛船復活等待期間不允許射擊
        if self.hidden:
            return

        if self.gun == 1:
            # 單發子彈從飛船中央產生
            bullet = Bullet(self.rect.centerx, self.rect.top)
            all_sprites.add(bullet)
            bullets.add(bullet)
        else:
            # 雙發子彈分別從飛船左右兩側產生
            bullet1 = Bullet(self.rect.left, self.rect.centery)
            bullet2 = Bullet(self.rect.right, self.rect.centery)
            all_sprites.add(bullet1, bullet2)
            bullets.add(bullet1, bullet2)

        shoot_sound.play()

    def hide(self):
        self.hidden = True
        self.hide_time = pygame.time.get_ticks()

        # 將玩家暫時移到畫面外，而不是刪除玩家物件
        self.rect.center = (WIDTH // 2, HEIGHT + 500)

    def gunup(self):
        self.gun += 1
        self.gun_time = pygame.time.get_ticks()


# 第二組：動畫物件
class Explosion(pygame.sprite.Sprite):
    """依序播放圖片，最後將自己移除的爆炸動畫。"""

    def __init__(self, center, size):
        pygame.sprite.Sprite.__init__(self)

        # size 可以是 lg、sm 或 player
        self.size = size
        self.image = expl_anim[self.size][0]
        self.rect = self.image.get_rect()
        self.rect.center = center

        # frame 是目前播放到第幾張圖片
        self.frame = 0
        self.last_update = pygame.time.get_ticks()
        self.frame_rate = 50

    def update(self):
        now = pygame.time.get_ticks()

        # 每隔 50 毫秒切換一張圖片
        if now - self.last_update > self.frame_rate:
            self.last_update = now
            self.frame += 1

            # 所有圖片播放完畢後刪除爆炸動畫物件
            if self.frame == len(expl_anim[self.size]):
                self.kill()
            else:
                self.image = expl_anim[self.size][self.frame]
                center = self.rect.center
                self.rect = self.image.get_rect()
                self.rect.center = center


# 第三組：繪圖與建立物件的函式
def draw_text(surf, text, size, x, y):
    # Font 依字型檔建立，render 將文字轉換成可繪製的 Surface
    font = pygame.font.Font(font_name, size)
    text_surface = font.render(text, True, WHITE)

    # 使用 Rect 設定文字的中心位置與上方位置
    text_rect = text_surface.get_rect()
    text_rect.centerx = x
    text_rect.top = y
    surf.blit(text_surface, text_rect)


def draw_health(surf, hp, x, y):
    # 血量最低為 0，避免血條向左繪製到負長度
    hp = max(0, hp)
    bar_length = 100
    bar_height = 10

    # 根據目前血量計算綠色血條的實際寬度
    fill = (hp / 100) * bar_length
    outline_rect = pygame.Rect(x, y, bar_length, bar_height)
    fill_rect = pygame.Rect(x, y, fill, bar_height)
    pygame.draw.rect(surf, GREEN, fill_rect)
    pygame.draw.rect(surf, WHITE, outline_rect, 2)


def draw_lives(surf, lives, img, x, y):
    # 每一條生命使用一張小飛船圖片表示
    for i in range(lives):
        img_rect = img.get_rect()
        img_rect.x = x + 32 * i
        img_rect.y = y
        surf.blit(img, img_rect)


def new_rock(all_sprites, rocks):
    # 每顆隕石要同時加入整體群組與碰撞專用群組
    rock = Rock()
    all_sprites.add(rock)
    rocks.add(rock)


def draw_init():
    # 顯示開始畫面
    screen.blit(background_img, (0, 0))
    draw_text(screen, "太空生存戰!", 64, WIDTH / 2, HEIGHT / 4)
    draw_text(screen, "← →移動飛船 空白鍵發射子彈~", 22, WIDTH / 2, HEIGHT / 2)
    draw_text(screen, "按任意鍵開始遊戲!", 18, WIDTH / 2, HEIGHT * 3 / 4)
    pygame.display.update()

    while True:
        # 等待玩家按鍵，避免開始畫面消耗過多 CPU
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                # True 代表玩家關閉視窗
                return True
            if event.type == pygame.KEYDOWN:
                # False 代表開始遊戲
                return False


def start_new_game():
    # 建立四個群組：全部物件、隕石、子彈與寶物
    all_sprites = pygame.sprite.Group()
    rocks = pygame.sprite.Group()
    bullets = pygame.sprite.Group()
    powers = pygame.sprite.Group()

    player = Player()
    all_sprites.add(player)

    # 遊戲開始時先產生八顆隕石
    for _ in range(8):
        new_rock(all_sprites, rocks)

    # 回傳主程式需要保存的群組、玩家與初始分數
    return all_sprites, rocks, bullets, powers, player, 0


# 主程式：播放音樂、處理輸入、更新、碰撞、繪圖
def main():
    # -1 代表背景音樂不限次數地重複播放
    pygame.mixer.music.play(-1)

    # show_init 控制是否顯示開始畫面；running 控制主迴圈
    show_init = True
    running = True

    while running:
        # 重新開始前，先等待玩家按鍵並建立新的遊戲物件
        if show_init:
            if draw_init():
                break

            # 將 start_new_game() 回傳的六個資料分別存到變數
            game = start_new_game()
            all_sprites, rocks, bullets, powers, player, score = game
            show_init = False

        # 限制遊戲最多每秒執行 FPS 次迴圈
        clock.tick(FPS)

        # 1. 取得玩家輸入
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    player.shoot(all_sprites, bullets)

        # 2. 更新所有物件的位置與動畫
        # 所有繼承 Sprite 的類別都會執行自己的 update()
        all_sprites.update()

        # 3. 處理子彈與隕石碰撞
        # 兩個 True 代表碰撞後同時刪除隕石與子彈
        hits = pygame.sprite.groupcollide(rocks, bullets, True, True)
        for hit in hits:
            random.choice(expl_sounds).play()

            # 越大的隕石半徑越大，因此得到較高分數
            score += hit.radius
            all_sprites.add(Explosion(hit.rect.center, "lg"))

            # random.random() 回傳 0～1，這裡約有 10% 機率掉落道具
            if random.random() > 0.9:
                power = Power(hit.rect.center)
                all_sprites.add(power)
                powers.add(power)

            # 消除一顆隕石後，補上一顆新隕石
            new_rock(all_sprites, rocks)

        # 4. 處理玩家與隕石碰撞
        # collide_circle 使用 player.radius 和 rock.radius 判斷圓形碰撞
        hits = pygame.sprite.spritecollide(
            player, rocks, True, pygame.sprite.collide_circle
        )
        for hit in hits:
            new_rock(all_sprites, rocks)
            player.health -= hit.radius * 2
            all_sprites.add(Explosion(hit.rect.center, "sm"))

            # 血量歸零時，扣一條生命並播放玩家爆炸動畫
            if player.health <= 0:
                death_expl = Explosion(player.rect.center, "player")
                all_sprites.add(death_expl)
                die_sound.play()
                player.lives -= 1
                player.health = 100
                player.hide()

        # 5. 處理玩家與寶物碰撞
        hits = pygame.sprite.spritecollide(player, powers, True)
        for hit in hits:
            if hit.type == "shield":
                # 補血道具最多只能回復到 100
                player.health += 20
                player.health = min(player.health, 100)
                shield_sound.play()
            elif hit.type == "gun":
                # 強化道具會增加玩家的 gun 數值
                player.gunup()
                gun_sound.play()

        # 6. 判斷遊戲是否結束
        # 爆炸動畫播放完，才回到開始畫面
        if player.lives == 0 and not death_expl.alive():
            show_init = True

        # 7. 繪製畫面
        # 每次繪圖都重新覆蓋整個視窗，避免留下前一畫格的影像
        screen.fill(BLACK)
        screen.blit(background_img, (0, 0))

        # 先畫遊戲物件，再畫分數、血條與剩餘生命
        all_sprites.draw(screen)
        draw_text(screen, str(score), 18, WIDTH / 2, 10)
        draw_health(screen, player.health, 5, 15)
        draw_lives(screen, player.lives, player_mini_img, WIDTH - 100, 15)

        # 將本次繪製完成的畫面一次顯示到視窗
        pygame.display.update()

    # 離開主迴圈後，釋放 Pygame 使用的資源
    pygame.quit()


# 直接執行本檔案時才啟動遊戲；被其他檔案 import 時不會執行
if __name__ == "__main__":
    main()