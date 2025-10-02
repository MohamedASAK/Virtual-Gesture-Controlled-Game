import cv2
import mediapipe as mp
import numpy as np
import pygame
import random
import time
import os

# ---------------- Hand tracking ----------------
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=2,
                       min_detection_confidence=0.5,
                       min_tracking_confidence=0.5)
mp_draw = mp.solutions.drawing_utils

# ---------------- Game setup ----------------
cap = cv2.VideoCapture(0)
cap.set(3, 1280)
cap.set(4, 720)
w, h = 1280, 720

# Paddle settings
paddle_w, paddle_h = 20, 150
paddle1_x, paddle2_x = 50, 1210
paddle1_y, paddle2_y = 300, 300
smooth_factor = 0.2

# Ball settings
ball_radius = 20
ball_pos = np.array([640.0, 360.0], dtype=float)
ball_vel = np.array([7.0, 5.0], dtype=float)
max_speed = 15.0

# --- Ball trail
ball_trail = []

# Colors
bg_color = (20, 20, 20)
paddle_color1 = (70, 130, 180)
paddle_color2 = (180, 70, 130)
ball_color = (0, 255, 0)
text_color = (255, 200, 50)

# Scores
score1, score2 = 0, 0
winning_score = 5
winner = None
win_time = None

highscore_file = "highscores.txt"
if os.path.exists(highscore_file):
    with open(highscore_file, "r") as f:
        lines = [l.strip() for l in f.readlines() if l.strip() != ""]
        high_score1 = int(lines[0]) if len(lines) > 0 else 0
        high_score2 = int(lines[1]) if len(lines) > 1 else 0
else:
    high_score1, high_score2 = 0, 0

# ---------------- Sounds (safe loading) ----------------
pygame.init()
try:
    pygame.mixer.init()
except Exception as e:
    print("Warning: pygame.mixer.init() failed:", e)

def safe_load_sound(path):
    try:
        if os.path.exists(path):
            return pygame.mixer.Sound(path)
    except Exception as e:
        print(f"Warning: couldn't load sound {path}: {e}")
    return None

hit_sound = safe_load_sound('hit.mp3')
score_sound = safe_load_sound('score.mp3')

def play_sound(s):
    try:
        if s:
            s.play()
    except Exception:
        pass

# ---------------- UI Functions ----------------
def draw_centered_buttons(frame, buttons, hover=None, y_start=300):
    btn_w, btn_h = 250, 100
    spacing = 70
    total_width = len(buttons) * btn_w + (len(buttons)-1)*spacing
    x_start = (w - total_width)//2
    positions = []

    for i, btn in enumerate(buttons):
        x = x_start + i*(btn_w + spacing)
        y = y_start
        positions.append((x,y))

        if hover == btn:
            color = (0, 255, 150)
            border = 6
        else:
            color = (200, 200, 200)
            border = 3

        cv2.rectangle(frame, (x, y), (x+btn_w, y+btn_h), color, -1, cv2.LINE_AA)
        cv2.rectangle(frame, (x, y), (x+btn_w, y+btn_h), (50, 50, 50), border, cv2.LINE_AA)

        (tw, th), _ = cv2.getTextSize(btn, cv2.FONT_HERSHEY_SIMPLEX, 1.5, 3)
        text_x = x + (btn_w - tw)//2
        text_y = y + (btn_h + th)//2
        cv2.putText(frame, btn, (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0,0,0), 4)

    return positions

def start_menu(frame, hover=None):
    cv2.putText(frame, "HAND PONG", (w//2 - 280, 150), cv2.FONT_HERSHEY_SIMPLEX, 3, (255,255,0), 6)
    cv2.putText(frame, "Select Game Mode", (w//2 - 300, 230), cv2.FONT_HERSHEY_SIMPLEX, 2, (255,255,255), 4)
    buttons = ["1v1", "1vPC"]
    positions = draw_centered_buttons(frame, buttons, hover, y_start=320)
    return buttons, positions

def difficulty_menu(frame, hover=None):
    cv2.putText(frame, "Select Difficulty", (w//2 - 300, 230), cv2.FONT_HERSHEY_SIMPLEX, 2, (255,255,255), 4)
    buttons = ["Easy", "Medium", "Hard"]
    positions = draw_centered_buttons(frame, buttons, hover, y_start=320)
    return buttons, positions

def scorelimit_menu(frame, hover=None):
    cv2.putText(frame, "Select Winning Score", (w//2 - 350, 230),
                cv2.FONT_HERSHEY_SIMPLEX, 2, (255,255,255), 4)
    buttons = ["First to 3", "First to 5", "First to 10"]
    positions = draw_centered_buttons(frame, buttons, hover, y_start=320)
    return buttons, positions

def check_hover(index_tip, buttons, positions):
    for i, pos in enumerate(positions):
        x1, y1 = pos
        x2, y2 = x1+250, y1+100
        if x1 < index_tip[0] < x2 and y1 < index_tip[1] < y2:
            return buttons[i]
    return None

def draw_landmarks(frame, results):
    if results and getattr(results, "multi_hand_landmarks", None):
        for hand_landmarks in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            try:
                index_tip = np.array([int(hand_landmarks.landmark[8].x*w), int(hand_landmarks.landmark[8].y*h)])
                cv2.circle(frame, tuple(index_tip), 10, (0,0,255), -1)
            except Exception:
                pass

def draw_go_back_btn(frame, hover=False):
    btn_w, btn_h = 200, 70
    x = (w - btn_w) // 2
    y = 40
    color = (0, 220, 120) if hover else (220, 220, 220)
    cv2.rectangle(frame, (x, y), (x+btn_w, y+btn_h), color, -1, cv2.LINE_AA)
    cv2.rectangle(frame, (x, y), (x+btn_w, y+btn_h), (50, 50, 50), 4, cv2.LINE_AA)
    (tw, th), _ = cv2.getTextSize("Menu", cv2.FONT_HERSHEY_SIMPLEX, 1.5, 3)
    text_x = x + (btn_w - tw)//2
    text_y = y + (btn_h + th)//2
    cv2.putText(frame, "Menu", (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0,0,0), 4)
    return (x, y, x+btn_w, y+btn_h)

# --- FPS counter
def draw_fps(frame, fps):
    cv2.putText(frame, f"FPS: {int(fps)}", (w-180, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,255), 3)

# ---------------- Game loop variables ----------------
game_mode = None
difficulty = None
paddle_speed_ai = 7
ai_random = 30
menu_stage = "mode"
tap_cooldown = 0.4   # faster taps
last_tap_time = 0
prev_y = None

# --- Pause feature
paused = False

# --- FPS calculation
prev_time = time.time()
fps = 0

# Main loop
while True:
    ret, frame = cap.read()
    if not ret:
        break
    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb)

    # --- FPS calculation
    curr_time = time.time()
    fps = 1 / (max(1e-6, curr_time - prev_time))
    prev_time = curr_time

    index_tip = None
    if results and getattr(results, "multi_hand_landmarks", None):
        for i, hand_landmarks in enumerate(results.multi_hand_landmarks):
            index_tip = np.array([int(hand_landmarks.landmark[8].x*w), int(hand_landmarks.landmark[8].y*h)])
            break

    # ---------------- Menus ----------------
    if menu_stage in ["mode", "difficulty", "scorelimit"]:
        frame[:] = bg_color
        draw_landmarks(frame, results)
        hover_btn = None
        if menu_stage == "mode":
            buttons, positions = start_menu(frame)
        elif menu_stage == "difficulty":
            buttons, positions = difficulty_menu(frame)
        else:
            buttons, positions = scorelimit_menu(frame)

        if index_tip is not None:
            hover_btn = check_hover(index_tip, buttons, positions)

        draw_centered_buttons(frame, buttons, hover_btn, y_start=320)

        # --- Easier tap detection ---
        if index_tip is not None and hover_btn is not None:
            current_time = time.time()
            if current_time - last_tap_time > tap_cooldown:
                if prev_y is not None and (index_tip[1] - prev_y) > 15:  # easier press
                    last_tap_time = current_time
                    if menu_stage == "mode":
                        game_mode = "pvp" if hover_btn == "1v1" else "pvai"
                        menu_stage = "difficulty" if game_mode == "pvai" else "scorelimit"
                    elif menu_stage == "difficulty":
                        difficulty = hover_btn
                        if difficulty == "Easy":
                            paddle_speed_ai, ai_random = 5, 60
                        elif difficulty == "Medium":
                            paddle_speed_ai, ai_random = 7, 30
                        else:
                            paddle_speed_ai, ai_random = 10, 10
                        menu_stage = "scorelimit"
                    elif menu_stage == "scorelimit":
                        if hover_btn == "First to 3": winning_score = 3
                        elif hover_btn == "First to 5": winning_score = 5
                        elif hover_btn == "First to 10": winning_score = 10
                        score1, score2 = 0, 0
                        menu_stage = "play"

        prev_y = index_tip[1] if index_tip is not None else prev_y
        draw_fps(frame, fps)
        cv2.imshow("Hand Pong", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == 27:
            break
        continue

    # ---------------- Win Screen ----------------
    if menu_stage == "win":
        # update highscores
        if game_mode == "pvp":
            if score1 > high_score1:
                high_score1 = score1
            if score2 > high_score2:
                high_score2 = score2
        else:
            if score1 > high_score1:
                high_score1 = score1

        cv2.putText(frame, f"{winner} WINS!", (w//2 - 400, h//2),
                    cv2.FONT_HERSHEY_SIMPLEX, 3, (0,255,255), 8)
        cv2.putText(frame, "Returning to menu...", (w//2 - 300, h//2 + 100),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255,255,255), 4)
        cv2.putText(frame, f"Highscore P1: {high_score1}", (w//2 - 300, h//2 + 180),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,255), 3)
        if game_mode == "pvp":
            cv2.putText(frame, f"Highscore P2: {high_score2}", (w//2 + 50, h//2 + 180),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,255), 3)
        draw_fps(frame, fps)
        if time.time() - win_time > 3:
            score1 = score2 = 0
            ball_pos = np.array([640.0, 360.0], dtype=float)
            ball_vel = np.array([7.0, 5.0], dtype=float)
            menu_stage = "mode"
            winner = None
        cv2.imshow("Hand Pong", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == 27:
            break
        continue

    # --- Pause feature
    key = cv2.waitKey(1) & 0xFF
    if key == ord('p'):
        paused = not paused
    if paused:
        cv2.putText(frame, "PAUSED", (w//2 - 200, h//2), cv2.FONT_HERSHEY_SIMPLEX, 3, (0,0,255), 8)
        draw_fps(frame, fps)
        cv2.imshow("Hand Pong", frame)
        continue
    if key == 27:
        break

    # ---------------- Gameplay ----------------
    hover_back = False
    back_btn_coords = draw_go_back_btn(frame, False)
    if index_tip is not None:
        x1, y1, x2, y2 = back_btn_coords
        if x1 < index_tip[0] < x2 and y1 < index_tip[1] < y2:
            hover_back = True
            draw_go_back_btn(frame, True)
            current_time = time.time()
            if current_time - last_tap_time > tap_cooldown:
                if prev_y is not None and (index_tip[1] - prev_y) > 15:  # easier tap
                    last_tap_time = current_time
                    menu_stage = "mode"
                    score1, score2 = 0, 0
                    ball_pos = np.array([640.0, 360.0], dtype=float)
                    ball_vel = np.array([7.0, 5.0], dtype=float)
                    continue

    # Paddle & ball movement
    target_paddle1_y, target_paddle2_y = paddle1_y, paddle2_y
    if results and getattr(results, "multi_hand_landmarks", None):
        for i, hand_landmarks in enumerate(results.multi_hand_landmarks):
            index_tip_y = int(hand_landmarks.landmark[8].y * h)
            if game_mode == "pvp":
                if i == 0:
                    target_paddle1_y = index_tip_y - paddle_h // 2
                elif i == 1:
                    target_paddle2_y = index_tip_y - paddle_h // 2
            else:
                target_paddle1_y = index_tip_y - paddle_h // 2

    paddle1_y = int(paddle1_y + (target_paddle1_y - paddle1_y) * smooth_factor)
    paddle2_y = int(paddle2_y + (target_paddle2_y - paddle2_y) * smooth_factor)
    paddle1_y = max(0, min(paddle1_y, h - paddle_h))
    paddle2_y = max(0, min(paddle2_y, h - paddle_h))

    if game_mode == "pvai" and ball_pos[0] > w // 2:
        target_y = ball_pos[1] + random.randint(-ai_random, ai_random)
        center_paddle2 = paddle2_y + paddle_h // 2
        if center_paddle2 < target_y:
            paddle2_y += min(paddle_speed_ai, target_y - center_paddle2)
        else:
            paddle2_y -= min(paddle_speed_ai, center_paddle2 - target_y)
        paddle2_y = max(0, min(paddle2_y, h - paddle_h))

    ball_pos += ball_vel

    # --- Ball trail
    ball_trail.append(tuple(ball_pos.astype(int)))
    if len(ball_trail) > 15:
        ball_trail.pop(0)

    if ball_pos[1] - ball_radius < 0 or ball_pos[1] + ball_radius > h:
        ball_vel[1] *= -1
        play_sound(hit_sound)

    if (paddle1_x < ball_pos[0] - ball_radius < paddle1_x + paddle_w) and (paddle1_y < ball_pos[1] < paddle1_y + paddle_h):
        ball_vel[0] *= -1
        ball_vel *= 1.05
        play_sound(hit_sound)
    if (paddle2_x - paddle_w < ball_pos[0] + ball_radius < paddle2_x) and (paddle2_y < ball_pos[1] < paddle2_y + paddle_h):
        ball_vel[0] *= -1
        ball_vel *= 1.05
        play_sound(hit_sound)

    ball_vel[0] = max(-max_speed, min(max_speed, ball_vel[0]))
    ball_vel[1] = max(-max_speed, min(max_speed, ball_vel[1]))

    # Left out -> point for P2
    if ball_pos[0] - ball_radius < 0:
        score2 += 1
        if score2 >= winning_score:
            winner = "Player 2" if game_mode == "pvp" else "Computer"
            menu_stage = "win"
            win_time = time.time()
        else:
            ball_pos = np.array([640.0, 360.0], dtype=float)
            ball_vel = np.array([7.0 * random.choice([-1, 1]), 5.0], dtype=float)
        play_sound(score_sound)
        time.sleep(0.2)

    # Right out -> point for P1
    if ball_pos[0] + ball_radius > w:
        score1 += 1
        if score1 >= winning_score:
            winner = "Player 1"
            menu_stage = "win"
            win_time = time.time()
        else:
            ball_pos = np.array([640.0, 360.0], dtype=float)
            ball_vel = np.array([7.0 * random.choice([-1, 1]), 5.0], dtype=float)
        play_sound(score_sound)
        time.sleep(0.2)

    # Draw
    frame[:] = bg_color
    for i in range(0, h, 40):
        cv2.line(frame, (w//2, i), (w//2, i+20), (255,255,255), 3)

    cv2.rectangle(frame, (int(paddle1_x), int(paddle1_y)), (int(paddle1_x + paddle_w), int(paddle1_y + paddle_h)), paddle_color1, -1)
    cv2.rectangle(frame, (int(paddle2_x - paddle_w), int(paddle2_y)), (int(paddle2_x), int(paddle2_y + paddle_h)), paddle_color2, -1)

    # --- Ball trail (fading)
    for i, pos in enumerate(ball_trail):
        alpha = (i + 1) / len(ball_trail)
        # approximate fade by scaling green channel
        green_val = int(255 * alpha)
        color = (0, green_val, 0)
        cv2.circle(frame, pos, ball_radius//2, color, -1)

    cv2.circle(frame, (int(ball_pos[0]), int(ball_pos[1])), ball_radius, ball_color, -1)
    cv2.putText(frame, f"{score1}", (w//2 - 200, 80), cv2.FONT_HERSHEY_SIMPLEX, 2, text_color, 5)
    cv2.putText(frame, f"{score2}", (w//2 + 120, 80), cv2.FONT_HERSHEY_SIMPLEX, 2, text_color, 5)

    # Center "Playing to: {winning_score}" at the bottom
    text = f"Playing to: {winning_score}"
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 1
    thickness = 3
    (text_width, text_height), _ = cv2.getTextSize(text, font, font_scale, thickness)
    text_x = (w - text_width) // 2
    text_y = h - 30
    cv2.putText(frame, text, (text_x, text_y), font, font_scale, (200,255,200), thickness)

    draw_go_back_btn(frame, hover_back)
    draw_landmarks(frame, results)
    draw_fps(frame, fps)

    cv2.imshow("Hand Pong", frame)

    # update prev_y for tap detection (do it at end so we compare frames)
    prev_y = index_tip[1] if index_tip is not None else prev_y

    # Allow immediate quit with ESC
    if cv2.waitKey(1) & 0xFF == 27:
        break

# Save highscores
with open(highscore_file, "w") as f:
    f.write(f"{high_score1}\n{high_score2}\n")

cap.release()
cv2.destroyAllWindows()
pygame.quit()
