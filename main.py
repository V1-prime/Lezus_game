import pygame
from random import randint, choice
import os

# --- Paths ---
path_bg = 'dist/main/character_animation/SFOTH_bg.png'
path_obstacle = 'dist/main/character_animation/pillar.png'
path_loose_screen = 'dist/main/character_animation/loose_screen.png'

sound_path_jump = 'dist/main/sounds/parry-ultrakill.mp3'
sound_path_music = 'dist/main/sounds/war-without_reason.mp3'

items_folder_name = 'score_items'
path_items = [
    os.path.join(items_folder_name, f)
    for f in os.listdir(items_folder_name)
    if os.path.isfile(os.path.join(items_folder_name, f))
]

pygame.init()
pygame.mixer.init()

WINDOW_WIDTH, WINDOW_HEIGHT = 800, 700
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("Flappy-Lezus")

background_img = pygame.transform.scale(
    pygame.image.load(path_bg).convert(), (WINDOW_WIDTH, WINDOW_HEIGHT)
)
pillar_img = pygame.image.load(path_obstacle).convert_alpha()
loose_screen_img = pygame.transform.scale(
    pygame.image.load(path_loose_screen).convert_alpha(), (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)
)
path_character_frames = ['character_animation/Lezus_1.png', 'character_animation/Lezus_2.png']

player_frame1 = pygame.transform.smoothscale(pygame.image.load(path_character_frames[0]).convert_alpha(), (65, 75))
player_frame2 = pygame.transform.smoothscale(pygame.image.load(path_character_frames[1]).convert_alpha(), (75, 50))
# frames = [pygame.transform.smoothscale(pygame.image.load(p).convert_alpha(), (65, 65))
#           for p in path_character_frames]

frames = [player_frame1, player_frame2]

current_frame = 0
frame_timer = 0
frame_interval = 200  # ms

player_rect = frames[0].get_rect(topleft=(100, WINDOW_HEIGHT // 2))
# player_img будет формироваться в основном цикле из frames[current_frame]
player_angle = 0
take_item = False

# --- Physics & game state ---
gravity = 0.6
jump_speed = 7
speed = 0
score = 0
count = 0
speed_obstacle = 5
gap_height = 180
obstacle_width = 80
min_top, max_top = 80, 420

obstacles = []
items = []
time_spawned = 2500
timer_obstacle = pygame.time.get_ticks()
timer_items = pygame.time.get_ticks()

font = pygame.font.SysFont('comicsans', 30)

jump_sound = pygame.mixer.Sound(sound_path_jump)
jump_sound.set_volume(0.3)
pygame.mixer.music.load(sound_path_music)
pygame.mixer.music.play(-1)
pygame.mixer.music.set_volume(0.05)

is_loose = False
runnable = True
clock = pygame.time.Clock()
rotate_timer = 0
time_rotate = 3000  # ms


# --- Game logic ---
def create_obstacle():
    top_h = randint(min_top, max_top)
    bottom_h = WINDOW_HEIGHT - top_h - gap_height
    top_rect = pygame.Rect(WINDOW_WIDTH, 0, obstacle_width, top_h)
    bottom_rect = pygame.Rect(WINDOW_WIDTH, WINDOW_HEIGHT - bottom_h, obstacle_width, bottom_h)
    obstacles.append({"top": top_rect, "bottom": bottom_rect, "scored": False})


def move_obstacles(step):
    for pair in obstacles:
        pair["top"].x -= step
        pair["bottom"].x -= step
    while obstacles and obstacles[0]["top"].right < 0:
        obstacles.pop(0)


def draw_obstacles():
    for pair in obstacles:
        screen.blit(pygame.transform.smoothscale(pillar_img, (pair["top"].width, pair["top"].height)), pair["top"])
        screen.blit(pygame.transform.smoothscale(pillar_img, (pair["bottom"].width, pair["bottom"].height)),
                    pair["bottom"])


def obstacle_collide(rect):
    for pair in obstacles:
        if rect.colliderect(pair["top"]) or rect.colliderect(pair["bottom"]):

            return True
    return False


def get_valid_position():
    if not obstacles:
        return 100, WINDOW_HEIGHT - 100
    pair = obstacles[-1]
    return pair['top'].x, pair['top'].bottom, pair['bottom'].top


def spawn_items():
    if not obstacles:
        return

    # Загружаем картинку и масштабируем
    img = pygame.image.load(choice(path_items)).convert_alpha()
    img = pygame.transform.smoothscale(img, (50, 50))

    x, y1, y2 = get_valid_position()
    y1 += 25  # половина высоты предмета,
    y2 -= 25
    found_rect = img.get_rect(midleft=(x, randint(y1, y2)))
    items.append((found_rect, img))


def move_items(step):
    for item in items:
        item[0].x -= step
    items[:] = [item for item in items if item[0].right > 0]


def draw_items():
    for item in items:
        screen.blit(item[1], item[0])


def check_collision():
    global score, take_item, rotate_timer
    # Проверяем предметы
    for item in items:
        if player_rect.colliderect(item[0]):
            rotate_timer = pygame.time.get_ticks()
            score += 5
            take_item = True
            items.remove(item)
            return False  # не проигрываем, подобрали предмет
    # Иначе — проверяем препятствия
    return obstacle_collide(player_rect)


def update_scoring():
    global score
    for pair in obstacles:
        # Если правая сторона столба уже слева от игрока — засчитать очко
        if not pair["scored"] and pair["top"].right < player_rect.left:
            pair["scored"] = True
            score += 1


def restart_game():
    global player_rect, speed, obstacles, items, score, is_loose, take_item
    global timer_obstacle, timer_items
    player_rect.y = WINDOW_HEIGHT // 2
    speed = 0
    obstacles.clear()
    items.clear()
    score = 0
    is_loose = False
    take_item = False
    # Сбросим таймеры чтобы не заспавнились сразу препятствия/предметы
    timer_obstacle = pygame.time.get_ticks()
    timer_items = pygame.time.get_ticks()
    pygame.mixer.music.unpause()


create_obstacle()

# --- Main loop ---
while runnable:

    dt = clock.tick(60)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            runnable = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                runnable = False
            elif event.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
                if not is_loose:
                    if frame_timer >= frame_interval:
                        current_frame = (current_frame + 1) % len(frames)
                        frame_timer = 0

                    speed =-jump_speed
                    is_jump = True

                    jump_sound.play()
            elif event.key == pygame.K_RETURN:
                if is_loose:
                    restart_game()

    if not is_loose:
        # анимация персонажа
        if speed >= -2:
            current_frame = 0
        # if score % 20 == 0:
        #     speed_obstacle += 0.5

        # гравитация
        speed += gravity
        player_rect.y += speed

        # коллизия со стенами
        if player_rect.bottom >= WINDOW_HEIGHT:
            player_rect.bottom = WINDOW_HEIGHT
            speed = -speed * 0.3

        if player_rect.top <= 0:
            player_rect.top = 0
            speed = 0

        # спавн препятствий / предметов
        current_time = pygame.time.get_ticks()
        if current_time - timer_obstacle > time_spawned:

            create_obstacle()
            timer_obstacle = current_time

            count += 1
            if count >= 5:
                count = 0
                spawn_items()

        # движение и логика
        move_obstacles(speed_obstacle)
        move_items(speed_obstacle)
        update_scoring()

        # проверка коллизий: если попали — is_loose = True
        if check_collision():
            is_loose = True
            pygame.mixer.music.pause()

    # --- Draw ---
    screen.blit(background_img, (0, 0))
    draw_obstacles()
    draw_items()

    # Рисуем персонажа.

    player_img = frames[current_frame]  # базовый кадр
    display_img = player_img
    frame_timer += dt

    if take_item:
        # Если только что подобрали предмет — показываем крутящийся спрайт в течение time_rotate миллисекунд
        elapsed = pygame.time.get_ticks() - rotate_timer
        frame_timer += dt
        if elapsed >= time_rotate:
            take_item = False
        else:
            angle = (elapsed // 5) % 360  # скорость вращения — можно варьировать
            display_img = pygame.transform.rotate(player_img, angle)

    # Чтобы вращение не сдвигало позицию, берем центр от player_rect
    display_rect = display_img.get_rect(center=player_rect.center)
    screen.blit(display_img, display_rect)

    ui_text = font.render(f"Score: {score}", True, (255, 255, 255))
    screen.blit(ui_text, (WINDOW_WIDTH // 2 - ui_text.get_width() // 2, 10))

    if is_loose:
        screen.blit(loose_screen_img, (WINDOW_WIDTH // 4, WINDOW_HEIGHT // 4))
        lose_text = font.render(f"You lost! Score: {score}", True, (255, 80, 80))
        tip_text = font.render("Press RETURN to restart", True, (255, 80, 80))
        screen.blit(lose_text, (WINDOW_WIDTH // 2 - lose_text.get_width() // 2, WINDOW_HEIGHT // 1.5 - 40))
        screen.blit(tip_text, (WINDOW_WIDTH // 2 - tip_text.get_width() // 2, WINDOW_HEIGHT // 2 + 10))

    pygame.display.flip()

pygame.quit()

# TODO
#       Something i want to add to my game
# ✔ i want to add the ability to be able to get point by jumping over/under/between the moving poles
# ✔ and also, "references" to things and trinkets connected to the character to collect and give additionally 5 points (the void star, comedy mask, tragedy mask, bible, cross, etc)
# ✔ an animation for my character in 2
# ✔ make my character spin when the 5+ points items on the screen
# ✔ make my character make parry sounds when he jumps
# ✔ add loose screen + freeze game
