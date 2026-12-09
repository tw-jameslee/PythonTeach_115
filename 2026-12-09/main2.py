"""
太空生存戰第 2 版。
"""

import random
import pygame
from assets import load_assets


# =========================
# 一、遊戲常數
# =========================
# 常數集中在檔案上方，調整遊戲設定時不必搜尋整份程式。
# Python 慣例使用大寫英文與底線來命名常數。
FPS = 60
WIDTH = 500
HEIGHT = 600

# 玩家設定：每個數值都有名稱，避免直接把數字散落在類別中
PLAYER_SPEED_X = 8
PLAYER_RADIUS = 20
PLAYER_MAX_HEALTH = 100
PLAYER_LIVES = 3

# Pygame 的 get_ticks() 單位是毫秒，所以 1000 代表 1 秒
PLAYER_RESPAWN_TIME = 1000
PLAYER_BOTTOM_MARGIN = 10

# 子彈、隕石與道具設定
# 向上的 y 速度是負數，因為視窗座標越往下越大
BULLET_SPEED_Y = -10
SHOOT_INTERVAL = 180
INITIAL_ROCK_COUNT = 8

# 隕石的碰撞圓稍小於圖片寬度，碰撞感覺會比較接近圖片實際邊緣
ROCK_COLLISION_RADIUS_SCALE = 0.85
POWER_SPEED_Y = 3

# 機率值使用 0.0～1.0，因此 0.1 代表 10%
POWER_DROP_RATE = 0.1
SHIELD_RECOVERY = 20
DOUBLE_GUN_DURATION = 5000

# 爆炸動畫每隔 50 毫秒換一張圖片，也就是每秒約切換 20 張
EXPLOSION_FRAME_DURATION = 50

# 畫面與血條設定
HEALTH_BAR_LENGTH = 100
HEALTH_BAR_HEIGHT = 10
LIVES_IMAGE_SPACING = 32

# mixer 的音量通常使用 0.0～1.0
MUSIC_VOLUME = 0.4

# RGB 色彩：三個數字依序代表紅、綠、藍
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)


# =========================
# 二、初始化與素材
# =========================
# 必須先初始化 Pygame，之後才能建立視窗、載入圖片與播放聲音
pygame.init()
pygame.mixer.init()

# 建立 500×600 的遊戲視窗
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("太空生存戰 v2")

# Clock 會限制遊戲迴圈的速度，使動畫不會只依電腦效能執行
clock = pygame.time.Clock()

# assets.py 負責開檔與讀取素材；main2.py 只負責使用素材
images, sounds, font_name = load_assets()

# 圖片分成背景、角色、移動物件與動畫等類別
background_image = images["background"]
player_game_image = images["player_game"]
player_mini_image = images["player_mini"]
bullet_image = images["bullet"]
rock_images = images["rocks"]
explosion_images = images["explosions"]
power_images = images["powers"]

shoot_sound = sounds["shoot"]
gun_sound = sounds["gun"]
shield_sound = sounds["shield"]
die_sound = sounds["die"]
explosion_sounds = sounds["explosions"]

# 小飛船圖片同時作為視窗圖示
pygame.display.set_icon(player_mini_image)

# 背景音樂由 pygame.mixer.music 管理，不需要建立多個 Sound 物件
pygame.mixer.music.load(sounds["music"])
pygame.mixer.music.set_volume(MUSIC_VOLUME)

# 常用字型只建立一次，避免每次繪圖都重新載入相同字型
# 字典推導式會建立類似 {18: Font物件, 22: Font物件, 64: Font物件} 的資料
fonts = {
    size: pygame.font.Font(font_name, size)
    for size in (18, 22, 64)
}


# =========================
# 三、遊戲物件類別
# =========================
# 所有可繪製與更新的物件都繼承 pygame.sprite.Sprite。
# 因此 Sprite 群組可以統一呼叫 update() 與 draw()。
class Bullet(pygame.sprite.Sprite):
    """由玩家飛船發射，持續向上移動的子彈。"""

    def __init__(self, center_x, bottom_y):
        """在指定座標建立一顆子彈。

        center_x 是子彈的水平中心，bottom_y 是子彈圖片的底部位置。
        """
        # 建立父類別 Sprite 需要的基本資料
        super().__init__()
        self.image = bullet_image

        # Rect 同時保存位置、大小，方便移動與碰撞判斷
        self.rect = self.image.get_rect()
        self.rect.centerx = center_x
        self.rect.bottom = bottom_y
        self.speed_y = BULLET_SPEED_Y

    def update(self):
        """讓子彈向上移動，完全離開畫面後移除。"""
        # 每一個畫格都改變 y 座標，產生向上飛行的效果
        self.rect.y += self.speed_y

        # 子彈完全離開畫面後，使用 kill() 從所有群組中移除
        if self.rect.bottom < 0:
            self.kill()


class Rock(pygame.sprite.Sprite):
    """從畫面上方落下並旋轉的隕石。"""

    def __init__(self):
        """建立一顆隨機外觀、位置與移動速度的隕石。"""
        super().__init__()

        # 保留 original_image，之後每次旋轉都使用未變形的圖片
        self.original_image = random.choice(rock_images)
        self.image = self.original_image.copy()
        self.rect = self.image.get_rect()
        self.radius = int(
            self.rect.width * ROCK_COLLISION_RADIUS_SCALE / 2
        )
        self.total_degree = 0
        self.rotation_speed = 0
        self.speed_x = 0
        self.speed_y = 0
        self.reset_position()

    def reset_position(self):
        """把隕石移到畫面上方，並重新設定移動與旋轉速度。"""
        # 將隕石放在視窗上方外面，製造從遠方飛入的感覺
        self.rect.x = random.randrange(0, WIDTH - self.rect.width)
        self.rect.y = random.randrange(-180, -100)

        # 每次重生時速度都可能不同，讓遊戲畫面較有變化
        self.speed_y = random.randrange(2, 5)
        self.speed_x = random.randrange(-3, 3)
        self.rotation_speed = random.randrange(-3, 3)

    def rotate(self):
        """依目前角度旋轉圖片，並保持隕石中心位置不變。"""
        # % 360 讓角度一直保持在 0～359
        self.total_degree = (
            self.total_degree + self.rotation_speed
        ) % 360

        # 旋轉原始圖片，而不是旋轉已經旋轉過的圖片
        self.image = pygame.transform.rotate(
            self.original_image, self.total_degree
        )

        # 旋轉可能改變圖片大小，因此需要重新建立 Rect
        # 記住原中心點，避免旋轉時物件位置跳動
        center = self.rect.center
        self.rect = self.image.get_rect()
        self.rect.center = center

    def update(self):
        """旋轉並移動隕石；離開畫面時重新放回上方。"""
        self.rotate()

        # 同時改變 x、y 座標，讓隕石斜向移動
        self.rect.x += self.speed_x
        self.rect.y += self.speed_y

        # 隕石離開底部或左右邊界後，重新移到畫面上方
        if (
            self.rect.top > HEIGHT
            or self.rect.left > WIDTH
            or self.rect.right < 0
        ):
            self.reset_position()


class Power(pygame.sprite.Sprite):
    """玩家吃到後可以補血或取得雙槍效果的道具。"""

    def __init__(self, center):
        """在指定位置建立隨機種類的道具。"""
        super().__init__()

        # power_type 既決定外觀，也決定玩家取得後的效果
        self.power_type = random.choice(["shield", "gun"])
        self.image = power_images[self.power_type]
        self.rect = self.image.get_rect()
        self.rect.center = center
        self.speed_y = POWER_SPEED_Y

    def update(self):
        """讓道具向下移動，離開畫面後移除。"""
        # 道具持續向下移動，讓玩家有機會碰到
        self.rect.y += self.speed_y

        # 未被玩家取得的道具離開畫面後即可刪除
        if self.rect.top > HEIGHT:
            self.kill()


class Player(pygame.sprite.Sprite):
    """玩家控制的飛船。"""

    def __init__(self, *groups):
        """建立玩家飛船，並設定生命、血量與武器初始狀態。"""
        # *groups 可讓建立物件時順便加入多個 Sprite 群組
        super().__init__(*groups)
        self.image = player_game_image
        self.rect = self.image.get_rect()
        self.radius = PLAYER_RADIUS
        self.reset_position()

        self.speed_x = PLAYER_SPEED_X
        self.health = PLAYER_MAX_HEALTH
        self.lives = PLAYER_LIVES

        # hidden 記錄飛船是否正在復活等待中
        self.hidden = False
        self.hide_time = 0

        # 1 代表單槍，2 代表雙槍；效果時間到後會恢復為 1
        self.gun_level = 1
        self.gun_time = 0
        # 負值可讓玩家建立後馬上進行第一次射擊
        self.last_shot_time = -SHOOT_INTERVAL

    def reset_position(self):
        """把玩家飛船放回視窗中央下方的初始位置。"""
        # 水平置中，並固定在視窗底部稍微上方
        self.rect.centerx = WIDTH // 2
        self.rect.bottom = HEIGHT - PLAYER_BOTTOM_MARGIN

    def update(self):
        """每一畫格更新武器效果、復活狀態與飛船位置。"""
        # 只取得一次目前時間，再傳給需要時間判斷的方法
        now = pygame.time.get_ticks()
        self.update_gun(now)
        self.update_visibility(now)
        self.update_position()

    def update_gun(self, now):
        """雙槍時間結束後，將武器恢復成單槍。

        now 是 pygame.get_ticks() 取得的目前時間，單位為毫秒。
        """
        # 雙槍效果不能永久持續，時間到時恢復單槍
        if (
            self.gun_level == 2
            and now - self.gun_time >= DOUBLE_GUN_DURATION
        ):
            self.gun_level = 1

    def update_visibility(self, now):
        """等待復活時間結束後，讓隱藏的玩家重新出現。"""
        # 失去一命後等待一秒，避免重新出現時立刻再次碰撞
        if (
            self.hidden
            and now - self.hide_time >= PLAYER_RESPAWN_TIME
        ):
            self.hidden = False
            self.reset_position()

    def update_position(self):
        """讀取左右方向鍵並移動飛船，同時限制視窗邊界。"""
        # get_pressed() 適合偵測「持續按住」的按鍵
        pressed_keys = pygame.key.get_pressed()
        if pressed_keys[pygame.K_RIGHT]:
            self.rect.x += self.speed_x
        if pressed_keys[pygame.K_LEFT]:
            self.rect.x -= self.speed_x

        # 以 min 與 max 同時限制飛船左右邊界
        self.rect.right = min(self.rect.right, WIDTH)
        self.rect.left = max(self.rect.left, 0)

    def shoot(self, all_sprites, bullets):
        """依目前武器等級射出一發或兩發子彈。

        all_sprites 用來顯示與更新子彈，bullets 用來判斷子彈碰撞。
        """
        # 飛船隱藏時不能射擊
        if self.hidden:
            return

        # 射擊冷卻：限制每次射擊之間至少相隔 SHOOT_INTERVAL 毫秒
        now = pygame.time.get_ticks()
        if now - self.last_shot_time < SHOOT_INTERVAL:
            return
        self.last_shot_time = now

        # 使用 shots 清單統一處理一發或兩發子彈
        if self.gun_level == 1:
            shots = [Bullet(self.rect.centerx, self.rect.top)]
        else:
            shots = [
                Bullet(self.rect.left, self.rect.centery),
                Bullet(self.rect.right, self.rect.centery),
            ]

        # *shots 會把清單內的子彈逐一加入群組
        all_sprites.add(*shots)
        bullets.add(*shots)
        shoot_sound.play()

    def hide(self):
        """記錄復活時間，並把玩家暫時移到畫面外。"""
        self.hidden = True
        self.hide_time = pygame.time.get_ticks()

        # 將玩家移到視窗外，而不是刪除玩家物件，待會才能重新使用
        self.rect.center = (WIDTH // 2, HEIGHT + 500)

    def upgrade_gun(self):
        """啟用雙槍效果，並重新計算效果持續時間。"""
        # 雙槍道具不會無限升級，重複吃到只會重新計算效果時間
        self.gun_level = 2
        self.gun_time = pygame.time.get_ticks()


class Explosion(pygame.sprite.Sprite):
    """依序播放爆炸圖片，播放完成後自動移除。"""

    def __init__(self, center, size):
        """在指定位置建立 lg、sm 或 player 尺寸的爆炸動畫。"""
        super().__init__()

        # size 是字典的鍵，可能為 lg、sm 或 player
        self.size = size
        self.image = explosion_images[self.size][0]
        self.rect = self.image.get_rect()
        self.rect.center = center

        # frame_index 記錄目前顯示第幾張動畫圖片
        self.frame_index = 0
        self.last_update = pygame.time.get_ticks()

    def update(self):
        """依時間切換爆炸圖片，最後一張播放後移除物件。"""
        now = pygame.time.get_ticks()

        # 尚未到達換圖時間時，提早結束這次 update()
        if now - self.last_update < EXPLOSION_FRAME_DURATION:
            return

        self.last_update = now
        self.frame_index += 1

        # 最後一張圖片播放完成後移除爆炸物件
        if self.frame_index == len(explosion_images[self.size]):
            self.kill()
            return

        # 切換圖片後重新建立 Rect，並保留原本的中心位置
        self.image = explosion_images[self.size][self.frame_index]
        center = self.rect.center
        self.rect = self.image.get_rect()
        self.rect.center = center


# =========================
# 四、繪圖與物件建立函式
# =========================
def draw_text(surface, text, size, center_x, top):
    """在指定位置繪製置中對齊的文字。"""
    # 直接取得先建立好的字型，避免每一畫格重複讀取字型檔
    text_surface = fonts[size].render(text, True, WHITE)

    # Rect 協助設定文字位置，這裡以水平中央與上方為基準
    text_rect = text_surface.get_rect()
    text_rect.centerx = center_x
    text_rect.top = top
    surface.blit(text_surface, text_rect)


def draw_health(surface, health, x, y):
    """依目前血量繪製玩家血條與外框。"""
    # max(0, health) 防止血量低於 0 時產生負的矩形寬度
    health = max(0, health)

    # 使用比例計算目前血量應占血條多少寬度
    filled_width = health / PLAYER_MAX_HEALTH * HEALTH_BAR_LENGTH
    outline_rect = pygame.Rect(
        x, y, HEALTH_BAR_LENGTH, HEALTH_BAR_HEIGHT
    )
    filled_rect = pygame.Rect(
        x, y, filled_width, HEALTH_BAR_HEIGHT
    )
    pygame.draw.rect(surface, GREEN, filled_rect)
    pygame.draw.rect(surface, WHITE, outline_rect, 2)


def draw_lives(surface, lives, image, x, y):
    """以小飛船圖示顯示玩家剩餘生命數。"""
    # 生命有幾條，就畫幾個小飛船圖示
    for index in range(lives):
        image_rect = image.get_rect()
        image_rect.x = x + LIVES_IMAGE_SPACING * index
        image_rect.y = y
        surface.blit(image, image_rect)


def create_rock(all_sprites, rocks):
    """建立一顆隕石並加入更新群組與碰撞群組。"""
    # 隕石同時屬於兩個群組：
    # all_sprites 用來更新與繪圖，rocks 用來碰撞判斷
    rock = Rock()
    all_sprites.add(rock)
    rocks.add(rock)


def draw_start_screen():
    """繪製開始畫面並等待玩家按鍵。

    回傳 False 代表玩家關閉視窗，True 代表玩家開始遊戲。
    """
    # 先畫背景，再把標題、操作說明與開始提示依序畫上去
    screen.blit(background_image, (0, 0))
    draw_text(screen, "太空生存戰!", 64, WIDTH / 2, HEIGHT / 4)
    draw_text(
        screen,
        "← →移動飛船 空白鍵發射子彈~",
        22,
        WIDTH / 2,
        HEIGHT / 2,
    )
    draw_text(
        screen,
        "按任意鍵開始遊戲!",
        18,
        WIDTH / 2,
        HEIGHT * 3 / 4,
    )
    pygame.display.update()

    # 進入等待畫面時，程式暫時停在這個 while 迴圈
    while True:
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                # False 代表玩家要關閉遊戲
                return False
            if event.type == pygame.KEYDOWN:
                # 任意鍵都可以開始遊戲
                return True


def start_new_game():
    """建立新一局需要的 Sprite 群組、玩家與隕石。"""
    # 分別保存不同用途的 Sprite 群組
    all_sprites = pygame.sprite.Group()
    rocks = pygame.sprite.Group()
    bullets = pygame.sprite.Group()
    powers = pygame.sprite.Group()

    player = Player()
    all_sprites.add(player)

    # 一開始就建立固定數量的隕石
    for _ in range(INITIAL_ROCK_COUNT):
        create_rock(all_sprites, rocks)

    return all_sprites, rocks, bullets, powers, player


# =========================
# 五、碰撞處理
# =========================
# 把三種碰撞拆成不同函式，讓 main() 保持簡短。
def handle_bullet_collisions(
    all_sprites, rocks, bullets, powers, score
):
    """處理子彈與隕石碰撞，並回傳更新後的分數。

    函式也會建立爆炸、隨機道具及補回被消除的隕石。
    """
    # 兩個 True 分別表示：碰撞後刪除隕石與子彈
    hits = pygame.sprite.groupcollide(rocks, bullets, True, True)

    # 字典 hits 的每個 key 是被子彈擊中的隕石
    for hit_rock in hits:
        random.choice(explosion_sounds).play()

        # 隕石越大，碰撞半徑越大，分數也越高
        score += hit_rock.radius
        all_sprites.add(Explosion(hit_rock.rect.center, "lg"))

        # random() 小於掉落率時，在隕石位置建立道具
        if random.random() < POWER_DROP_RATE:
            power = Power(hit_rock.rect.center)
            all_sprites.add(power)
            powers.add(power)

        create_rock(all_sprites, rocks)

    # 分數是不可變的整數，因此必須把新結果回傳給呼叫者
    return score


def handle_player_collisions(
    all_sprites, rocks, player, current_death_explosion
):
    """處理玩家與隕石碰撞，並回傳目前的玩家爆炸動畫。

    玩家血量歸零時會扣除一條生命；同一畫格只會扣一次。
    """
    # collide_circle 會使用 Sprite 的 radius 屬性判斷圓形碰撞
    hits = pygame.sprite.spritecollide(
        player, rocks, True, pygame.sprite.collide_circle
    )

    for hit_rock in hits:
        create_rock(all_sprites, rocks)

        # 同一畫格已經死亡後，後續隕石只需補回，不再重複扣命
        if player.hidden:
            continue

        player.health -= hit_rock.radius * 2
        all_sprites.add(Explosion(hit_rock.rect.center, "sm"))

        # 血量仍大於 0 時，只扣血，不扣生命
        if player.health > 0:
            continue

        # 同一次碰撞檢查最多只扣一條生命
        death_explosion = Explosion(player.rect.center, "player")
        all_sprites.add(death_explosion)
        die_sound.play()
        player.lives -= 1
        player.health = PLAYER_MAX_HEALTH
        player.hide()
        current_death_explosion = death_explosion

    # 將最後一次玩家爆炸動畫回傳，供主迴圈判斷動畫是否播放完成
    return current_death_explosion


def handle_power_collisions(player, powers):
    """處理玩家取得補血與雙槍道具的效果。"""
    # 玩家碰到道具後，該道具從群組中刪除
    hits = pygame.sprite.spritecollide(player, powers, True)
    for hit_power in hits:
        if hit_power.power_type == "shield":
            # 補血後使用 min()，確保血量不會超過上限
            player.health = min(
                player.health + SHIELD_RECOVERY,
                PLAYER_MAX_HEALTH,
            )
            shield_sound.play()
        elif hit_power.power_type == "gun":
            player.upgrade_gun()
            gun_sound.play()


# =========================
# 六、遊戲畫面繪製
# =========================
def draw_game(all_sprites, player, score):
    """依序繪製背景、遊戲物件、分數與玩家狀態。"""

    # 每一畫格都先清除舊畫面，避免上一畫格留下殘影
    screen.fill(BLACK)
    screen.blit(background_image, (0, 0))

    # Sprite 群組會呼叫每個物件的 draw 方式
    all_sprites.draw(screen)

    # 分數、血條與生命是介面資訊，最後疊加在畫面上
    draw_text(screen, str(score), 18, WIDTH / 2, 10)
    draw_health(screen, player.health, 5, 15)
    draw_lives(screen, player.lives, player_mini_image, WIDTH - 100, 15)

    # pygame 不會立即顯示每一步繪圖；全部完成後再更新一次
    pygame.display.update()


# =========================
# 七、主程式與遊戲迴圈
# =========================
def main():
    """啟動並管理太空生存戰的主遊戲迴圈。"""
    # -1 表示背景音樂持續重複播放
    pygame.mixer.music.play(-1)
    running = True
    show_start_screen = True

    while running:
        # 每局開始前先顯示開始畫面，並重新建立所有遊戲物件
        if show_start_screen:
            if not draw_start_screen():
                break

            game = start_new_game()
            all_sprites, rocks, bullets, powers, player = game
            score = 0
            death_explosion = None
            show_start_screen = False

        # 控制主迴圈每秒最多執行 FPS 次
        clock.tick(FPS)

        # 1. 取得玩家輸入
        # pygame.QUIT 等事件只需要在發生時處理一次
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # get_pressed() 可以偵測「按住不放」的按鍵
        # 因此玩家可以同時按住空白鍵與左右方向鍵
        pressed_keys = pygame.key.get_pressed()
        if pressed_keys[pygame.K_SPACE]:
            player.shoot(all_sprites, bullets)

        # 2. 更新所有物件
        # Sprite 群組會依序呼叫 Bullet、Rock、Power、Player 的 update()
        all_sprites.update()

        # 3. 處理碰撞，並把細節交給各自專門的函式
        score = handle_bullet_collisions(
            all_sprites, rocks, bullets, powers, score
        )
        death_explosion = handle_player_collisions(
            all_sprites, rocks, player, death_explosion
        )
        handle_power_collisions(player, powers)

        # 4. 爆炸動畫結束後才回到開始畫面
        # 先確認 death_explosion 不是 None，才能安全呼叫 alive()
        game_over = player.lives == 0
        explosion_finished = (
            death_explosion is not None
            and not death_explosion.alive()
        )
        if game_over and explosion_finished:
            show_start_screen = True

        # 5. 繪製畫面
        # 先處理資料，再繪圖，這是常見遊戲迴圈順序
        draw_game(all_sprites, player, score)

    # 只會在離開主迴圈後執行
    pygame.quit()


# 直接執行 main2.py 時才啟動 main()
# 被其他 Python 檔案 import 時，不會自動開始遊戲
if __name__ == "__main__":
    main()
