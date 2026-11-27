import pygame
import sys 
import time
import random 
import os 
import math
import array

pygame.init()
clock = pygame.time.Clock()
running = True 
dt = 0
font_lore = pygame.font.SysFont("consolas", 17)
font_ui = pygame.font.SysFont("consolas", 20, bold = True)
font_title = pygame.font.SysFont("consolas", 22, bold = True)
pygame.mixer.init(frequency = 22050, size = -16, channels = 1)
HAS_BLACK_BG = True
SPRITE_SIZE = (64, 64)
WIDTH, HEIGHT = 960, 540
screen = pygame.display.set_mode((WIDTH, HEIGHT))

#colors :3
INK_BLACK = (12, 12, 14)
CHARCOAL = (28, 28, 32)
ASH_GRAY = (72, 72, 78)
CONCRETE = (135, 135, 142)
BONE_WHITE = (238, 238, 242)

def make_tone(freq_start, freq_end, duration, volume = 0.15):
    sample_rate = 22050
    n_samples = int(sample_rate * duration)
    buf = array.array("h")
    for i in range(n_samples):
        t = i / n_samples
        freq = freq_start * (1 - t) + freq_end * t
        env = math.sin(math.pi * t)
        val = int(32767 * volume * env * math.sin(2 * math.pi * freq * (i / sample_rate)))
        buf.append(val)
    return pygame.mixer.Sound(buffer = buf)

SFX_JUMP = make_tone(240, 520, 0.14, 0.12)
SFX_DASH = make_tone(600, 180, 0.18, 0.18)
SFX_MEOW = make_tone(520, 760, 0.25, 0.16)
SFX_LORE = make_tone(440, 880, 0.30, 0.12)

def load_cat_sprites(size = (44, 34)):
    sprite_files = {
        "idle": ["assets/cat1_still.png", "assets/cat1_still2.png"],
        "run": [
            "assets/cat1_walk_standing.png",
            "assets/cat1_stride2.png",
            "assets/cat1_stride.png",
            "assets/cat1_falling.png",
        ],
        "jump": ["assets/cat1_jump.png"],
        "wall": ["assets/cat1_attack_prep.png"],
        "dash": ["assets/cat_walk_walking.png"],
    }
    loaded = {}
    for state, paths in sprite_files.items():
        frames = []
        for path in paths:
            if os.path.exists(path):
                img = pygame.image.load(path).convert_alpha()
                if HAS_BLACK_BG:
                    img = img.convert()
                    img.set_colorkey((0, 0, 0))
                img = pygame.transform.scale(img, SPRITE_SIZE)
                frames.append(img)
        loaded[state] = frames
    return loaded

#player
class CatPlayer:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 38, 32)
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.speed = 5.2
        self.jump_power = -12.0
        self.gravity = 0.58

        self.on_ground = False
        self.jumps_left = 2
        self.on_wall = 0
        self.dash_timer = 0
        self.dash_cooldown = 0
        self.facing_right = True
        self.sprites = load_cat_sprites()

        self.sprites = load_cat_sprites()
        self.state = "idle"
        self.anim_index = 0.0

    def trigger_jump(self):
        if self.on_wall != 0 and not self.on_ground:
            self.vel_y = self.jump_power * 0.95
            self.vel_x = -self.on_wall * 7.5
            self.facing_right = self.vel_x > 0
            SFX_JUMP.play()
        elif self.jumps_left > 0:
            self.vel_y = self.jump_power
            self.on_ground = False
            self.jumps_left -= 1
            SFX_JUMP.play()
    def trigger_dash(self):
        if self.dash_cooldown <= 0 and self.dash_timer <= 0:
            self.dash_timer = 11
            self.dash_cooldown = 38
            if not self.on_ground:
                self.vel_y = 0
            SFX_DASH.play()
    def update(self, platforms):
        keys = pygame.key.get_pressed()
        if self.dash_cooldown > 0:
            self.dash_cooldown -= 1
        if self.dash_timer > 0:
            self.dash_timer -=1
            self.vel_x = 13.5 if self.facing_right else -13.5
        else:
            move_dir = 0
            if keys[pygame.K_a] or keys[pygame.K_LEFT]:
                move_dir -= 1
                self.facing_right = False
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                move_dir +=1
                self.facing_right = True
            self.vel_x = self.vel_x * 0.75 + (move_dir * self.speed) * 0.25
            if abs(self.vel_x) < 0.2:
                self.vel_x = 0

        self.rect.x += int(self.vel_x)
        if self.rect.left < 0:
            self.rect.left = 0

        self.on_wall = 0
        for plat in platforms:
            if self.rect.colliderect(plat):
                if self.vel_x > 0:
                    self.rect.right = plat.left
                    self.on_wall = 1
                elif self.vel_x < 0:
                    self.rect.left = plat.right
                    self.on_wall = -1

        if self.dash_timer == 0:
            max_fall = 2.6 if (self.on_wall != 0 and self.vel_y > 0) else 14.0
            self.vel_y = min(self.vel_y + self.gravity, max_fall)

        step_y = int(self.vel_y) if self.vel_y < 0 else max(1, int(self.vel_y))
        self.rect.y += step_y
        self.on_ground = False

        for plat in platforms:
            if self.rect.colliderect(plat):
                if self.vel_y > 0:
                    self.rect.bottom = plat.top
                    self.vel_y = 0
                    self.on_ground = True
                    self.jumps_left = 2
                elif self.vel_y < 0:
                    self.rect.top = plat.bottom
                    self.vel_y = 0

        if self.dash_timer > 0:
            self.state = "dash"
        elif self.on_wall != 0 and not self.on_ground:
            self.state = "wall"
        elif not self.on_ground:
            self.state = "jump"
        elif abs(self.vel_x) > 0.8:
            self.state = "run"
        else:
            self.state = "idle"
        self.anim_index += 0.18 if self.state == "run" else 0.025

    def draw(self, surf):
        frames = self.sprites.get(self.state, [])
        if frames:
            frame = frames[int(self.anim_index) % len(frames)]
            if not self.facing_right:
                frame = pygame.transform.flip(frame, True, False)
            draw_x = self.rect.centerx - frame.get_width() // 2
            draw_y = self.rect.bottom - frame.get_height() + 6
            y_nudge = 16 if self.state == "idle" else 8
            draw_y = self.rect.bottom - frame.get_height() + y_nudge
            surf.blit(frame, (draw_x, draw_y))
        else:
            pygame.draw.rect(surf, (235, 240, 245), self.rect, width = 2, border_radius = 6)

class LoreTerminal:
    def __init__(self, x, y, title, text):
        self.rect = pygame.Rect(x, y, 28, 36)
        self.title = title
        self.text = text
        self.read = False

    def draw(self, surf, player_near):
        glow = ASH_GRAY if self.read else BONE_WHITE
        pygame.draw.rect(surf, (36, 42, 50), self.rect, border_radius = 3)
        pygame.draw.rect(surf, glow, (self.rect.x + 5, self.rect.y + 6, 18, 12))
        if player_near:
            prompt = font_ui.render("[E] Read Memory", True, (255, 255, 255))
            surf.blit(prompt, (self.rect.centerx - prompt.get_width() // 2, self.rect.y - 26))

LEVELS = [
    {
        "name": "Chapter I: Overgrown SubWay",
        "sky_top": (14, 14, 16),
        "sky_bot": (48, 48, 54),
        "platforms": [
            pygame.Rect(0, HEIGHT - 40, WIDTH, 40),
            pygame.Rect(150, 390, 190, 24),
            pygame.Rect(420, 300, 180, 24),
            pygame.Rect(680, 210, 200, 24),
        ],
        "terminals": [
            LoreTerminal(
                210, 354,
                "LOG #01: The Silent Platform",
                "Year 2043: The last commuter train never arrived. Ivy now drapes accross the turnstiles, and only stray cats walk upon the once busy, mossy tracks.",
            ),
            LoreTerminal(
                760, 174,
                "LOG #02: Collar Tag #404",
                "An engraved metal tag lies beside an empty food bown: 'Stay safe, little shadow. Keey warm until the sun comes back.' ",
            ),
        ],
    },
    {
        "name": "Chapter II: Sunken Archives",
        "sky_top": (10, 10, 12),
        "sky_bot": (38, 38, 44),
        "platforms": [
            pygame.Rect(0, HEIGHT - 40, 320, 40),
            pygame.Rect(480, HEIGHT - 40, 480, 40),
            pygame.Rect(270, 370, 40, 130),
            pygame.Rect(380, 280, 180, 24),
            pygame.Rect(660, 190, 220, 24),
        ],
        "terminals": [
            LoreTerminal (
                430, 244,
                "LOG #03: The Great Silence",
                "Automated Archive Note: 'When the sky turned to ash, humanity built the Ark Towers, Only those who walked on four paws stayed behind to inherit the quiet.' ",
            ),
            LoreTerminal(
                740, 154,
                "LOG #04: Paper & Dust",
                "Humanity tried to digitize every book before the Great Exodus, leaving millions os physical pages behind for the wind to turn.",
            )
        ],
    },
    {
        "name": "Chapter III : Orbial Launch Pad",
        "sky_top": (18, 18, 22),
        "sky_bot": (68, 68, 76),
        "platforms": [
            pygame.Rect(0, HEIGHT - 40, 240, 40),
            pygame.Rect(340, 400, 140, 24),
            pygame.Rect(580, 310, 36, 170),
            pygame.Rect(710, 220, 250, 24),
        ],
        "terminals": [
            LoreTerminal(
                396, 396,
                "LOG #05: Ignition Coutdown",
                "Flight Recorder: ' T-Minus 10 seconds. The launchpad gates were left unlocked so the city strays could roam free of the glass domes.' ",
            ),
            LoreTerminal(
                820, 184,
                "LOG #06: Starward Ark",
                "Final Transmission: `Colony Ark Aethelgard has cleared the atmosphere. Earth belongs to the quiet paws and wild forests now.`",
            )
        ],
    },
]

bg_buildings = [
    (x, random.randint(140, 340), random.randint(50, 95))
    for x in range(0, WIDTH + 100, 75)
]

current_level_idx = 0
cat = CatPlayer(60, HEIGHT - 100)
active_lore = None
game_won = False

#main loopty loop
while running:
    level = LEVELS[current_level_idx]
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if game_won and event.key == pygame.K_r:
                current_level_idx = 0
                cat = CatPlayer(60, HEIGHT - 100)
                for lvl in LEVELS:
                    for t in lvl["terminals"]:
                        t.read = False
                game_won = False 
            elif not active_lore and not game_won:
                if event.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
                    cat.trigger_jump()
                elif event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                    cat.trigger_dash()
                elif event.key == pygame.K_m:
                    SFX_MEOW.play()
            if event.key == pygame.K_e and not game_won:
                if active_lore:
                    active_lore = None
                else:
                    for term in level["terminals"]:
                        if cat.rect.colliderect(term.rect.inflate(35, 25)):
                            active_lore = term
                            term.read = True 
                            SFX_LORE.play()
                            break
    for y in range(HEIGHT):
        t = y / HEIGHT
        color = tuple(int(level["sky_top"][i] * (1 - t) + level["sky_bot"][i] * t)for i in range(3))
        pygame.draw.line(screen, color, (0, y), (WIDTH, y))
    for bx, bh, bw in bg_buildings:
        parallax_x = (bx - cat.rect.x * 0.12) % (WIDTH + 80) - 40
        pygame.draw.rect(screen, (20, 26, 36), (parallax_x, HEIGHT - bh, bw, bh))
    for plat in level["platforms"]:
        pygame.draw.rect(screen, CHARCOAL, plat, border_radius = 2)
        pygame.draw.rect(screen, BONE_WHITE, (plat.x, plat.y, plat.width, 4), border_radius = 2)
        pygame.draw.rect(screen, ASH_GRAY, plat, width = 1, border_radius = 2)
    for term in level["terminals"]:
        term.draw(screen, cat.rect.colliderect(term.rect.inflate(35, 25)))
    if not active_lore and not game_won:
        cat.update(level["platforms"])
    if cat.rect.left > WIDTH:
        if current_level_idx < len(LEVELS) - 1:
            current_level_idx += 1
            cat.rect.x = 20
        else:
            game_won = True

    if cat.rect.top > HEIGHT:
        cat.rect.topleft = (50, HEIGHT - 120)
        cat.vel_y = 0

    cat.draw(screen)

    total_logs = sum(len(lvl["terminals"]) for lvl in LEVELS)
    read_logs = sum(sum(1 for t in lvl["terminals"] if t.read) for lvl in LEVELS)
    hud_top = font_title.render(f"{level['name']} | Logs: {read_logs}/{total_logs}", True, (220, 240, 235))
    hud_controls = font_ui.render("Move: A/D | Double/Wall Jump: Space | Dash : Shift | Meow: M | Read: E", True, (170, 195, 200))
    screen.blit(hud_top, (16, 12))
    screen.blit(hud_controls, (16, 40))

    if active_lore:
        box = pygame.Rect(110, HEIGHT - 155, WIDTH - 220, 125)
        pygame.draw.rect(screen, (14, 18, 26), box, border_radius = 8)
        pygame.draw.rect(screen, (90, 220, 255), box, width = 2, border_radius = 8)
        screen.blit(font_lore.render(active_lore.title, True, (90, 220, 255)), (box.x + 18, box.y +14))
            
        words = active_lore.text.split(" ")
        line, line_y = "", box.y + 46
        for word in words:
            test = line + word + " "
            if font_ui.size(test)[0] < box.width - 36:
                line = test
            else:
                screen.blit(font_ui.render(line, True, (235, 240, 245)), (box.x + 18, line_y ))
                line = word + " "
                line_y += 22
        screen.blit(font_ui.render(line, True, (235, 240, 245)), (box.x + 18, line_y))
    if game_won:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 14, 22, 205))
        screen.blit(overlay, (0,0))
        end_title = font_title.render("Whiskers & Ruins - JOURNEY COMPLETE", True, (110, 245, 210))
        end_sub = font_ui.render(f"Humanity Memories Recovered: {read_logs}/{total_logs} | Press [R] to Play Again", True, (230, 240, 245))
        screen.blit(end_title, (WIDTH // 2 - end_title.get_width() // 2, HEIGHT // 2 - 30))
        screen.blit(end_sub, (WIDTH // 2 - end_sub.get_width() // 2, HEIGHT // 2 + 12 ))

    pygame.display.flip()
    clock.tick(60)
pygame.quit()