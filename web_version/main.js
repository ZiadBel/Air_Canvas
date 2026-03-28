const videoElement = document.getElementsByClassName('input_video')[0];
const canvasElement = document.getElementsByClassName('output_canvas')[0];
const canvasCtx = canvasElement.getContext('2d');
const loader = document.getElementById('loader');
const fpsDisplay = document.getElementById('fps-counter');
const modeIndicator = document.getElementById('mode-indicator');
const toolBtns = document.querySelectorAll('.tool-btn');

// App State
let canvasW, canvasH;
let currentColorIndex = 0;
let lastPoint = null;
let currentMode = 'NONE';
let selectionCooldown = 0;

const COLORS = ['#0000FF', '#00FF00', '#FF0000', '#FF00FF', '#000000'];

// Persistent Drawing Canvas
const drawingCanvas = document.createElement('canvas');
const drawingCtx = drawingCanvas.getContext('2d');

// UI Handlers
toolBtns.forEach((btn, index) => {
    btn.addEventListener('click', () => selectTool(index));
});

function selectTool(index) {
    if (index === 5) {
        clearCanvas();
        return;
    }
    currentColorIndex = index;
    toolBtns.forEach((b, i) => {
        b.classList.toggle('active', i === index);
    });
}

function clearCanvas() {
    drawingCtx.clearRect(0, 0, drawingCanvas.width, drawingCanvas.height);
}

// MediaPipe Hands Config
const hands = new Hands({
    locateFile: (file) => `https://cdn.jsdelivr.net/npm/@mediapipe/hands/${file}`
});

hands.setOptions({
    maxNumHands: 1,
    modelComplexity: 0, // Maximum speed
    minDetectionConfidence: 0.5,
    minTrackingConfidence: 0.5
});

hands.onResults(onResults);

// Camera Setup
const camera = new Camera(videoElement, {
    onFrame: async () => {
        await hands.send({ image: videoElement });
    },
    width: 640, // Lower resolution for even more speed
    height: 480
});

camera.start().then(() => {
    loader.style.opacity = '0';
    setTimeout(() => loader.style.display = 'none', 500);
});

// Drawing Engine logic
let lastFrameTime = performance.now();
let frameCount = 0;

function onResults(results) {
    // Resize canvas to match window
    if (canvasElement.width !== window.innerWidth || canvasElement.height !== window.innerHeight) {
        canvasElement.width = window.innerWidth;
        canvasElement.height = window.innerHeight;
        canvasW = canvasElement.width;
        canvasH = canvasElement.height;
        drawingCanvas.width = canvasW;
        drawingCanvas.height = canvasH;
    }

    // FPS Tracking
    frameCount++;
    const now = performance.now();
    if (now - lastFrameTime >= 1000) {
        fpsDisplay.innerText = `FPS: ${frameCount}`;
        frameCount = 0;
        lastFrameTime = now;
    }

    // 1. Draw Camera Feed
    canvasCtx.save();
    canvasCtx.clearRect(0, 0, canvasW, canvasH);
    canvasCtx.drawImage(results.image, 0, 0, canvasW, canvasH);
    canvasCtx.restore();

    // 2. Process Landmarks
    if (results.multiHandLandmarks && results.multiHandLandmarks.length > 0) {
        const landmarks = results.multiHandLandmarks[0];
        const ix = landmarks[8].x * canvasW;
        const iy = landmarks[8].y * canvasH;

        const indexUp = landmarks[8].y < landmarks[6].y;
        const middleUp = landmarks[12].y < landmarks[10].y;
        const ringUp = landmarks[16].y < landmarks[14].y;
        const pinkyUp = landmarks[20].y < landmarks[18].y;

        if (selectionCooldown > 0) selectionCooldown--;

        if (indexUp && middleUp && !ringUp && !pinkyUp) {
            currentMode = 'SELECTION';
            modeIndicator.innerText = 'MODE: SELECTION';
            lastPoint = null;

            if (iy < 120 && selectionCooldown === 0) {
                // Since the screen is mirrored via CSS, we need to invert landmarks[8].x 
                // to match the button's visual position (0 on left of screen)
                const mirroredX = (1 - landmarks[8].x) * canvasW;
                const btnIdx = Math.floor(mirroredX / (canvasW / 6));

                if (btnIdx >= 0 && btnIdx < 6) {
                    selectTool(btnIdx);
                    selectionCooldown = 15;
                }
            }
            drawPointer(ix, iy, '#ffffff');

        } else if (indexUp && !middleUp) {
            // DRAWING MODE
            currentMode = 'DRAWING';
            modeIndicator.innerText = 'MODE: DRAWING';

            const currentPoint = { x: ix, y: iy };
            if (iy > 120) {
                if (lastPoint) {
                    drawingCtx.beginPath();
                    drawingCtx.lineCap = 'round';
                    drawingCtx.lineJoin = 'round';

                    if (currentColorIndex === 4) {
                        drawingCtx.globalCompositeOperation = 'destination-out';
                        drawingCtx.lineWidth = 40;
                    } else {
                        drawingCtx.globalCompositeOperation = 'source-over';
                        drawingCtx.strokeStyle = COLORS[currentColorIndex];
                        drawingCtx.lineWidth = 8;
                    }

                    drawingCtx.moveTo(lastPoint.x, lastPoint.y);
                    drawingCtx.lineTo(currentPoint.x, currentPoint.y);
                    drawingCtx.stroke();
                }
                lastPoint = currentPoint;
            } else {
                lastPoint = null;
            }
            drawPointer(ix, iy, currentColorIndex === 4 ? '#ffffff' : COLORS[currentColorIndex]);
        } else {
            currentMode = 'NONE';
            modeIndicator.innerText = 'MODE: WAITING';
            lastPoint = null;
        }
    } else {
        lastPoint = null;
    }

    // 3. Composite Drawing Layer
    canvasCtx.drawImage(drawingCanvas, 0, 0);
}

function drawPointer(x, y, color) {
    canvasCtx.beginPath();
    canvasCtx.arc(x, y, 8, 0, Math.PI * 2);
    canvasCtx.fillStyle = color;
    canvasCtx.fill();
    canvasCtx.strokeStyle = 'white';
    canvasCtx.lineWidth = 2;
    canvasCtx.stroke();
}

// Fullscreen
window.addEventListener('dblclick', () => {
    if (!document.fullscreenElement) document.documentElement.requestFullscreen();
    else if (document.exitFullscreen) document.exitFullscreen();
});
