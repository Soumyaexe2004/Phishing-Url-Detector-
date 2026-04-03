# 🛡️ Phishing URL Detector

AI-powered phishing detection system using XGBoost machine learning model with trusted domain verification.

## Features

- **Machine Learning Model**: XGBoost classifier trained on URL features (length, entropy, suspicious patterns)
- **Trusted Domain Override**: Automatically identifies 500+ trusted domains (Google, Facebook, PayPal, major banks)
- **Web Application**: Flask-based REST API with web interface
- **Browser Extension**: Chrome extension for real-time URL checking

## Project Structure

```
main/
├── model1.py                  # Model training script
├── phising_web_app.py         # Flask web application
├── phishing_xgboost_model.pkl # Trained model
├── phishing_site_urls_cleaned.csv  # Training dataset
├── templates/
│   └── index.html             # Web interface
├── extension/
│   ├── manifest.json          # Extension manifest
│   ├── popup.html/js          # Extension popup
│   └── background.js          # Background service worker
└── extra files/               # Supporting utilities
```

## Setup

```bash
# Install dependencies
pip install flask flask-cors pandas numpy scikit-learn xgboost

# Train the model (optional - model already included)
python model1.py

# Start the web application
python phising_web_app.py
```

## Usage

### Web Interface
1. Run `python phising_web_app.py`
2. Open `http://localhost:5000`
3. Enter a URL to check

### API
```bash
curl -X POST http://localhost:5000/check -H "Content-Type: application/json" -d '{"url": "https://example.com"}'
```

### Browser Extension
1. Open Chrome and navigate to `chrome://extensions`
2. Enable "Developer mode"
3. Click "Load unpacked" and select the `extension/` folder

## Model Features

- URL length, special characters, digits
- Domain characteristics (subdomains, hyphens, suspicious TLDs)
- TF-IDF character n-grams (3-5)
- Trusted domain verification
- Phishing keyword detection
- URL entropy analysis

## Dataset

- Source: `phishing_site_urls_cleaned.csv`
- Contains labeled good/bad URLs for training

## User Help

### First Time Setup

After cloning the repository, follow these steps:

1. **Install Python** (if not installed): Download from python.org (Python 3.8+ recommended)

2. **Install dependencies**:
   ```bash
   pip install flask flask-cors pandas numpy scikit-learn xgboost
   ```

3. **Train the model** (if model.pkl not included):
   ```bash
   python model1.py
   ```
   This will create `phishing_xgboost_model.pkl`

4. **Run the application**:
   ```bash
   python phising_web_app.py
   ```

5. **Open in browser**: Visit `http://localhost:5000`

### Common Issues

| Error | Solution |
|-------|----------|
| `ModuleNotFoundError: No module named 'flask'` | Run `pip install flask` |
| `Model not found` | Run `python model1.py` to generate the model |
| `Port 5000 in use` | Change port in `phising_web_app.py` or kill the process |
| Extension not loading | Make sure "Developer mode" is enabled in Chrome |

### How to Use

1. **Web App**: Enter any URL in the input box and click "Check" to see if it's safe or phishing
2. **API**: Send POST request to `/check` endpoint with JSON `{"url": "example.com"}`
3. **Extension**: Click the extension icon in Chrome to check current page URL

### Retraining the Model

If you want to improve the model with new data:
1. Add URLs to `phishing_site_urls_cleaned.csv` (format: URL, Label)
2. Run `python model1.py`
3. The updated model will replace the old `phishing_xgboost_model.pkl`