"""載入遊戲使用的圖片、音效與字型。"""

from pathlib import Path
import pygame


BASE_DIR = Path(__file__).parent
BLACK = (0, 0, 0)


def load_images():
    """載入圖片並整理成容易使用的資料結構。"""
    images = {}

    # 圖片載入後立即設定透明，主程式只需要負責使用圖片
    images["background"] = pygame.image.load(
        BASE_DIR / "assets" / "img" / "background.png"
    ).convert()
    images["player"] = pygame.image.load(
        BASE_DIR / "assets" / "img" / "player.png"
    ).convert()
    images["player"].set_colorkey(BLACK)
    images["player_game"] = pygame.transform.scale(
        images["player"], (50, 38)
    )
    images["player_game"].set_colorkey(BLACK)
    images["player_mini"] = pygame.transform.scale(
        images["player"], (25, 19)
    )
    images["player_mini"].set_colorkey(BLACK)
    images["bullet"] = pygame.image.load(
        BASE_DIR / "assets" / "img" / "bullet.png"
    ).convert()
    images["bullet"].set_colorkey(BLACK)

    images["rocks"] = []
    for i in range(7):
        image = pygame.image.load(
            BASE_DIR / "assets" / "img" / f"rock{i}.png"
        ).convert()
        image.set_colorkey(BLACK)
        images["rocks"].append(image)

    images["explosions"] = {
        "lg": [],
        "sm": [],
        "player": [],
    }
    for i in range(9):
        explosion = pygame.image.load(
            BASE_DIR / "assets" / "img" / f"expl{i}.png"
        ).convert()
        explosion.set_colorkey(BLACK)
        images["explosions"]["lg"].append(
            pygame.transform.scale(explosion, (75, 75))
        )
        images["explosions"]["sm"].append(
            pygame.transform.scale(explosion, (30, 30))
        )
        images["explosions"]["lg"][-1].set_colorkey(BLACK)
        images["explosions"]["sm"][-1].set_colorkey(BLACK)

        player_explosion = pygame.image.load(
            BASE_DIR / "assets" / "img" / f"player_expl{i}.png"
        ).convert()
        player_explosion.set_colorkey(BLACK)
        images["explosions"]["player"].append(player_explosion)

    images["powers"] = {
        "shield": pygame.image.load(
            BASE_DIR / "assets" / "img" / "shield.png"
        ).convert(),
        "gun": pygame.image.load(
            BASE_DIR / "assets" / "img" / "gun.png"
        ).convert(),
    }
    for image in images["powers"].values():
        image.set_colorkey(BLACK)

    return images


def load_sounds():
    """載入音效，背景音樂保留路徑供 mixer.music 使用。"""
    sounds = {
        "shoot": pygame.mixer.Sound(
            BASE_DIR / "assets" / "sound" / "shoot.wav"
        ),
        "gun": pygame.mixer.Sound(
            BASE_DIR / "assets" / "sound" / "pow1.wav"
        ),
        "shield": pygame.mixer.Sound(
            BASE_DIR / "assets" / "sound" / "pow0.wav"
        ),
        "die": pygame.mixer.Sound(
            BASE_DIR / "assets" / "sound" / "rumble.ogg"
        ),
        "explosions": [
            pygame.mixer.Sound(
                BASE_DIR / "assets" / "sound" / "expl0.wav"
            ),
            pygame.mixer.Sound(
                BASE_DIR / "assets" / "sound" / "expl1.wav"
            ),
        ],
        "music": BASE_DIR / "assets" / "sound" / "background.ogg",
    }

    return sounds


def load_assets():
    """一次載入主程式需要的所有素材。"""
    return load_images(), load_sounds(), BASE_DIR / "assets" / "font.ttf"
