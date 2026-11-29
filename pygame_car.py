import pygame
import random
import sys
import array
import math


def launch_midi_game():
    """Return True for MIDI win, 'replay' for a requested restart, or False to exit."""
    import midi_reading_nonblocking

    return midi_reading_nonblocking.main()

# 遊戲視窗設定
SCREEN_WIDTH = 400
SCREEN_HEIGHT = 600

# 顏色定義
GRAY = (50, 50, 50)
WHITE = (255, 255, 255)
RED = (200, 0, 0)
BLUE = (0, 0, 200)
YELLOW = (255, 255, 0)

# 遊戲時鐘與 FPS
FPS = 60


def create_boom_sound(duration_ms=220, volume=0.6, sample_rate=44100, channels=2):
    """Synthesize a short boom-like PCM sound for obstacle collision."""
    num_samples = int(sample_rate * (duration_ms / 1000.0))
    buf = array.array('h')
    for i in range(num_samples):
        t = i / sample_rate
        decay = math.exp(-5.5 * i / max(1, num_samples - 1))
        low_tone = math.sin(2.0 * math.pi * 60.0 * t)
        punch = math.sin(2.0 * math.pi * 120.0 * t)
        noise = random.uniform(-1.0, 1.0) * 0.5
        sample = int(volume * decay * 26000.0 * (0.55 * low_tone + 0.25 * punch + 0.2 * noise))
        sample = max(-32767, min(32767, sample))
        for _ in range(channels):
            buf.append(sample)
    return pygame.mixer.Sound(buffer=buf)


def create_win_sound(duration_ms=320, volume=0.55, sample_rate=44100, channels=2):
    """Synthesize a short ascending jingle for winning the car game."""
    num_samples = int(sample_rate * (duration_ms / 1000.0))
    buf = array.array('h')
    for i in range(num_samples):
        t = i / sample_rate
        progress = i / max(1, num_samples - 1)
        frequency = 440.0 + (220.0 * progress)
        env = math.exp(-3.2 * progress)
        tone = math.sin(2.0 * math.pi * frequency * t)
        harmonic = 0.35 * math.sin(2.0 * math.pi * frequency * 2.0 * t)
        sample = int(volume * env * 24000.0 * (tone + harmonic) / 1.35)
        sample = max(-32767, min(32767, sample))
        for _ in range(channels):
            buf.append(sample)
    return pygame.mixer.Sound(buffer=buf)


def create_avoid_sound(duration_ms=120, volume=0.35, sample_rate=44100, channels=2):
    """Synthesize a short rising chime for avoiding an obstacle."""
    num_samples = int(sample_rate * (duration_ms / 1000.0))
    buf = array.array('h')
    for i in range(num_samples):
        t = i / sample_rate
        progress = i / max(1, num_samples - 1)
        frequency = 660.0 + (220.0 * progress)
        env = math.exp(-6.0 * progress)
        sample = int(volume * env * 24000.0 * math.sin(2.0 * math.pi * frequency * t))
        sample = max(-32767, min(32767, sample))
        for _ in range(channels):
            buf.append(sample)
    return pygame.mixer.Sound(buffer=buf)


def create_move_sound(frequency, duration_ms=55, volume=0.12, sample_rate=44100, channels=2):
    """Synthesize a subtle short tone for left or right car movement."""
    num_samples = int(sample_rate * (duration_ms / 1000.0))
    buf = array.array('h')
    for i in range(num_samples):
        t = i / sample_rate
        env = math.exp(-5.0 * i / max(1, num_samples - 1))
        sample = int(volume * env * 22000.0 * math.sin(2.0 * math.pi * frequency * t))
        sample = max(-32767, min(32767, sample))
        for _ in range(channels):
            buf.append(sample)
    return pygame.mixer.Sound(buffer=buf)


def run_car_game(score, obstacle_speed, player_speed):
    """執行車遊戲；回傳 (是否撞車, 分數, 障礙物速度, 玩家速度)，供下一輪延續。"""
    # 初始化 Pygame（MIDI 遊戲結束時會 pygame.quit()，每次需重新初始化）
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("公路躲避障礙物遊戲")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("arial", 30)
    replay_button_rect = pygame.Rect(0, 0, 180, 42)
    replay_button_rect.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 55)
    boom_sound = None
    win_sound = None
    avoid_sound = None
    move_left_sound = None
    move_right_sound = None
    last_move_sound_time = 0
    if not pygame.mixer.get_init():
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        except pygame.error as error:
            print(f"Unable to initialize mixer for collision sound: {error}")
    mixer_info = pygame.mixer.get_init()
    if mixer_info:
        boom_sound = create_boom_sound(sample_rate=mixer_info[0], channels=mixer_info[2])
        win_sound = create_win_sound(sample_rate=mixer_info[0], channels=mixer_info[2])
        avoid_sound = create_avoid_sound(sample_rate=mixer_info[0], channels=mixer_info[2])
        move_left_sound = create_move_sound(330.0, sample_rate=mixer_info[0], channels=mixer_info[2])
        move_right_sound = create_move_sound(440.0, sample_rate=mixer_info[0], channels=mixer_info[2])

    # 主角車輛設定（速度延續上一輪）
    player_width = 40
    player_height = 60
    player_x = (SCREEN_WIDTH - player_width) // 2
    player_y = SCREEN_HEIGHT - player_height - 20

    # 障礙物設定（速度延續上一輪）
    obstacle_width = 50
    obstacle_height = 50
    obstacle_x = random.randint(50, SCREEN_WIDTH - 50 - obstacle_width)
    obstacle_y = -obstacle_height

    # 道路中心線動畫變數
    line_y = 0

    # 遊戲主迴圈
    running = True
    game_over = False
    start_midi_game_on_exit = False

    while running:
        # 1. 事件處理
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and game_over
                and replay_button_rect.collidepoint(event.pos)
            ):
                game_over = False
                score = 0
                obstacle_speed = 5
                player_speed = 5
                player_x = (SCREEN_WIDTH - player_width) // 2
                player_y = SCREEN_HEIGHT - player_height - 20
                obstacle_y = -obstacle_height
                obstacle_x = random.randint(50, SCREEN_WIDTH - 50 - obstacle_width)
                line_y = 0

        if not game_over:
            # 2. 玩家操控移動
            keys = pygame.key.get_pressed()
            moving_now = pygame.time.get_ticks()
            if keys[pygame.K_LEFT] and player_x > 40: # 限制左邊界（留出路肩）
                player_x -= player_speed
                if move_left_sound is not None and moving_now - last_move_sound_time >= 90:
                    move_left_sound.play()
                    last_move_sound_time = moving_now
            if keys[pygame.K_RIGHT] and player_x < SCREEN_WIDTH - 40 - player_width: # 限制右邊界
                player_x += player_speed
                if move_right_sound is not None and moving_now - last_move_sound_time >= 90:
                    move_right_sound.play()
                    last_move_sound_time = moving_now

            # 3. 更新障礙物與道路位置（向下移動）
            obstacle_y += obstacle_speed
            line_y += obstacle_speed
            if line_y >= 40:
                line_y = 0

            # 當障礙物移出螢幕底部，重置到頂部並加分
            if obstacle_y > SCREEN_HEIGHT:
                if avoid_sound is not None:
                    avoid_sound.play()
                obstacle_y = -obstacle_height
                obstacle_x = random.randint(50, SCREEN_WIDTH - 50 - obstacle_width)
                score += 1
                # 隨機小幅增加速度提升難度
                obstacle_speed += 1
                # log obstacle speed, player speed and score for debugging
                print(f"Obstacle speed: {obstacle_speed}, Player speed: {player_speed}, Score: {score}")

            # 分數達到 20 分時結束遊戲（不啟動 MIDI 遊戲）
            if score >= 10:
                if win_sound is not None:
                    win_sound.play()
                    pygame.time.delay(300)
                game_over = True

            # 4. 碰撞檢測
            # 建立 Pygame Rect 物件來判斷重疊
            player_rect = pygame.Rect(player_x, player_y, player_width, player_height)
            obstacle_rect = pygame.Rect(obstacle_x, obstacle_y, obstacle_width, obstacle_height)

            if not game_over and player_rect.colliderect(obstacle_rect):
                if boom_sound is not None:
                    boom_sound.play()
                    pygame.time.delay(180)
                game_over = True
                start_midi_game_on_exit = True
                running = False

        # 5. 畫面繪製
        # 繪製背景與道路
        # print('obstacle_y: ', obstacle_y)
        # print('line_y: ', line_y)
        # print('integer of line_y: ', int(line_y))
        # print('player_y: ', player_y)
        screen.fill((30, 100, 30)) # 草地綠色
        pygame.draw.rect(screen, GRAY, (40, 0, SCREEN_WIDTH - 80, SCREEN_HEIGHT)) # 灰色柏油路

        # 繪製白色的路肩線
        pygame.draw.line(screen, WHITE, (40, 0), (40, SCREEN_HEIGHT), 5)
        pygame.draw.line(screen, WHITE, (SCREEN_WIDTH - 40, 0), (SCREEN_WIDTH - 40, SCREEN_HEIGHT), 5)

        # 繪製動態道路中心虛線
        for y in range(int(line_y) - 40, SCREEN_HEIGHT, 40):
            pygame.draw.line(screen, YELLOW, (SCREEN_WIDTH // 2, y), (SCREEN_WIDTH // 2, y + 20), 3)

        # 繪製玩家車輛（藍色）
        pygame.draw.rect(screen, BLUE, (player_x, player_y, player_width, player_height))

        # 繪製障礙物（紅色）
        pygame.draw.rect(screen, RED, (obstacle_x, obstacle_y, obstacle_width, obstacle_height))

        # 繪製分數
        score_text = font.render(f"Score: {score}", True, WHITE)
        screen.blit(score_text, (10, 10))

        # 繪製遊戲結束字樣
        if game_over:
            over_text = font.render("YOU WIN!", True, WHITE)
            text_rect = over_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            screen.blit(over_text, text_rect)
            pygame.draw.rect(screen, (30, 120, 210), replay_button_rect, border_radius=8)
            pygame.draw.rect(screen, (20, 60, 120), replay_button_rect, 2, border_radius=8)
            replay_text = font.render("Replay", True, WHITE)
            screen.blit(replay_text, replay_text.get_rect(center=replay_button_rect.center))

        # 刷新螢幕
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    return start_midi_game_on_exit, score, obstacle_speed, player_speed


# 撞車 → MIDI 遊戲 → 獲勝才回到車遊戲（延續分數與速度）；達 20 分、MIDI 落敗或關閉視窗則結束程式
score = 0
obstacle_speed = 5
player_speed = 5
while True:
    crashed, score, obstacle_speed, player_speed = run_car_game(score, obstacle_speed, player_speed)
    if crashed:
        midi_result = launch_midi_game()
        if midi_result == "replay":
            score = 0
            obstacle_speed = 5
            player_speed = 5
        elif not midi_result:
            break  # MIDI 遊戲落敗或關閉視窗，結束程式
    else:
        break

sys.exit()
