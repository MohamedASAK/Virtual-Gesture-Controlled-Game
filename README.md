# Virtual Gesture-Controlled Hand Pong Game

This project is a gesture-controlled Pong game using computer vision and hand tracking. Players control paddles using their hands detected via webcam. The game supports both player-vs-player and player-vs-computer modes.

## Features

- Hand tracking using MediaPipe and OpenCV
- Paddle control via hand gestures
- Multiple game modes: 1v1 and 1vPC (AI)
- Difficulty selection for AI
- Sound effects for hits and scores (requires `hit.mp3` and `score.mp3`)
- Highscore tracking in `highscores.txt`
- Pause and menu navigation via gestures

## Requirements

- Python 3.x
- OpenCV (`cv2`)
- MediaPipe
- NumPy
- Pygame

Install dependencies with:

```sh
pip install opencv-python mediapipe numpy pygame
```

## How to Run

1. Ensure your webcam is connected.
2. Place `app.py`, `highscores.txt`, `hit.mp3`, and `score.mp3` in the same directory.
3. Run the game:

```sh
python app.py
```

## Controls

- Use your hand to control the paddle.
- Tap menu buttons by moving your index finger down over them.
- Press `P` to pause/unpause.
- Press `ESC` to quit.

## Files

- [`app.py`](app.py): Main game code.
- [`highscores.txt`](highscores.txt): Stores high scores.
- `hit.mp3`, `score.mp3`: Sound effects.

## License

This project is for educational purposes.