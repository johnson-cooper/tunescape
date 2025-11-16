document.addEventListener('DOMContentLoaded', function() {
    var playButton = document.getElementById('playPause');
    var songId = [playCount]; // This should be replaced with the actual song ID

    // Optionally clear sessionStorage on every page load if needed
    sessionStorage.removeItem('hasPlayed_' + songId);

    // Function to increment play count
    function incrementPlayCount() {
        var xhr = new XMLHttpRequest();
        xhr.open('POST', '/increment_play_count/' + songId, true);
        xhr.setRequestHeader('Content-Type', 'application/x-www-form-urlencoded');
        xhr.send('action=increment_play_count');
    }

    if (playButton) {
        playButton.addEventListener('click', function() {
            var playState = sessionStorage.getItem('hasPlayed_' + songId);

            if (!playState) {
                // Increment play count if it hasn't been incremented yet
                incrementPlayCount();
                // Set the flag in session storage
                sessionStorage.setItem('hasPlayed_' + songId, 'true');
            }
        });
    }
});

