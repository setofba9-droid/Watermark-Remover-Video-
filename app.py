from flask import Flask, render_template, request, redirect, url_for, send_from_directory, flash
import os
import replicate
import uuid
import time

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET", "change-me")  # for flash messages
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# IMPORTANT: put your Replicate API token in environment variable REPLICATE_API_TOKEN.
# Do NOT hardcode your token in the file for security. Example (Linux/Mac):
# export REPLICATE_API_TOKEN='your_token_here'
REPLICATE_API_TOKEN = os.environ.get("REPLICATE_API_TOKEN")
if not REPLICATE_API_TOKEN:
    # we don't raise here so the app can start; but any processing will fail with helpful message.
    print("Warning: REPLICATE_API_TOKEN is not set. Set it in environment before processing.")

client = replicate.Client(api_token=REPLICATE_API_TOKEN) if REPLICATE_API_TOKEN else None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
def process():
    # Accept either a URL (link) or an uploaded file. Priority: uploaded file.
    uploaded = request.files.get('video_file')
    video_url = request.form.get('video_url', '').strip()

    if uploaded and uploaded.filename != '':
        filename = str(int(time.time())) + "_" + uploaded.filename
        path = os.path.join(UPLOAD_FOLDER, filename)
        uploaded.save(path)
        source = ("file", path)
    elif video_url:
        source = ("url", video_url)
    else:
        flash("Please provide a video file or a video URL.")
        return redirect(url_for('index'))

    # Simulate processing / or call Replicate model
    # 👇 Here is the place to integrate the Replicate model (video inpainting)
    # Example usage (may vary per model): model = client.models.get("anotherjesse/video-inpainting")
    # output = model.predict(video=open(path,"rb"))  # or video=video_url
    # The model's response may be a URL, a list, or a dict; handle accordingly.
    if client is None:
        # Simulation path (no API key provided) - return original link or uploaded file path
        if source[0] == "file":
            # For local display we will serve the uploaded file directly as "processed"
            processed_path = source[1]
            processed_url = url_for('uploaded_file', filename=os.path.basename(processed_path))
        else:
            processed_url = video_url
        # Wait a short time to simulate processing
        time.sleep(2)
        return render_template('result.html', video_url=processed_url, message="(Simulated result - missing API key)")
    else:
        try:
            model = client.models.get("anotherjesse/video-inpainting")
            if source[0] == "file":
                with open(source[1], "rb") as fh:
                    output = model.predict(video=fh)
            else:
                # if model accepts a url parameter; adjust param name per model docs
                output = model.predict(video=video_url)
            # Interpret output - many models may return a URL string
            processed_url = None
            if isinstance(output, str):
                processed_url = output
            elif isinstance(output, (list, tuple)) and len(output) > 0 and isinstance(output[0], str):
                processed_url = output[0]
            elif isinstance(output, dict) and "url" in output:
                processed_url = output["url"]
            else:
                # Fallback: attempt to stringify
                processed_url = str(output)
            return render_template('result.html', video_url=processed_url, message="Processed by Replicate model")
        except Exception as e:
            # On error, show message and simulation fallback
            flash(f"Processing failed: {e}. Showing simulation fallback.")
            if source[0] == "file":
                processed_path = source[1]
                processed_url = url_for('uploaded_file', filename=os.path.basename(processed_path))
            else:
                processed_url = video_url
            return render_template('result.html', video_url=processed_url, message="(Fallback result)")

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
