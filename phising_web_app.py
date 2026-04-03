
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS 
import pickle
import pandas as pd
import numpy as np
import re
from urllib.parse import urlparse
from collections import Counter
import math

app = Flask(__name__)
CORS(app) 



# Load model
try:
    with open('phishing_xgboost_model.pkl', 'rb') as f:
        data = pickle.load(f)
    MODEL = data['model']
    TFIDF = data['tfidf']
    TRUSTED_DOMAINS = data['trusted_domains']
    print(f"✅ Model loaded! {len(TRUSTED_DOMAINS)} trusted domains")
except:
    MODEL = None
    print("❌ Model not found!")


def fix_url(url):
    """Add https if missing"""
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    return url


def get_features(url):
    """Extract features from URL"""
    f = {}
    f['url_length'] = len(url)
    f['num_dots'] = url.count('.')
    f['num_hyphens'] = url.count('-')
    f['num_underscores'] = url.count('_')
    f['num_slashes'] = url.count('/')
    f['num_questionmarks'] = url.count('?')
    f['num_equals'] = url.count('=')
    f['num_at'] = url.count('@')
    f['num_ampersands'] = url.count('&')
    f['num_digits'] = sum(c.isdigit() for c in url)
    f['num_percent'] = url.count('%')
    f['num_hash'] = url.count('#')
    f['has_https'] = 1 if 'https://' in url.lower() else 0
    f['has_http'] = 1 if 'http://' in url.lower() and 'https' not in url.lower() else 0
    
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        f['domain_length'] = len(domain)
        f['path_length'] = len(parsed.path)
        f['num_subdomains'] = domain.count('.') - 1
        f['domain_has_hyphen'] = 1 if '-' in domain else 0
        f['domain_has_digits'] = 1 if any(c.isdigit() for c in domain) else 0
    except:
        domain = ""
        f['domain_length'] = 0
        f['path_length'] = 0
        f['num_subdomains'] = 0
        f['domain_has_hyphen'] = 0
        f['domain_has_digits'] = 0
    
    f['has_ip'] = 1 if re.search(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', url) else 0
    f['suspicious_tld'] = 1 if any(x in url.lower() for x in ['.tk','.ml','.ga','.cf','.gq','.xyz']) else 0
    
    # Check trusted
    is_trusted = 0
    domain_clean = domain.replace('www.', '')
    for trusted in TRUSTED_DOMAINS:
        if domain_clean == trusted or domain_clean.endswith('.' + trusted):
            is_trusted = 1
            break
    
    f['is_trusted_domain'] = is_trusted
    f['trusted_weight_1'] = is_trusted * 100
    f['trusted_weight_2'] = is_trusted * 200
    f['trusted_weight_3'] = is_trusted * 500
    
    keywords = ['verify','account','update','secure','banking','login']
    f['has_phishing_keywords'] = sum(1 for k in keywords if k in url.lower())
    
    counts = Counter(url)
    f['url_entropy'] = -sum((c/len(url))*math.log2(c/len(url)) for c in counts.values()) if url else 0
    f['has_www'] = 1 if 'www.' in url.lower() else 0
    f['domain_to_url_ratio'] = f['domain_length']/f['url_length'] if f['url_length']>0 else 0
    
    return f


@app.route('/')
def home():
    """Home page"""
    return render_template('index.html')


@app.route('/check', methods=['POST'])
def check():
    """Check URL"""
    if not MODEL:
        return jsonify({'error': 'Model not loaded'}), 500
    
    url = request.json.get('url', '')
    if not url:
        return jsonify({'error': 'No URL provided'}), 400
    
    try:
        # Normalize
        url = fix_url(url)
        
        # Extract features
        features = pd.DataFrame([get_features(url)])
        
        # TF-IDF
        tfidf_features = TFIDF.transform([url]).toarray()
        tfidf_df = pd.DataFrame(tfidf_features, columns=[f'tfidf_{i}' for i in range(tfidf_features.shape[1])])
        X = pd.concat([features, tfidf_df], axis=1)
        
        # Predict
        pred = MODEL.predict(X)[0]
        prob = MODEL.predict_proba(X)[0]
        
        # Convert numpy types to Python types (FIX for JSON serialization)
        pred = int(pred)
        prob = [float(p) for p in prob]
        
        # Force trusted
        is_trusted = int(features.iloc[0]['is_trusted_domain'])
        if is_trusted == 1:
            result = 'SAFE'
            confidence = max(prob[0] * 100, 95.0)
        else:
            result = 'PHISHING' if pred == 1 else 'SAFE'
            confidence = prob[pred] * 100
        
        return jsonify({
            'url': url,
            'result': result,
            'confidence': round(confidence, 1)
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print("\n" + "="*60)
    print("🛡️  PHISHING URL DETECTOR")
    print("="*60)
    if MODEL:
        print(f"✅ Model loaded: {len(TRUSTED_DOMAINS):,} trusted domains")
    else:
        print("❌ Model not found! Run: python model.py")
    print("\n🌐 Server: http://localhost:5000")
    print("="*60 + "\n")
    
    app.run(debug=True, port=5000)
