document.addEventListener('DOMContentLoaded', function() {
    var likeButton = document.getElementById('like');
    
    var songId = playCount; // Assuming songId is stored in playCount
    var liked = is_liked; // Use the variable passed from Flask
    var likeUpdate = initialLikes; // Use the initialLikes passed from Flask

    if (likeButton) {
        // Set initial button text based on liked status
        likeButton.textContent = liked ? 'Unlike' : 'Like';
        
        likeButton.addEventListener('click', function() {
            var xhr = new XMLHttpRequest();
            var action = liked ? 'unlike' : 'like'; // Determine action based on current state
            xhr.open('POST', '/like_song/' + songId, true);
            xhr.setRequestHeader('Content-Type', 'application/x-www-form-urlencoded');
            xhr.send('action=' + action); // Send the action to the server

            xhr.onload = function() {
                if (xhr.status === 204) {
                    // Successfully toggled the like status
                    likeUpdate = liked ? likeUpdate - 1 : likeUpdate + 1; // Update likeUpdate variable
                    
                    liked = !liked; // Toggle the liked status
                    likeButton.textContent = liked ? 'Unlike' : 'Like'; // Update button text
                } else {
                    alert('An error occurred while toggling the like status.');
                }
            };

            xhr.onerror = function() {
                alert('An error occurred while communicating with the server.');
            };
        });
    }
});
