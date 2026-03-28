# Air Canvas Pro

A high-performance real-time hand-tracking drawing application built with Python, OpenCV, and MediaPipe.

## Features
- **Smooth Real-time Drawing**: Track your index finger to draw with high precision.
- **FPS Counter**: Real-time performance monitoring displayed on screen.
- **Optimized Rendering**: Uses frame resizing and efficient bitwise masking for stable FPS.
- **Gesture-Based UI**:
    - **Drawing Mode**: Index finger UP, Middle finger DOWN.
    - **Selection Mode**: Both Index and Middle fingers UP (hover over buttons).
- **Toolbox**:
    - **Colors**: Blue, Green, Red, Magenta.
    - **Eraser**: Rub out specific parts of your drawing.
    - **Clear All**: Reset the entire canvas instantly.

## Installation

1. Clone or download this project.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. Run the script:
   ```bash
   python main.py
   ```
2. **Select Color/Tool**: Raise both index and middle fingers and hover over the buttons at the top of the screen.
3. **Draw**: Raise only your index finger and move it across the screen.
4. **Exit**: Press 'q' to quit.

## Troubleshooting
- Ensure your webcam is not in use by another app.
- Good lighting and a plain background help MediaPipe track your hand more accurately.
