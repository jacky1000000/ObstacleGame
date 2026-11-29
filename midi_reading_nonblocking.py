import mido, time, sys, random, array, math
import pygame
from pygame.locals import Color, QUIT, MOUSEBUTTONDOWN, USEREVENT, USEREVENT

WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
WHITE = (255, 255, 255)
IMAGEWIDTH = 300
IMAGEHEIGHT = 200
FPS = 60

print("Pygame test initialized")

def create_note_sound(frequency, duration_ms, volume, sample_rate=44100, channels=2):
    """Synthesize a bell/piano-like PCM chime with attack and exponential decay."""
    num_samples = int(sample_rate * (duration_ms / 1000.0))
    buf = array.array('h')
    for i in range(num_samples):
        t = i / sample_rate
        attack_samples = max(1, int(sample_rate * 0.01))
        if i < attack_samples:
            env = i / attack_samples
        else:
            env = math.exp(-3.2 * (i - attack_samples) / (num_samples - attack_samples))
        # Fundamental + subtle 2nd harmonic
        sine1 = math.sin(2.0 * math.pi * frequency * t)
        sine2 = 0.25 * math.sin(4.0 * math.pi * frequency * t)
        val = int(volume * env * 26000.0 * (sine1 + sine2) / 1.25)
        val = max(-32767, min(32767, val))
        for _ in range(channels):
            buf.append(val)
    return pygame.mixer.Sound(buffer=buf)


def generate_note_timeouts(note_count, total_seconds, min_note_seconds=1, rng=None):
    """Generate uneven integer per-note timeouts whose total equals total_seconds."""
    if not isinstance(note_count, int) or isinstance(note_count, bool):
        raise ValueError("note_count must be an integer")
    if note_count <= 0:
        raise ValueError("note_count must be positive")
    if int(total_seconds) != total_seconds:
        raise ValueError("total_seconds must be an integer")
    if int(min_note_seconds) != min_note_seconds:
        raise ValueError("min_note_seconds must be an integer")
    total_seconds = int(total_seconds)
    min_note_seconds = int(min_note_seconds)
    if total_seconds <= 0:
        raise ValueError("total_seconds must be positive")
    if min_note_seconds <= 0:
        raise ValueError("min_note_seconds must be positive")
    min_total = note_count * min_note_seconds
    if min_total > total_seconds:
        raise ValueError("total_seconds is too small for the minimum per-note duration")

    rng = rng or random
    extra = total_seconds - min_total
    weights = [rng.random() for _ in range(note_count)]
    weight_sum = sum(weights)
    if weight_sum == 0:
        allocations = [0] * note_count
        for i in range(extra):
            allocations[i % note_count] += 1
    else:
        expected_extras = [extra * weight / weight_sum for weight in weights]
        allocations = [int(value) for value in expected_extras]
        remainder_count = extra - sum(allocations)
        remainder_order = sorted(
            range(note_count),
            key=lambda idx: expected_extras[idx] - allocations[idx],
            reverse=True,
        )
        for i in range(remainder_count):
            allocations[remainder_order[i]] += 1

    note_timeouts = [min_note_seconds + value for value in allocations]
    if extra > 0 and note_count > 1 and len(set(note_timeouts)) == 1:
        donor_index = next(
            (i for i, timeout in enumerate(note_timeouts) if timeout > min_note_seconds),
            None,
        )
        if donor_index is not None:
            receiver_index = 0 if donor_index != 0 else 1
            note_timeouts[donor_index] -= 1
            note_timeouts[receiver_index] += 1
    return note_timeouts


def get_note_start_seconds(note_timeouts, total_seconds):
    """Return second indices (0-based) where notes start during preview."""
    starts = []
    elapsed = 0
    for timeout in note_timeouts:
        if elapsed >= total_seconds:
            break
        starts.append(elapsed)
        elapsed += timeout
    return starts


def draw_timeout_timeline(
    surface,
    total_seconds,
    note_start_seconds,
    current_second,
    timeline_x,
    timeline_y,
    box_width=20,
    box_height=12,
    box_gap=3,
):
    """Draw second-by-second timeline boxes and highlight current second."""
    for second_index in range(total_seconds):
        box_rect = pygame.Rect(
            timeline_x + second_index * (box_width + box_gap),
            timeline_y,
            box_width,
            box_height,
        )
        if second_index in note_start_seconds:
            fill_color = (0, 150, 230)
        else:
            fill_color = (220, 220, 220)
        pygame.draw.rect(surface, fill_color, box_rect, border_radius=2)
        border_color = (255, 140, 0) if second_index == current_second else (80, 80, 80)
        border_width = 2 if second_index == current_second else 1
        pygame.draw.rect(surface, border_color, box_rect, border_width, border_radius=2)


def advance_preview(now, next_preview_time, preview_index, note_sounds, note_timeouts, number_of_notes):
    """Advance preview playback and schedule the next note using per-note timeouts."""
    # print('--------------------------------------------------')
    # print('preview_index:', preview_index)
    # print('note sounds:', note_sounds)
    # print('note timeouts:', note_timeouts)
    # print('--------------------------------------------------')
    if now < next_preview_time:
        return preview_index, next_preview_time, False

    preview_index += 1
    if preview_index < number_of_notes:
        if note_sounds and preview_index < len(note_sounds) and note_sounds[preview_index]:
            note_sounds[preview_index].play()
        return preview_index, now + note_timeouts[preview_index], False

    return preview_index, next_preview_time, True


def get_random_position(widow_width, window_height, image_width, image_height):
    random_x = random.randint(image_width, widow_width - image_width)
    random_y = random.randint(220, window_height - image_height)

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
            end_font = pygame.font.SysFont(None, 18)
            replay_button_rect = pygame.Rect(0, 220, 180, 42)
            replay_button_rect.centerx = WINDOW_WIDTH // 2
            # attempt_result_surface = None
            main_clock = pygame.time.Clock()

            number_of_notes = 10
            card_width = 70
            card_height = 52
            card_gap = 6
            cards_y = 112
            total_cards_width = (number_of_notes * card_width) + ((number_of_notes - 1) * card_gap)
            cards_start_x = (WINDOW_WIDTH - total_cards_width) // 2
            card_rects = [
                pygame.Rect(cards_start_x + i * (card_width + card_gap), cards_y, card_width, card_height)
                for i in range(number_of_notes)
            ]
            selected_note_index = None
            maximum_fail_rate_allowed = 0.9
            max_failures_for_hearts = int(number_of_notes * maximum_fail_rate_allowed)
            total_timeout_seconds = 15
            note_timeouts = generate_note_timeouts(number_of_notes, total_timeout_seconds, min_note_seconds=1)
            note_start_seconds = set(get_note_start_seconds(note_timeouts, total_timeout_seconds))
            timeline_box_width = 20
            timeline_box_gap = 3
            timeline_width = (
                (total_timeout_seconds * timeline_box_width)
                + ((total_timeout_seconds - 1) * timeline_box_gap)
            )
            timeline_start_x = (WINDOW_WIDTH - timeline_width) // 2
            timeline_y = 92

            minimum_velocity = 27
            maximum_velocity = 127

            # Pre-generate all required notes so players know all required notes upfront
            required_notes = []
            for i in range(number_of_notes):
                r_min = random.randint(minimum_velocity, maximum_velocity - 30)
                r_max = random.randint(r_min + 30, maximum_velocity)
                required_notes.append({
                    'index': i + 1,
                    'min_v': r_min,
                    'max_v': r_max,
                    'target': (r_min+r_max)/2,
                    'status': 'pending',  # 'pending', 'active', 'success', 'failure', 'missed'
                    'played_velocity': None,
                })

            # Sound mixer and note sound effects generation
            if not pygame.mixer.get_init():
                try:
                    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
                except Exception as e:
                    print(f"Mixer initialization error: {e}")

            mixer_info = pygame.mixer.get_init()
            sample_rate = mixer_info[0] if mixer_info else 44100
            channels = mixer_info[2] if mixer_info else 2

            scale_frequencies = [
                261.63, 293.66, 329.63, 349.23, 392.00,
                440.00, 493.88, 523.25, 587.33, 659.25,
            ]

            note_sounds = []
            for i, note_info in enumerate(required_notes):
                # freq = scale_frequencies[i % len(scale_frequencies)]
                freq = 440.0  # Default to A4 for all notes
                vol = max(0.15, min(1.0, note_info['target'] / 127.0))
                sound = create_note_sound(freq, duration_ms=280, volume=vol, sample_rate=sample_rate, channels=channels)
                note_sounds.append(sound)
            very_weak_sound = create_note_sound(
                220.0,
                duration_ms=70,
                volume=0.06,
                sample_rate=sample_rate,
                channels=channels,
            )

            is_previewing = True
            preview_index = -1
            next_preview_time = time.monotonic()
            preview_start_time = next_preview_time
            last_preview_tick_second = -1

            current_note_index = 0
            score = 0
            failure_count = 0
            lose = False
            game_over = False
            window_closed = False
            replay_requested = False

            attempt_active = False
            attempt_start_time = 0.0
            last_attempt_tick_second = -1
            deadline = 0.0
            received_note_on = None

            print(f"Generated all {number_of_notes} required notes for this game:")
            for note_info in required_notes:
                note_index = note_info['index'] - 1
                print(
                    f"  Note #{note_info['index']}: Target {note_info['target']}, "
                    f"Velocity range {note_info['min_v']} - {note_info['max_v']}, "
                    f"Time {note_timeouts[note_index]}s"
                )
            print("Previewing sound effects for the 10 notes before hitting note #1...")

            running = True
            while running:
                # Handle window events every frame so the app stays responsive.
                for event in pygame.event.get():
                    if event.type == QUIT:
                        running = False
                        if not (game_over and not lose):
                            window_closed = True
                    elif event.type == MOUSEBUTTONDOWN and event.button == 1 and game_over:
                        if lose and replay_button_rect.collidepoint(event.pos):
                            replay_requested = True
                            running = False
                        else:
                            selected_note_index = next(
                                (i for i, rect in enumerate(card_rects) if rect.collidepoint(event.pos)),
                                None,
                            )
                    elif event.type == pygame.KEYDOWN:
                        if game_over:
                            running = False
                        elif is_previewing and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                            # Skip preview and begin playing immediately
                            is_previewing = False
                            preview_index = -1
                            while inport.receive(block=False) is not None:
                                pass
                            attempt_active = True
                            current_note_index = 0
                            required_notes[0]['status'] = 'active'
                            now = time.monotonic()
                            attempt_start_time = now
                            deadline = now + note_timeouts[current_note_index]
                    elif event.type == reload_mosquito_event and not game_over:
                        mosquito.kill()
                        random_x, random_y = get_random_position(WINDOW_WIDTH, WINDOW_HEIGHT, IMAGEWIDTH, IMAGEHEIGHT)
                        mosquito = Mosquito(IMAGEWIDTH, IMAGEHEIGHT, random_x, random_y, WINDOW_WIDTH, WINDOW_HEIGHT)

                # Sound effect demonstration for the 10 notes before hitting note 1
                if is_previewing:
                    now = time.monotonic()
                    elapsed_preview_second = max(
                        0,
                        min(total_timeout_seconds - 1, int(now - preview_start_time)),
                    )
                    if elapsed_preview_second != last_preview_tick_second:
                        if elapsed_preview_second not in note_start_seconds:
                            very_weak_sound.play()
                        last_preview_tick_second = elapsed_preview_second
                    preview_index, next_preview_time, preview_complete = advance_preview(
                        now,
                        next_preview_time,
                        preview_index,
                        note_sounds,
                        note_timeouts,
                        number_of_notes,
                    )
                    # print("Previewing note:", preview_index + 1)
                    # print("Next preview time:", next_preview_time)
                    # print("Preview complete status:", preview_complete)
                    if preview_complete:
                        # Finished previewing all 10 notes
                        is_previewing = False
                        preview_index = -1
                        while inport.receive(block=False) is not None:
                            pass
                        attempt_active = True
                        current_note_index = 0
                        required_notes[0]['status'] = 'active'
                        attempt_start_time = now
                        deadline = now + note_timeouts[current_note_index]
                        print(
                            f"Preview complete! Play 10 notes within {total_timeout_seconds:.0f} seconds "
                            f"with uneven timing."
                        )

                # Non-blocking MIDI polling integrated into the frame loop.
                if attempt_active and not game_over and current_note_index < number_of_notes:
                    elapsed_attempt_second = max(
                        0,
                        min(total_timeout_seconds - 1, int(time.monotonic() - attempt_start_time)),
                    )
                    if elapsed_attempt_second != last_attempt_tick_second:
                        if elapsed_attempt_second not in note_start_seconds:
                            very_weak_sound.play()
                        last_attempt_tick_second = elapsed_attempt_second
                    current_target = required_notes[current_note_index]
                    target_min_v = current_target['min_v']
                    target_max_v = current_target['max_v']

                    if current_target['played_velocity'] is None:
                        while True:
                            message = inport.receive(block=False)
                            if message is None:
                                break

                            is_note_on = message.type == 'note_on' and message.velocity > 0
                            if is_note_on:
                                played_velocity = message.velocity
                                received_note_on = message
                                current_target['played_velocity'] = played_velocity

                                # Play feedback sound based on velocity hit by player
                                hit_vol = max(0.15, min(1.0, played_velocity / 127.0))
                                hit_sound = create_note_sound(freq, duration_ms=280, volume=hit_vol, sample_rate=sample_rate, channels=channels)
                                if hit_sound:
                                    hit_sound.play()

                                print(f" -> Note #{current_note_index + 1}/{number_of_notes} received: {message}")
                                print(f"    Velocity: {played_velocity}, Target: {target_min_v} to {target_max_v}")
                                if target_min_v <= played_velocity <= target_max_v:
                                    score += 1
                                    current_target['status'] = 'success'
                                    print("    -> Success (evaluated immediately, waiting for timeout).")
                                else:
                                    failure_count += 1
                                    current_target['status'] = 'failure'
                                    print("    -> Failure (evaluated immediately, waiting for timeout).")
                                break

                    if attempt_active and time.monotonic() >= deadline:
                        played_velocity = current_target['played_velocity']
                        if played_velocity is None:
                            failure_count += 1
                            current_target['status'] = 'missed'
                            # attempt_result_surface = my_hit_font.render(
                            #     f"Note #{current_note_index + 1}: Missed (Timeout)", True, (200, 0, 0)
                            # )
                            print(f" -> Note #{current_note_index + 1} missed in time.")
                        else:
                            print(f" -> Note #{current_note_index + 1}: Moving to next note.")

                        pygame.event.post(pygame.event.Event(reload_mosquito_event))
                        current_note_index += 1
                        if current_note_index < number_of_notes:
                            while inport.receive(block=False) is not None:
                                pass
                            required_notes[current_note_index]['status'] = 'active'
                            deadline = time.monotonic() + note_timeouts[current_note_index]
                        else:
                            attempt_active = False

                if not game_over:
                    if failure_count / number_of_notes > maximum_fail_rate_allowed:
                        print("You lose. The game ended.")
                        lose = True
                        game_over = True
                    elif current_note_index >= number_of_notes and not attempt_active:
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

                if is_previewing:
                    status_surface_line1 = my_font.render(
                        f'Demonstrating notes: {max(0, preview_index + 1)}/{number_of_notes}',
                        True,
                        (0, 50, 150),
                    )
                else:
                    status_surface_line1 = my_font.render(
                        f'Note: {min(current_note_index + 1, number_of_notes)}/{number_of_notes}  Success: {score}',
                        True,
                        (0, 0, 0),
                    )
                window_surface.blit(mosquito.image, mosquito.rect)
                window_surface.blit(status_surface_line1, (10, 25))

                if attempt_active and not is_previewing and current_note_index < number_of_notes:
                    remaining_time = max(0.0, deadline - time.monotonic())
                    timer_surface = axis_font.render(f'Time left: {int(remaining_time)}s', True, (180, 0, 0))
                    timer_rect = timer_surface.get_rect(midtop=(WINDOW_WIDTH // 2, 8))
                    window_surface.blit(timer_surface, timer_rect)
                elif is_previewing:
                    preview_surface = axis_font.render('Listening to 10 notes... (Press Space to skip)', True, (70, 70, 70))
                    preview_rect = preview_surface.get_rect(midtop=(WINDOW_WIDTH // 2, 8))
                    window_surface.blit(preview_surface, preview_rect)
                    draw_timeout_timeline(
                        window_surface,
                        total_timeout_seconds,
                        note_start_seconds,
                        elapsed_preview_second,
                        timeline_start_x,
                        timeline_y,
                        box_width=timeline_box_width,
                        box_gap=timeline_box_gap,
                    )
                if attempt_active and not is_previewing:
                    elapsed_game_second = max(
                        0,
                        min(total_timeout_seconds - 1, int(time.monotonic() - attempt_start_time)),
                    )
                    draw_timeout_timeline(
                        window_surface,
                        total_timeout_seconds,
                        note_start_seconds,
                        elapsed_game_second,
                        timeline_start_x,
                        timeline_y,
                        box_width=timeline_box_width,
                        box_gap=timeline_box_gap,
                    )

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

                velocity_bar = pygame.Rect(0, 50, 300, 16)
                velocity_bar.centerx = WINDOW_WIDTH // 2
                pygame.draw.rect(window_surface, (220, 220, 220), velocity_bar)
                velocity_span = maximum_velocity - minimum_velocity
                if selected_note_index is not None:
                    active_min_v = required_notes[selected_note_index]['min_v']
                    active_max_v = required_notes[selected_note_index]['max_v']
                elif is_previewing and 0 <= preview_index < number_of_notes:
                    active_min_v = required_notes[preview_index]['min_v']
                    active_max_v = required_notes[preview_index]['max_v']
                elif current_note_index < number_of_notes:
                    active_min_v = required_notes[current_note_index]['min_v']
                    active_max_v = required_notes[current_note_index]['max_v']
                else:
                    active_min_v = required_notes[-1]['min_v']
                    active_max_v = required_notes[-1]['max_v']
                range_start = round(
                    ((active_min_v - minimum_velocity) / velocity_span) * (velocity_bar.width - 1)
                )
                range_end = round(
                    ((active_max_v - minimum_velocity) / velocity_span) * (velocity_bar.width - 1)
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
                    tick_label_rect = tick_label.get_rect(midtop=(tick_x, velocity_bar.bottom + 4))
                    window_surface.blit(tick_label, tick_label_rect)

                if selected_note_index is not None:
                    played_velocity = required_notes[selected_note_index]['played_velocity']
                else:
                    played_velocity = received_note_on.velocity if received_note_on is not None else None
                if game_over and played_velocity is not None and selected_note_index is not None:
                    displayed_velocity = min(
                        maximum_velocity,
                        max(minimum_velocity, played_velocity),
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

                # Render all required notes on screen
                for i, note_info in enumerate(required_notes):
                    card_rect = card_rects[i]
                    status = note_info['status']
                    is_current_preview = (is_previewing and i == preview_index)

                    if is_current_preview:
                        bg_color = (210, 235, 255)
                        border_color = (0, 120, 255)
                        border_width = 3
                    elif status == 'success':
                        bg_color = (220, 255, 220)
                        border_color = (0, 150, 0)
                        border_width = 2
                    elif status in ('failure', 'missed'):
                        bg_color = (255, 225, 225)
                        border_color = (220, 0, 0)
                        border_width = 2
                    elif status == 'active' and not is_previewing:
                        bg_color = (255, 255, 190)
                        border_color = (0, 102, 204)
                        border_width = 3
                    else:  # pending
                        bg_color = (245, 245, 245)
                        border_color = (190, 190, 190)
                        border_width = 1

                    pygame.draw.rect(window_surface, bg_color, card_rect, border_radius=4)
                    pygame.draw.rect(window_surface, border_color, card_rect, border_width, border_radius=4)
                    if i == selected_note_index:
                        pygame.draw.rect(window_surface, (130, 0, 170), card_rect.inflate(4, 4), 2, border_radius=5)

                    # Note label: #1, #2...
                    num_text = axis_font.render(f"#{i + 1}", True, (0, 0, 0))
                    num_rect = num_text.get_rect(center=card_rect.center)
                    window_surface.blit(num_text, num_rect)

                    # # Target value
                    # target_val = note_info['target']
                    # target_str = f"{target_val:g}" if isinstance(target_val, (int, float)) else str(target_val)
                    # target_text = axis_font.render(target_str, True, (40, 40, 40))
                    # target_rect = target_text.get_rect(center=(card_rect.centerx, card_rect.top + 25))
                    # window_surface.blit(target_text, target_rect)

                    # Status / Result
                    if is_current_preview:
                        res_text = axis_font.render("SOUND", True, (0, 102, 204))
                    elif status == 'success':
                        res_text = axis_font.render(f"OK", True, (0, 140, 0))
                    elif status == 'failure':
                        res_text = axis_font.render(f"X", True, (200, 0, 0))
                    elif status == 'missed':
                        res_text = axis_font.render("Miss", True, (200, 0, 0))
                    elif status == 'active' and not is_previewing:
                        res_text = axis_font.render("PLAY", True, (0, 102, 204))
                    else:
                        res_text = axis_font.render("-", True, (140, 140, 140))
                    res_rect = res_text.get_rect(center=(card_rect.centerx, card_rect.top + 40))
                    window_surface.blit(res_text, res_rect)

                if selected_note_index is not None:
                    selection_surface = axis_font.render(
                        f"Viewing note #{selected_note_index + 1}",
                        True, (100, 0, 130),
                    )
                    window_surface.blit(selection_surface, (10, WINDOW_HEIGHT - 20))

                # if attempt_result_surface:
                #     window_surface.blit(attempt_result_surface, (10, 158))

                if game_over:
                    end_text = 'You lose. The game ended. Please view the details of each note by clicking the note boxes above.' if lose else 'You win! Press any key or close window to continue car game. Please view the details of each note by clicking the note boxes above.'
                    end_surface = end_font.render(end_text, True, (0, 0, 0) if lose else (0, 120, 0))
                    window_surface.blit(end_surface, (10, 185))
                    if lose:
                        pygame.draw.rect(window_surface, (30, 120, 210), replay_button_rect, border_radius=8)
                        pygame.draw.rect(window_surface, (20, 60, 120), replay_button_rect, 2, border_radius=8)
                        replay_text = my_font.render('Replay Car Game', True, WHITE)
                        window_surface.blit(replay_text, replay_text.get_rect(center=replay_button_rect.center))

                pygame.display.update()
                main_clock.tick(FPS)

            pygame.quit()
            # Win returns True; replay returns "replay"; loss or closing the window returns False.
            if replay_requested:
                return "replay"
            return game_over and not lose and not window_closed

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