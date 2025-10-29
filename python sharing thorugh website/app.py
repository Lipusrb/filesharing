import os
import random
import string
import time 
import threading

from flask import Flask,request,send_file,render_template

app = Flask(__name__)

#Configurations

UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER,exist_ok=True)
app.config['MAX_CONTENT_LENGTH'] = 25 * 1024 * 2024 # MAX 25MB
LINK_EXPIRY = 10*60 #10 MINS AFTER THE LINK EXPIRE

#WE WILL STORE
#{
#   'path':
#   'time'}

file_link = {}

def generate_random_string(length=8):
    """Generate random ID for each file link"""
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

@app.route('/',methods = ['GET','POST'])
def home():
    if request.method == 'POST':
        if 'file' not in request.files:
            return render_template('index.html',link = None, error = 'no_file_found')
        file = request.files['file']

        #save file
        filename = file.filename
        filepath = os.path.join(UPLOAD_FOLDER,filename)
        file.save(filepath)

        random_id = generate_random_string()

        file_link[random_id] = {
            'path':filepath,
            'time':time.time()
        }

        share_link = request.host_url + random_id
        return render_template('index.html',link=share_link,error=None)
    return render_template('index.html')
    
@app.route("/<random_id>")    
def download(random_id):
    get_file = file_link.get(random_id)

    if not get_file:
        return'invalid/link expired'
    return send_file(get_file['path'],as_attachment=True)

def cleanup_expired_files():
    """Periodically remove files older than LINK_EXPIRY"""
    while True:
        now = time.time()
        expired_keys = []
        for key, info in list(file_link.items()):
            if now - info["time"] > LINK_EXPIRY:
                # Delete the file
                try:
                    os.remove(info["path"])
                except FileNotFoundError:
                    pass
                expired_keys.append(key)

        # Remove expired entries
        for key in expired_keys:
            del file_link[key]

        time.sleep(60)  # Check every 60 seconds

# Start background thread for cleaning expired files
threading.Thread(target=cleanup_expired_files, daemon=True).start()

if __name__ == '__main__':
    app.run(debug=True)