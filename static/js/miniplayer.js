// Global Audio Player Script

let currentSong = null;
let audioPlayer = null;

function playSong(songName, fileUrl) {
    if (audioPlayer) {
        audioPlayer.unload();  // Stop the current song
    }

    // Set up the new song
    audioPlayer = new Howl({
        src: [fileUrl],
        html5: true,
        onplay: () => {
            document.getElementById('mini-player').style.display = 'block';
            updateMiniPlayer(songName);
        },
        onpause: () => {
            document.getElementById('play-btn').style.display = 'inline';
            document.getElementById('pause-btn').style.display = 'none';
        },
        onend: () => {
            document.getElementById('play-btn').style.display = 'inline';
            document.getElementById('pause-btn').style.display = 'none';
        }
    });

    currentSong = fileUrl;  // Update the current song
    audioPlayer.play();     // Play the new song
}

function updateMiniPlayer(songName) {
    document.getElementById('mini-song-name').textContent = songName;
    document.getElementById('play-btn').style.display = 'none';
    document.getElementById('pause-btn').style.display = 'inline';
}

// Event Listeners for Mini Player Controls
document.getElementById('play-btn').addEventListener('click', () => {
    if (audioPlayer) audioPlayer.play();
});
document.getElementById('pause-btn').addEventListener('click', () => {
    if (audioPlayer) audioPlayer.pause();
});
document.getElementById('stop-btn').addEventListener('click', () => {
    if (audioPlayer) audioPlayer.stop();
    document.getElementById('mini-player').style.display = 'none';
});