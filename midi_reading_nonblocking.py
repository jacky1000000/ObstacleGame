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
        self.raw_image = pygame.image.load('./whyun9.png').convert_alpha()
        self.image = pygame.transform.scale(self.raw_image, (width, height))
        self.rect = self.image.get_rect()
        self.rect.topleft = (random_x, random_y)
        self.width = width
        self.height = height
        self.widow_width = widow_width
        self.window_height = window_height

def main():
    # 1. List available MIDI input ports
    input_ports = mido.get_input_names()
    print("Available MIDI Input Ports:")
    for idx, name in enumerate(input_ports):
        print(f" [{idx}] {name}")
    
    if not input_ports:
        print("\nNo MIDI devices found. Please plug in a device and try again.")
        return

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
            my_hit_font = pygame.font.SysFont(None, 40)
            hit_text_surface = None
            main_clock = pygame.time.Clock()

            number_of_notes = 10
            maximum_fail_rate_allowed = 0.3
            timeout_seconds = 5

            attempt_number = 0
            score = 0
            failure_count = 0
            lose = False
            game_over = False

            attempt_active = False
            deadline = 0.0
            received_note_on = None
            received_note_off = None

            running = True
            while running:
                # Start a new MIDI attempt only when the previous one is resolved.
                if not game_over and not attempt_active and attempt_number < number_of_notes:
                    attempt_number += 1
                    deadline = time.monotonic() + timeout_seconds
                    received_note_on = None
                    received_note_off = None
                    attempt_active = True
                    print(
                        f"Attempt {attempt_number}/{number_of_notes}: "
                        f"Send a note-on/note-off pair within {timeout_seconds} seconds..."
                    )

                # Handle window events every frame so the app stays responsive.
                for event in pygame.event.get():
                    if event.type == QUIT:
                        running = False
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

                    if received_note_on is not None and received_note_off is not None:
                        print(f" -> Received pair: {received_note_on} -> {received_note_off}")
                        score += 1
                        # points += 10
                        hit_text_surface = my_hit_font.render('MIDI Hit!!', True, (0, 120, 0))
                        pygame.event.post(pygame.event.Event(reload_mosquito_event))
                        attempt_active = False
                    elif time.monotonic() >= deadline:
                        failure_count += 1
                        print(" -> Missed (did not receive a full note-on/note-off pair in time).")
                        pygame.event.post(pygame.event.Event(reload_mosquito_event))
                        attempt_active = False

                if not game_over:
                    if failure_count / number_of_notes > maximum_fail_rate_allowed:
                        print("You lose.")
                        lose = True
                        game_over = True
                    elif attempt_number >= number_of_notes and not attempt_active:
                        print("You win!")
                        print(f"Final score: {score}. Failure count: {failure_count}")
                        game_over = True

                # Draw frame.
                window_surface.fill(WHITE)
                # text_surface = my_font.render(f'Points: {points}', True, (0, 0, 0))
                status_surface = my_font.render(
                    f'Attempt: {attempt_number}/{number_of_notes}  Success: {score}  Fail: {failure_count}',
                    True,
                    (0, 0, 0),
                )
                window_surface.blit(mosquito.image, mosquito.rect)
                # window_surface.blit(text_surface, (10, 0))
                window_surface.blit(status_surface, (10, 30))

                if hit_text_surface:
                    window_surface.blit(hit_text_surface, (10, 60))
                    hit_text_surface = None

                if game_over:
                    end_text = 'You lose.' if lose else 'You win!'
                    end_surface = my_hit_font.render(end_text, True, (160, 0, 0) if lose else (0, 120, 0))
                    window_surface.blit(end_surface, (10, 95))

                pygame.display.update()
                main_clock.tick(FPS)

            pygame.quit()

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

if __name__ == "__main__":
    main()