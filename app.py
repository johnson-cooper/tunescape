from flask import Flask, render_template, redirect, url_for, request, flash, send_from_directory, session
from flask_login import LoginManager, login_user, logout_user, current_user, login_required
from models import User, mysql
from forms import SignUpForm, SignInForm, UploadForm
from config import Config
import os
from werkzeug.utils import secure_filename
import uuid
from werkzeug.utils import secure_filename
from PIL import Image, UnidentifiedImageError
import random
import string
from urllib.parse import quote
from mutagen.mp3 import MP3

app = Flask(__name__)
app.config.from_object(Config)
mysql.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'sign_in'

@login_manager.user_loader
def load_user(user_id):
    return User.get_by_id(user_id)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/sign_up', methods=['GET', 'POST'])
def sign_up():
    form = SignUpForm()
    if form.validate_on_submit():
        user = User.create(form.username.data, form.email.data, form.password.data)
        login_user(user)
        return redirect(url_for('profile', user_id=user.id))
    return render_template('sign_up.html', form=form)

@app.route('/sign_in', methods=['GET', 'POST'])
def sign_in():
    form = SignInForm()
    if form.validate_on_submit():
        user = User.get_by_username(form.username.data)
        if user and user.check_password(form.password.data):
            login_user(user)
            session['user_id'] = user.id # Store user ID in session
            return redirect(url_for('profile', user_id=user.id))
        flash('Invalid username or password')
    return render_template('sign_in.html', form=form)

@app.route('/sign_out')
@login_required
def sign_out():
    logout_user()
    return redirect(url_for('feed'))


# Define allowed file types and max sizes
ALLOWED_EXTENSIONS = {'mp3'}
ALLOWED_IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

def allowed_file(filename, allowed_extensions):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions

def file_size_check(file):
    file.seek(0, os.SEEK_END)
    file_length = file.tell()
    file.seek(0)  # Reset file pointer to beginning
    return file_length <= MAX_FILE_SIZE

@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    form = UploadForm()
    
    if form.validate_on_submit():
        file = form.file.data
        song_name = form.song_name.data
        artwork = form.artwork.data
        description = form.description.data  # Get the description data
        
        # Validate main file
        if file and allowed_file(file.filename, ALLOWED_EXTENSIONS):
            if not file_size_check(file):
                flash('File size exceeds 10 MB limit')
                return redirect(request.url)
            
            original_filename = secure_filename(file.filename)
            unique_filename = str(uuid.uuid4()) + "_" + original_filename
            file_path = os.path.join('static', 'uploads', unique_filename)
            file.save(file_path)
        else:
            flash('Invalid file type or file size exceeds 10 MB limit')
            return redirect(request.url)
        
        # Validate and process artwork
        artwork_filename = None
        if artwork and allowed_file(artwork.filename, ALLOWED_IMAGE_EXTENSIONS):
            if not file_size_check(artwork):
                flash('Artwork file size exceeds 10 MB limit')
                return redirect(request.url)
            
            try:
                # Ensure the artwork is an image
                image = Image.open(artwork)
                image.verify()  # Verify that it is an image
                image = Image.open(artwork)  # Re-open for resizing
                image = image.resize((500, 500))  # Resize to 500x500 pixels
                
                artwork_filename = str(uuid.uuid4()) + "_" + secure_filename(artwork.filename)
                artworks_dir = os.path.join('static', 'artworks')
                if not os.path.exists(artworks_dir):
                    os.makedirs(artworks_dir)
                artwork_path = os.path.join(artworks_dir, artwork_filename)
                image.save(artwork_path)
            except (IOError, SyntaxError) as e:
                flash(f'Invalid artwork file: {e}')
                return redirect(request.url)
        elif artwork:
            flash('Invalid artwork file type or file size exceeds 10 MB limit')
            return redirect(request.url)
        
        # Save file metadata to the database
        try:
            cur = mysql.connection.cursor()
            cur.execute("INSERT INTO uploads (user_id, original_filename, filename, song_name, artwork_filename, description) VALUES (%s, %s, %s, %s, %s, %s)", 
                        (current_user.id, original_filename, unique_filename, song_name, artwork_filename, description))
            mysql.connection.commit()
            flash('File uploaded successfully')
        except Exception as e:
            flash(f'An error occurred while saving to the database: {e}')
        
        return redirect(url_for('profile', user_id=current_user.id))
    
    return render_template('upload.html', form=form, user=current_user)

@app.route('/profile', defaults={'user_id': None})
@app.route('/profile/<int:user_id>')
def profile(user_id):
    if user_id is None:
        if current_user.is_authenticated:
            user_id = current_user.id
        else:
            flash("You need to log in to view your profile.")
            return redirect(url_for('sign_in'))
    
    # Fetch user details
    user = User.get_by_id(user_id)
    if user is None:
        flash("User not found.")
        return redirect(url_for('feed'))

    cur = mysql.connection.cursor()
    
    # Fetch the user's uploads
    cur.execute("SELECT song_name, id, artwork_filename FROM uploads WHERE user_id = %s", (user_id,))
    uploads = cur.fetchall()

    # Fetch the liked songs for the user
    cur.execute("""
        SELECT u.song_name, u.id, u.artwork_filename
        FROM uploads u
        JOIN user_likes l ON u.id = l.song_id
        WHERE l.user_id = %s
    """, (user_id,))
    liked_songs = cur.fetchall()
    
    # Check if the current user is following the profile user
    is_following = False
    if current_user.is_authenticated:
        cur.execute("""
            SELECT 1 FROM followers 
            WHERE follower_id = %s AND followed_id = %s
        """, (current_user.id, user_id))
        is_following = cur.fetchone() is not None

    # Fetch the follower count
    cur.execute("""
        SELECT COUNT(*) FROM followers
        WHERE followed_id = %s
    """, (user_id,))
    follower_count = cur.fetchone()[0]

    # Fetch the list of followers
    cur.execute("""
        SELECT u.id, u.username, u.profile_picture
        FROM users u
        JOIN followers f ON u.id = f.follower_id
        WHERE f.followed_id = %s
    """, (user_id,))
    followers = cur.fetchall()

     # Fetch the list of users the profile user is following
    cur.execute("""
        SELECT u.id, u.username, u.profile_picture
        FROM users u
        JOIN followers f ON u.id = f.followed_id
        WHERE f.follower_id = %s
    """, (user_id,))
    following = cur.fetchall()

    # Debug output
    print("Followers:", followers)
    print("Following:", following)

    return render_template('profile.html', 
                           user=user, 
                           uploads=uploads, 
                           liked_songs=liked_songs, 
                           is_following=is_following, 
                           follower_count=follower_count, 
                           followers=followers,
                           following=following)





@app.route('/feed')
def feed():
    cur = mysql.connection.cursor()
    cur.execute("SELECT u.username, up.song_name, up.upload_date, up.artwork_filename, up.id FROM uploads up JOIN users u ON up.user_id = u.id ORDER BY up.upload_date DESC")
    uploads = cur.fetchall()
    return render_template('feed.html', uploads=uploads)

@app.route('/delete_upload', methods=['POST'])
@login_required
def delete_upload():
    song_name = request.form.get('song_name')
    id = request.form.get('id')
    print(f"Received delete request with song_name: {song_name} and id: {id}")

    if not id:
        flash('No song specified for deletion')
        return redirect(url_for('profile', user_id=current_user.id))

    try:
        cur = mysql.connection.cursor()

        # Fetch the filename and artwork_filename using the 'id' column
        cur.execute("SELECT filename, artwork_filename FROM uploads WHERE id = %s AND user_id = %s", (id, current_user.id))
        upload = cur.fetchone()

        if upload:
            filename, artwork_filename = upload

            # Remove likes associated with the track
            cur.execute("DELETE FROM user_likes WHERE song_id = %s", (id,))

            # Delete the main file
            if filename:
                file_path = os.path.join('static', 'uploads', filename)
                if os.path.exists(file_path):
                    os.remove(file_path)

            # Delete the artwork file if it exists
            if artwork_filename:
                artwork_path = os.path.join('static', 'artworks', artwork_filename)
                if os.path.exists(artwork_path):
                    os.remove(artwork_path)

            # Delete the record from the database
            cur.execute("DELETE FROM uploads WHERE id = %s AND user_id = %s", (id, current_user.id))
            mysql.connection.commit()  # Ensure the commit is here
            flash('File and associated artwork deleted successfully')
        else:
            flash('File not found or you do not have permission to delete it')
    except Exception as e:
        mysql.connection.rollback()  # Rollback in case of error
        print(f'Error: {e}')
        flash('An error occurred while deleting the file')
    
    return redirect(url_for('profile', user_id=current_user.id))


@app.route('/song/<int:song_id>')
def song_details(song_id):
    try:
        cur = mysql.connection.cursor()
        
        # Fetch song details
        cur.execute("""
            SELECT u.username, up.user_id, up.original_filename, up.filename, up.song_name, up.artwork_filename, up.description, up.play_count, up.likes
            FROM uploads up
            JOIN users u ON up.user_id = u.id
            WHERE up.id = %s
        """, (song_id,))
        
        upload = cur.fetchone()
        
        if upload:
            username, user_id, original_filename, filename, song_name, artwork_filename, description, play_count, likes = upload
            file_url = url_for('static', filename='uploads/' + filename)
            artwork_url = url_for('static', filename='artworks/' + artwork_filename) if artwork_filename else None

            # Check if the song is liked by the user (implement logic here)
            is_liked = False
            if user_id:
                cur.execute("SELECT 1 FROM user_likes WHERE user_id = %s AND song_id = %s", (user_id, song_id))
                is_liked = cur.fetchone() is not None

            return render_template('song_details.html', 
                                   song_name=song_name, 
                                   artwork_url=artwork_url, 
                                   file_url=file_url, 
                                   description=description, 
                                   user_id=user_id,
                                   username=username,
                                   play_count=play_count,
                                   song_id=song_id,
                                   likes=likes,
                                   is_liked=bool(is_liked))
        else:
            flash('Song not found')
            return redirect(url_for('profile'))  # Redirecting to a default page
    except Exception as e:
        flash(f'An error occurred: {e}')
        return redirect(url_for('profile'))  # Redirecting to a default page
    

@app.route('/increment_play_count/<int:song_id>', methods=['POST'])
def increment_play_count(song_id):
    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            UPDATE uploads
            SET play_count = play_count + 1
            WHERE id = %s
        """, (song_id,))
        mysql.connection.commit()
        return '', 204  # No content response
    except Exception as e:
        return str(e), 500  # Internal Server Error

    



@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    user = current_user
    
    if request.method == 'POST':
        profile_picture = request.files.get('profile_picture')
        description = request.form.get('description')
        
        if profile_picture:
            # Check file extension
            file_extension = secure_filename(profile_picture.filename).split('.')[-1].lower()
            if file_extension not in ['jpg', 'jpeg', 'png', 'gif']:
                flash('Only JPG, PNG, and GIF files are allowed')
                return redirect(url_for('edit_profile'))
            
            # Generate a unique filename using UUID
            unique_filename = str(uuid.uuid4())
            picture_filename = f"{unique_filename}.{file_extension}"
            picture_path = os.path.join('static/profile_pictures', picture_filename)
            
            # Check if the user already has a profile picture
            if user.profile_picture:
                old_picture_path = os.path.join('static/profile_pictures', user.profile_picture)
                
                # Remove the old profile picture from the server
                if os.path.exists(old_picture_path):
                    os.remove(old_picture_path)
            
            # Save the new profile picture
            profile_picture.save(picture_path)
            
            # Verify and resize the image using PIL
            try:
                with Image.open(picture_path) as img:
                    img.verify()  # Verify that it is an image
                    img = Image.open(picture_path)  # Reopen the image for resizing
                    img = img.resize((500, 500))  # Resize to 500x500 pixels
                    img.save(picture_path)  # Save the resized image
            except UnidentifiedImageError:
                flash('The uploaded file is not a valid image')
                os.remove(picture_path)  # Remove the invalid image file
                return redirect(url_for('edit_profile'))
            except Exception as e:
                flash(f'Error processing the profile picture: {e}')
                os.remove(picture_path)  # Remove the problematic image file
                return redirect(url_for('edit_profile'))
            
            user.profile_picture = picture_filename
        
        # Update the user's description
        if description:
            user.description = description
        
        # Save the changes to the database
        user.save()
        
        flash('Profile updated successfully!')
        return redirect(url_for('profile', user_id=user.id))
    
    return render_template('edit_profile.html', user=user)

@app.route('/like_song/<int:song_id>', methods=['POST'])
@login_required  # Ensure user is logged in before accessing this route
def like_song(song_id):
    action = request.form.get('action')

    # Get the current user's ID
    user_id = current_user.id

    try:
        cur = mysql.connection.cursor()

        if action == 'like':
            # Check if the song is already liked
            cur.execute("SELECT 1 FROM user_likes WHERE user_id = %s AND song_id = %s", (user_id, song_id))
            if not cur.fetchone():
                cur.execute("INSERT INTO user_likes (user_id, song_id) VALUES (%s, %s)", (user_id, song_id))
                cur.execute("UPDATE uploads SET likes = likes + 1 WHERE id = %s", (song_id,))
                mysql.connection.commit()
                flash('Song liked successfully!', 'success')
            else:
                flash('You have already liked this song.', 'info')

        elif action == 'unlike':
            cur.execute("DELETE FROM user_likes WHERE user_id = %s AND song_id = %s", (user_id, song_id))
            cur.execute("UPDATE uploads SET likes = likes - 1 WHERE id = %s", (song_id,))
            mysql.connection.commit()
            flash('Song unliked successfully!', 'success')

        else:
            flash('Invalid action.', 'error')

    except Exception as e:
        print(f'Error: {e}')
        flash('An error occurred. Please try again.', 'error')

    return '', 204
    
@app.route('/follow/<int:followed_id>', methods=['POST'])
@login_required
def follow_user(followed_id):
    follower_id = session.get('user_id')

    if not follower_id:
        flash('User not authenticated')
        return redirect(url_for('sign_in'))

    try:
        cur = mysql.connection.cursor()

        # Check if already following
        cur.execute("SELECT 1 FROM followers WHERE follower_id = %s AND followed_id = %s", (follower_id, followed_id))
        if cur.fetchone():
            flash('Already following this user')
            return redirect(url_for('profile', user_id=followed_id))

        # Add follower relationship
        cur.execute("INSERT INTO followers (follower_id, followed_id) VALUES (%s, %s)", (follower_id, followed_id))

        # Update follower counts
        cur.execute("UPDATE users SET follower_count = follower_count + 1 WHERE id = %s", (followed_id,))
        mysql.connection.commit()

        flash('Followed successfully')
        return redirect(url_for('profile', user_id=followed_id))
    except Exception as e:
        mysql.connection.rollback()
        flash(f'An error occurred: {e}')
        return redirect(url_for('profile', user_id=followed_id))

@app.route('/unfollow/<int:followed_id>', methods=['POST'])
@login_required
def unfollow_user(followed_id):
    follower_id = session.get('user_id')

    if not follower_id:
        flash('User not authenticated')
        return redirect(url_for('login'))

    try:
        cur = mysql.connection.cursor()

        # Check if following
        cur.execute("SELECT 1 FROM followers WHERE follower_id = %s AND followed_id = %s", (follower_id, followed_id))
        if not cur.fetchone():
            flash('Not following this user')
            return redirect(url_for('profile', user_id=followed_id))

        # Remove follower relationship
        cur.execute("DELETE FROM followers WHERE follower_id = %s AND followed_id = %s", (follower_id, followed_id))

        # Update follower counts
        cur.execute("UPDATE users SET follower_count = follower_count - 1 WHERE id = %s", (followed_id,))
        mysql.connection.commit()

        flash('Unfollowed successfully')
        return redirect(url_for('profile', user_id=followed_id))
    except Exception as e:
        mysql.connection.rollback()
        flash(f'An error occurred: {e}')
        return redirect(url_for('profile', user_id=followed_id))

@app.route('/search', methods=['GET'])
def search():
    query = request.args.get('query', '')

    # Initialize empty lists for results
    song_results = []
    user_results = []

    if query:
        cur = mysql.connection.cursor()

        # Search for songs
        cur.execute("""
            SELECT u.username, up.song_name, up.upload_date, up.artwork_filename, up.id
            FROM uploads up
            JOIN users u ON up.user_id = u.id
            WHERE up.song_name LIKE %s
            ORDER BY up.upload_date DESC
        """, ('%' + query + '%',))
        song_results = cur.fetchall()

        # Search for users
        cur.execute("""
            SELECT id, username, profile_picture
            FROM users
            WHERE username LIKE %s
        """, ('%' + query + '%',))
        user_results = cur.fetchall()

    return render_template('search_results.html', song_results=song_results, user_results=user_results, query=query)





if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
