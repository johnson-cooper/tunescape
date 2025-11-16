document.addEventListener('DOMContentLoaded', () => {
    const audioElement = document.getElementById('audio');
    const playPauseButton = document.getElementById('playPause');
    let audioContext;
    let analyser;
    let bufferLength;
    let dataArray;
    let timeUpdateInterval;

    // Ensure AudioContext is resumed after user interaction
    function resumeAudioContext() {
        if (audioContext) {
            audioContext.resume().then(() => {
                console.log('AudioContext resumed');
            }).catch(err => {
                console.error('Error resuming AudioContext', err);
            });
        }
    }

    // Create or resume AudioContext
    function setupAudioContext() {
        if (!audioContext) {
            audioContext = new (window.AudioContext || window.webkitAudioContext)();
            const source = audioContext.createMediaElementSource(audioElement);
            analyser = audioContext.createAnalyser();
            source.connect(analyser);
            analyser.connect(audioContext.destination);
            analyser.fftSize = 2048; // Larger FFT size for better resolution
            bufferLength = analyser.frequencyBinCount;
            dataArray = new Float32Array(bufferLength);
        }
    }

    // Play/Pause button functionality
    playPauseButton.addEventListener('click', () => {
        if (audioElement.paused) {
            resumeAudioContext(); // Ensure context is resumed
            audioElement.play();
            playPauseButton.classList.add('playing'); // Update button to show pause
            timeUpdateInterval = setInterval(updateTime, 1000); // Update every second
            drawWaveform();
        } else {
            audioElement.pause();
            playPauseButton.classList.remove('playing'); // Update button to show play
            clearInterval(timeUpdateInterval);
        }
    });

    // Volume control functionality
    document.getElementById('volume').addEventListener('input', (event) => {
        const volume = event.target.value / 100;
        audioElement.volume = volume;
    });

    // Time update function
    function updateTime() {
        const currentTime = Math.floor(audioElement.currentTime);
        const totalTime = Math.floor(audioElement.duration);
        document.getElementById('current-time').textContent = formatTime(currentTime);
        document.getElementById('total-time').textContent = formatTime(totalTime);
    }

    // Format time function
    function formatTime(seconds) {
        const minutes = Math.floor(seconds / 60);
        const secs = seconds % 60;
        return `${minutes}:${secs < 10 ? '0' : ''}${secs}`;
    }

    // Next button functionality
    document.getElementById('next').addEventListener('click', () => {
        const currentTime = audioElement.currentTime;
        audioElement.currentTime = Math.min(currentTime + 10, audioElement.duration);
    });

    // Previous button functionality
    document.getElementById('prev').addEventListener('click', () => {
        const currentTime = audioElement.currentTime;
        audioElement.currentTime = Math.max(currentTime - 10, 0);
    });

    function drawWaveform(preview = false) {
        setupAudioContext(); // Ensure context is setup
    
        // Get the canvas element
        const canvas = document.getElementById('visualizer');
        const canvasCtx = canvas.getContext('2d');
    
        const draw = () => {
            requestAnimationFrame(draw);
    
            resizeCanvas(); // Resize canvas before drawing
    
            // Fade effect based on track progress
            const progress = audioElement.currentTime / audioElement.duration;
    
            canvasCtx.clearRect(0, 0, canvas.width, canvas.height);
    
            if (preview) {
                // Draw preview bar before play
                canvasCtx.fillStyle = 'rgba(0, 255, 0, 0.2)'; // Faded green background color
                canvasCtx.fillRect(0, 0, canvas.width, canvas.height);
            } else {
                // Draw progress bar during play
                canvasCtx.fillStyle = 'rgba(0, 255, 0, 0.2)'; // Faded background color
                canvasCtx.fillRect(0, 0, canvas.width * progress, canvas.height);
            }
    
            // Draw waveform
            analyser.getFloatTimeDomainData(dataArray);
            canvasCtx.strokeStyle = 'lime'; // Line color
            canvasCtx.lineWidth = 2;
            canvasCtx.beginPath();
            const sliceWidth = canvas.width * 1.0 / bufferLength;
            let x = 0;
            for (let i = 0; i < bufferLength; i++) {
                const v = dataArray[i] * 200.0; // Scale the data
                const y = canvas.height / 2 + v;
                if (i === 0) {
                    canvasCtx.moveTo(x, y);
                } else {
                    canvasCtx.lineTo(x, y);
                }
                x += sliceWidth;
            }
            canvasCtx.lineTo(canvas.width, canvas.height / 2);
            canvasCtx.stroke();
        };
        draw();
    
        // Add click event to seek through the track
        if (!preview) {
            canvas.addEventListener('click', (event) => {
                const canvasRect = canvas.getBoundingClientRect();
                const clickX = event.clientX - canvasRect.left;
                const percent = clickX / canvas.width;
                const newTime = percent * audioElement.duration;
                audioElement.currentTime = newTime;
            });
        }
    }
    

    // Update total time display and draw preview when metadata is loaded
    audioElement.addEventListener('loadedmetadata', () => {
        document.getElementById('total-time').textContent = formatTime(Math.floor(audioElement.duration));
        drawWaveform(true); // Draw the preview line
    });

    // Load metadata and draw the preview as soon as the page is ready
    window.addEventListener('load', () => {
        if (audioElement.readyState >= 1) { // Check if metadata is already loaded
            document.getElementById('total-time').textContent = formatTime(Math.floor(audioElement.duration));
            drawWaveform(true); // Draw the preview line
        }
    });

    // Function to resize the canvas
    function resizeCanvas() {
        const canvas = document.getElementById('visualizer');
        canvas.width = canvas.clientWidth;
        canvas.height = canvas.clientHeight;
    }

    // Call resizeCanvas initially to set the correct size
    resizeCanvas();

    // Add an event listener to resize the canvas when the window is resized
    window.addEventListener('resize', resizeCanvas);

    // Start playback and setup context when the user interacts with the page
    window.addEventListener('click', resumeAudioContext);

    const visualizerContainer = document.querySelector('.visualizer-container');
    const controls = document.querySelector('.controls');

    visualizerContainer.addEventListener('mousemove', (event) => {
        const { top, height } = visualizerContainer.getBoundingClientRect();
        const mouseY = event.clientY;

        if (mouseY > top + height - 50) { // Show controls if mouse is within 50px of the bottom
            controls.classList.add('visible');
        } else {
            controls.classList.remove('visible');
        }
    });

    visualizerContainer.addEventListener('mouseleave', () => {
        controls.classList.remove('visible');
    });

    // Show controls when play button is clicked
    playPauseButton.addEventListener('click', () => {
        controls.classList.add('visible');
    });
});
