import mido, time, sys, random
import pygame
from pygame.locals import Color, QUIT, MOUSEBUTTONDOWN, USEREVENT, USEREVENT

WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
WHITE = (255, 255, 255)
IMAGEWIDTH = 300
IMAGEHEIGHT = 200
FPS = 60

print("Pygame test initialized")

def get_random_position(widow_width, window_height, image_width, image_height):
    random_x = random.randint(image_width, widow_width - image_width)
    random_y = random.randint(image_height, window_height - image_height)

    return random_x, random_y

# init mosquito random position
class Mosquito(pygame.sprite.Sprite):
    def __init__(self, width, height, random_x, random_y, widow_width, window_height):
        super().__init__()
        self.raw_image = pygame.image.load('./monster.png').convert_alpha()
        self.image = pygame.transform.scale(self.raw_image, (width, height))
        self.rect = self.image.get_rect()
        self.rect.topleft = (random_x, random_y)
        self.width = width
        self.height = height
        self.widow_width = widow_width
        self.window_height = window_height


def draw_heart(surface, center_x, center_y, size, fill_color, border_color=(120, 0, 0), filled=True):
    """Draw a simple heart icon using circles and a triangle."""
    radius = max(2, size // 4)
    offset = radius
    left_center = (center_x - offset, center_y - radius)
    right_center = (center_x + offset, center_y - radius)
    tip = (center_x, center_y + size // 2)
    left_base = (center_x - (radius * 2), center_y)
    right_base = (center_x + (radius * 2), center_y)

    inside_color = fill_color if filled else (245, 245, 245)
    pygame.draw.circle(surface, inside_color, left_center, radius)
    pygame.draw.circle(surface, inside_color, right_center, radius)
    pygame.draw.polygon(surface, inside_color, (left_base, right_base, tip))

    pygame.draw.circle(surface, border_color, left_center, radius, 1)
    pygame.draw.circle(surface, border_color, right_center, radius, 1)
    pygame.draw.polygon(surface, border_color, (left_base, right_base, tip), 1)

def main():
    # 1. List available MIDI input ports
    input_ports = mido.get_input_names()
    print("Available MIDI Input Ports:")
    for idx, name in enumerate(input_ports):
        print(f" [{idx}] {name}")
    
    if not input_ports:
        print("\nNo MIDI devices found. Please plug in a device and try again.")
        return False

    # 2. Select a port (Defaults to the first available device)
    port_index = 0  
    port_name = input_ports[port_index]
    print(f"\nOpening and listening to: {port_name}")

    try:
        # 3. Open the input port using a context manager
        with mido.open_input(port_name) as inport:
            print("Successfully connected! Play notes on your device to see output.")
            print("Press Ctrl+C or close the game window to exit.\n")

            pygame.init()

            # load window surface
            window_surface = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
            pygame.display.set_caption('Mosquito War')
            random_x, random_y = get_random_position(WINDOW_WIDTH, WINDOW_HEIGHT, IMAGEWIDTH, IMAGEHEIGHT)
            mosquito = Mosquito(IMAGEWIDTH, IMAGEHEIGHT, random_x, random_y, WINDOW_WIDTH, WINDOW_HEIGHT)
            reload_mosquito_event = USEREVENT + 1
            # points = 0
            my_font = pygame.font.SysFont(None, 30)
            axis_font = pygame.font.SysFont(None, 20)
            my_hit_font = pygame.font.SysFont(None, 40)
            attempt_result_surface = None
            main_clock = pygame.time.Clock()

            number_of_notes = 10
            maximum_fail_rate_allowed = 0.9
            max_failures_for_hearts = int(number_of_notes * maximum_fail_rate_allowed)
            timeout_seconds = 1
            attempt_pause_seconds = 0

            attempt_number = 0
            score = 0
            failure_count = 0
            lose = False
            game_over = False
            window_closed = False

            attempt_active = False
            deadline = 0.0
            next_attempt_time = 0.0
            received_note_on = None
            received_note_off = None

            running = True
            while running:
                # Start a new MIDI attempt only when the previous one is resolved.
                if (
                    not game_over
                    and not attempt_active
                    and attempt_number < number_of_notes
                    and time.monotonic() >= next_attempt_time
                ):
                    while inport.receive(block=False) is not None:
                        pass
                    attempt_number += 1
                    deadline = time.monotonic() + timeout_seconds
                    received_note_on = None
                    received_note_off = None
                    attempt_result_surface = None
                    attempt_active = True
                    pygame.event.post(pygame.event.Event(reload_mosquito_event))
                    # random velocity must have range 27 and 127
                    minimum_velocity = 27
                    maximum_velocity = 127
                    random_minimum_velocity = random.randint(minimum_velocity, maximum_velocity - 30)
                    random_maximum_velocity = random.randint(random_minimum_velocity + 30, maximum_velocity)
                    print(
                        f"Attempt {attempt_number}/{number_of_notes}: "
                        f"Send a note-on/note-off pair within {timeout_seconds} seconds..."
                        f"Random minimum velocity: {random_minimum_velocity}, Random maximum velocity: {random_maximum_velocity}"
                    )

                # Handle window events every frame so the app stays responsive.
                for event in pygame.event.get():
                    if event.type == QUIT:
                        running = False
                        window_closed = True
                        print("Window closed.")
                    elif event.type == reload_mosquito_event and not game_over:
                        mosquito.kill()
                        random_x, random_y = get_random_position(WINDOW_WIDTH, WINDOW_HEIGHT, IMAGEWIDTH, IMAGEHEIGHT)
                        mosquito = Mosquito(IMAGEWIDTH, IMAGEHEIGHT, random_x, random_y, WINDOW_WIDTH, WINDOW_HEIGHT)
                    # elif event.type == MOUSEBUTTONDOWN:
                    #     if random_x < pygame.mouse.get_pos()[0] < random_x + IMAGEWIDTH and random_y < pygame.mouse.get_pos()[1] < random_y + IMAGEHEIGHT:
                    #         mosquito.kill()
                    #         random_x, random_y = get_random_position(WINDOW_WIDTH, WINDOW_HEIGHT, IMAGEWIDTH, IMAGEHEIGHT)
                    #         mosquito = Mosquito(IMAGEWIDTH, IMAGEHEIGHT, random_x, random_y, WINDOW_WIDTH, WINDOW_HEIGHT)
                    #         hit_text_surface = my_hit_font.render('Hit!!', True, (0, 0, 0))
                            # points += 5

                # Non-blocking MIDI polling integrated into the frame loop.
                if attempt_active:
                    while True:
                        message = inport.receive(block=False)
                        if message is None:
                            break

                        is_note_on = message.type == 'note_on' and message.velocity > 0
                        is_note_off = message.type == 'note_off' or (message.type == 'note_on' and message.velocity == 0)

                        if is_note_on and received_note_on is None:
                            received_note_on = message
                        elif is_note_off and received_note_on is not None and message.note == received_note_on.note:
                            received_note_off = message
                            break

                    # Scoress should be added if note-on velocity is within the required range. Otherwise it is a failure.
                    if received_note_on is not None and received_note_off is not None:
                        print(f" -> Received pair: {received_note_on} -> {received_note_off}")
                        print('note-on velocity:', received_note_on.velocity)
                        print('required velocity:', random_minimum_velocity, 'to', random_maximum_velocity)
                        if random_minimum_velocity <= received_note_on.velocity <= random_maximum_velocity:
                            score += 1
                            attempt_result_surface = my_hit_font.render('Success', True, (128, 0, 128))
                        else:
                            failure_count += 1
                            attempt_result_surface = my_hit_font.render('Failure', True, (128, 0, 128))
                            print(" -> Failure (note-on velocity out of range).")
                        attempt_active = False
                        next_attempt_time = time.monotonic() + attempt_pause_seconds
                    elif time.monotonic() >= deadline:
                        failure_count += 1
                        attempt_result_surface = my_hit_font.render('Failure', True, (128, 0, 128))
                        print(" -> Missed (did not receive a full note-on/note-off pair in time).")
                        attempt_active = False
                        next_attempt_time = time.monotonic() + attempt_pause_seconds

                if not game_over:
                    if failure_count / number_of_notes > maximum_fail_rate_allowed:
                        print("You lose. The game ended.")
                        lose = True
                        game_over = True
                    elif attempt_number >= number_of_notes and not attempt_active:
                        print("You win! Please continue car game.")
                        print(f"Final score: {score}. Failure count: {failure_count}")
                        game_over = True

                # Draw frame.
                background_color = WHITE
                if game_over and not lose:
                    background_color = (255, 192, 203)
                elif failure_count == max_failures_for_hearts:
                    background_color = (255, 255, 0)
                elif failure_count >= max_failures_for_hearts + 1:
                    background_color = (255, 0, 0)
                window_surface.fill(background_color)

                if failure_count == max_failures_for_hearts:
                    warning_surface = my_hit_font.render('Warning', True, (0, 0, 0))
                    warning_rect = warning_surface.get_rect(midtop=(WINDOW_WIDTH // 2, 36))
                    window_surface.blit(warning_surface, warning_rect)

                # text_surface = my_font.render(f'Points: {points}', True, (0, 0, 0))
                status_surface_line1 = my_font.render(
                    f'Attempt: {attempt_number}/{number_of_notes}  Success: {score}',
                    True,
                    (0, 0, 0),
                )
                window_surface.blit(mosquito.image, mosquito.rect)
                # window_surface.blit(text_surface, (10, 0))
                window_surface.blit(status_surface_line1, (10, 30))

                if attempt_active:
                    remaining_time = max(0.0, deadline - time.monotonic())
                    timer_surface = axis_font.render(f'Time left: {int(remaining_time)}s', True, (180, 0, 0))
                    timer_rect = timer_surface.get_rect(midtop=(WINDOW_WIDTH // 2, 8))
                    window_surface.blit(timer_surface, timer_rect)

                remaining_hearts = max(0, max_failures_for_hearts - failure_count)
                heart_size = 18
                heart_spacing = 28
                hearts_row_width = ((max_failures_for_hearts - 1) * heart_spacing) + heart_size
                hearts_start_x = WINDOW_WIDTH - hearts_row_width - 16 + (heart_size // 2)
                hearts_center_y = 24
                for heart_index in range(max_failures_for_hearts):
                    draw_heart(
                        window_surface,
                        hearts_start_x + (heart_index * heart_spacing),
                        hearts_center_y,
                        heart_size,
                        (220, 0, 0),
                        filled=heart_index < remaining_hearts,
                    )

                velocity_bar = pygame.Rect(0, 65, 300, 18)
                velocity_bar.centerx = WINDOW_WIDTH // 2
                pygame.draw.rect(window_surface, (220, 220, 220), velocity_bar)
                velocity_span = maximum_velocity - minimum_velocity
                range_start = round(
                    ((random_minimum_velocity - minimum_velocity) / velocity_span) * (velocity_bar.width - 1)
                )
                range_end = round(
                    ((random_maximum_velocity - minimum_velocity) / velocity_span) * (velocity_bar.width - 1)
                )
                range_width = min(max(2, range_end - range_start + 1), velocity_bar.width - range_start)
                pygame.draw.rect(
                    window_surface,
                    (0, 120, 0),
                    (velocity_bar.x + range_start, velocity_bar.y, range_width, velocity_bar.height),
                )
                pygame.draw.rect(window_surface, (0, 0, 0), velocity_bar, 1)
                for velocity in range(minimum_velocity, maximum_velocity + 1, 25):
                    tick_x = velocity_bar.left + round(
                        ((velocity - minimum_velocity) / velocity_span) * (velocity_bar.width - 1)
                    )
                    pygame.draw.line(window_surface, (0, 0, 0), (tick_x, velocity_bar.bottom), (tick_x, velocity_bar.bottom + 4))
                    tick_label_text = {
                        27: 'Super Weak',
                        52: 'Weak',
                        77: 'Medium',
                        102: 'Strong',
                        127: 'Super Strong',
                    }.get(velocity, str(velocity))
                    tick_label = axis_font.render(tick_label_text, True, (0, 0, 0))
                    tick_label_rect = tick_label.get_rect(midtop=(tick_x, velocity_bar.bottom + 5))
                    window_surface.blit(tick_label, tick_label_rect)

                if received_note_on is not None:
                    displayed_velocity = min(
                        maximum_velocity,
                        max(minimum_velocity, received_note_on.velocity),
                    )
                    received_velocity_x = velocity_bar.left + round(
                        ((displayed_velocity - minimum_velocity) / velocity_span) * (velocity_bar.width - 1)
                    )
                    pygame.draw.polygon(
                        window_surface,
                        (0, 102, 204),
                        (
                            (received_velocity_x - 6, velocity_bar.top - 11),
                            (received_velocity_x + 6, velocity_bar.top - 11),
                            (received_velocity_x, velocity_bar.top - 1),
                        ),
                    )

                if attempt_result_surface:
                    window_surface.blit(attempt_result_surface, (10, 145))

                if game_over:
                    end_text = 'You lose. The game ended.' if lose else 'You win! Please continue car game.'
                    end_surface = my_hit_font.render(end_text, True, (0, 0, 0) if lose else (0, 120, 0))
                    window_surface.blit(end_surface, (10, 180))

                pygame.display.update()
                main_clock.tick(FPS)

            pygame.quit()
            # 關閉視窗或落敗時回傳 False（不回到車遊戲）；獲勝才回傳 True
            return not lose and not window_closed

            # # 4. Continually poll and block for incoming messages
            # for message in inport:
            #     print(f"Received: {message}")
                
            #     # Optional: Parse individual message types
            #     if message.type == 'note_on':
            #         print(f" -> Note On | Key: {message.note} | Velocity: {message.velocity}")
            #     elif message.type == 'note_off':
            #         print(f" -> Note Off | Key: {message.note}")
                    
    except KeyboardInterrupt:
        print("\nStopping MIDI listener. Exiting smoothly.")
        return False

if __name__ == "__main__":
    main()