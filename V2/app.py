import os
import secrets
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
from forensic_mvp import AuthenticityScorer, generate_ela, DualStreamForensicNet
import torch
from torchvision import transforms
from PIL import Image
import base64
from io import BytesIO

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024 # 16MB max limit
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize Scorer (Global to avoid reloading per request)
scorer = AuthenticityScorer()

# Preprocessing transform matching EfficientNet expectations (approx)
preprocess = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
])

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'webp'}

def to_base64(img_pil):
    buff = BytesIO()
    img_pil.save(buff, format="JPEG")
    return base64.b64encode(buff.getvalue()).decode('utf-8')

# Feature Cache (Simple in-memory storage)
FEATURE_CACHE = {}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Unique id for this session
        analysis_id = secrets.token_hex(4)
        name, ext = os.path.splitext(filename)
        
        unique_filename = f"{name}_{analysis_id}{ext}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)
        
        try:
            # 1. Generate ELA
            ela_image = generate_ela(filepath)
            
            # 2. Prepare Tensors for Model
            img_pil = Image.open(filepath).convert('RGB')
            rgb_tensor = preprocess(img_pil).unsqueeze(0)
            ela_tensor = preprocess(ela_image).unsqueeze(0)
            
            # 3. Get Score & Extract Features
            with torch.no_grad():
                features = scorer.model.extract_features(rgb_tensor, ela_tensor)
                score = scorer.get_score(rgb_tensor, ela_tensor)
            
            # Cache features
            FEATURE_CACHE[analysis_id] = features.detach()
            
            # 4. Prepare Response (Base64)
            img_b64 = to_base64(img_pil)
            ela_b64 = to_base64(ela_image)
            
            # 5. CLEANUP: Delete files immediately
            if os.path.exists(filepath):
                os.remove(filepath)
            
            # 6. Verdict
            verdict = "REAL" if score > 50 else "FAKE"
            confidence = score if score > 50 else (100 - score)
            
            return jsonify({
                'id': analysis_id,
                'score': score,
                'verdict': verdict,
                'confidence': confidence,
                'image_url': f"data:image/jpeg;base64,{img_b64}",
                'ela_url': f"data:image/jpeg;base64,{ela_b64}"
            })
            
        except Exception as e:
            # Ensure cleanup even on error
            if os.path.exists(filepath):
                os.remove(filepath)
            return jsonify({'error': str(e)}), 500
            
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/feedback', methods=['POST'])
def feedback():
    data = request.json
    analysis_id = data.get('id')
    label = data.get('label') # 'REAL' or 'FAKE'
    
    if not analysis_id or not label:
        return jsonify({'error': 'Missing data'}), 400
        
    if analysis_id not in FEATURE_CACHE:
        return jsonify({'error': 'Session expired or invalid ID'}), 404
        
    features = FEATURE_CACHE[analysis_id]
    is_real = (label == 'REAL')
    
    # Train Model
    loss = scorer.train_on_feedback(features, is_real)
    
    # Cleanup Cache
    del FEATURE_CACHE[analysis_id]
    
    return jsonify({'success': True, 'loss': loss})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
