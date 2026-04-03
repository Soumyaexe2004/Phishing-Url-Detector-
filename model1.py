
import pandas as pd
import numpy as np
import re
from urllib.parse import urlparse
from collections import Counter
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, classification_report, confusion_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
import xgboost as xgb
import pickle
import warnings
warnings.filterwarnings('ignore')


# ============================================
# AUTO-EXTRACT + MANUAL TRUSTED DOMAINS
# ============================================
def extract_trusted_domains_from_dataset(df, min_occurrences=3):
    """
    Extract trusted domains + add critical domains manually
    """
    print("\n" + "="*60)
    print("BUILDING TRUSTED DOMAINS LIST")
    print("="*60)
    
    def get_domain(url):
        try:
            if not url.startswith(('http://', 'https://')):
                url = 'http://' + url
            parsed = urlparse(url)
            domain = parsed.netloc.lower().replace('www.', '')
            if ':' in domain:
                domain = domain.split(':')[0]
            
            parts = domain.split('.')
            if len(parts) >= 3 and parts[-2] in ['co', 'bank', 'gov', 'ac', 'org', 'net', 'edu']:
                return '.'.join(parts[-3:])
            elif len(parts) >= 2:
                return '.'.join(parts[-2:])
            return domain if domain else None
        except:
            return None
    
    # Extract from dataset
    good_urls = df[df['Label'] == 0]['URL']
    print(f"Extracting from {len(good_urls):,} good URLs...")
    
    domains = []
    for url in good_urls:
        domain = get_domain(url)
        if domain and '.' in domain:
            domains.append(domain)
    
    domain_counts = Counter(domains)
    trusted = [d for d, count in domain_counts.items() if count >= min_occurrences]
    
    critical_domains = [
        # Major tech
        'google.com', 'google.co.in', 'google.co.uk', 'googleapis.com',
        'facebook.com', 'facebook.', 'fbcdn.net', 'fb.com',
        'youtube.com', 'youtu.be', 'ytimg.com',
        'amazon.com', 'amazon.in', 'amazon.co.uk', 'amazonaws.com',
        'microsoft.com', 'live.com', 'outlook.com', 'office.com', 'bing.com',
        'apple.com', 'icloud.com', 'apple.', 'cdn-apple.com',
        'twitter.com', 'x.com', 'twimg.com', 't.co',
        'instagram.com', 'cdninstagram.com',
        'linkedin.com', 'licdn.com',
        'github.com', 'githubusercontent.com', 'github.io',
        'stackoverflow.com', 'stackexchange.com',
        'reddit.com', 'redditmedia.com', 'redd.it',
        'wikipedia.org', 'mediawiki.org', 'wikimedia.org',
        'wordpress.com', 'wordpress.org', 'wp.com',
        
        # Financial
        'paypal.com', 'paypal.', 'paypalobjects.com',
        'ebay.com', 'ebay.',
        'stripe.com', 'checkout.com',
        'visa.com', 'mastercard.com',
        
        # Indian Banking (ALL major banks)
        'sbi.co.in', 'sbi.bank.in', 'onlinesbi.sbi', 'onlinesbi.', 'bank.sbi',
        'icicibank.com', 'icicibank.',
        'hdfcbank.com', 'hdfcbank.',
        'axisbank.com', 'axisbank.',
        'kotakbank.com', 'kotak.com',
        'pnbindia.in', 'pnb.co.in',
        'bankofbaroda.in', 'bankofbaroda.co.in', 'bankofbaroda.com',
        'canarabank.com', 'canarabank.in',
        'unionbankofindia.co.in', 'unionbankofindia.',
        'bankofindia.co.in', 'bankofindia.',
        'indusind.com', 'indusindbank.com',
        'yesbank.in', 'yesbank.co.in',
        
        # Indian E-commerce & Payment
        'paytm.com', 'paytm.', 'paytmbank.com',
        'flipkart.com', 'flipkart.',
        'phonepe.com', 'phonepe.',
        'googlepay.com', 'gpay.com',
        'amazon.in',
        'myntra.com', 'myntra.',
        'snapdeal.com', 'snapdeal.',
        'meesho.com', 'ajio.com',
        
        # News & Media
        'nytimes.com', 'cnn.com', 'bbc.com', 'bbc.co.uk',
        'reuters.com', 'bloomberg.com', 'wsj.com',
        'theguardian.com', 'forbes.com', 'wired.com',
        
        # Education
        'edu', 'ac.in', 'ac.uk', 'mit.edu', 'stanford.edu',
        'harvard.edu', 'berkeley.edu', 'ox.ac.uk', 'cam.ac.uk',
        
        # Government
        'gov', 'gov.in', 'gov.uk', 'gov.au', 'nic.in',
        
        # Entertainment
        'netflix.com', 'netflix.', 'nflxvideo.net',
        'spotify.com', 'spotify.',
        'imdb.com', 'rottentomatoes.com',
        
        # Communication
        'zoom.us', 'zoom.', 
        'whatsapp.com', 'whatsapp.',
        'telegram.org', 'telegram.',
        'slack.com', 'slack.',
        
        # Other major sites
        'yahoo.com', 'yahoo.',
        'bing.com', 'msn.com',
        'blogspot.com', 'blogger.com',
        'medium.com', 'quora.com',
        'pinterest.com', 'pinterest.',
        'dropbox.com', 'dropbox.',
        'adobe.com', 'adobe.',
        'cloudflare.com', 'cloudflare.',
    ]
    
    # Add all critical domains
    added = 0
    for domain in critical_domains:
        if domain not in trusted:
            trusted.append(domain)
            added += 1
    
    print(f"✅ Extracted {len(domain_counts):,} unique domains from dataset")
    print(f"✅ Kept {len(trusted)-added:,} domains (≥{min_occurrences} occurrences)")
    print(f"✅ Added {added} critical domains manually")
    print(f"✅ TOTAL TRUSTED DOMAINS: {len(trusted):,}")
    
    # Show top from dataset
    top = sorted(domain_counts.items(), key=lambda x: x[1], reverse=True)[:15]
    print(f"\nTop 15 from dataset:")
    for i, (d, c) in enumerate(top, 1):
        print(f"  {i:2}. {d:<35} {c:>6,} URLs")
    
    return trusted


# ============================================
# URL FEATURE EXTRACTION (STRONGEST TRUST SIGNAL)
# ============================================
def extract_url_features(url, trusted_domains):
    """Extract features with MAXIMUM trust weighting"""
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
        f['num_subdomains'] = domain.count('.') - 1 if domain else 0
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
    
    suspicious_tlds = ['.tk', '.ml', '.ga', '.cf', '.gq', '.xyz', '.top', '.work', 
                       '.click', '.link', '.loan', '.win', '.bid', '.racing']
    f['suspicious_tld'] = 1 if any(tld in url.lower() for tld in suspicious_tlds) else 0
    
    
    is_trusted = 0
    domain_clean = domain.replace('www.', '')
    
    for trusted in trusted_domains:
        # Exact match OR subdomain match
        if domain_clean == trusted or domain_clean.endswith('.' + trusted):
            is_trusted = 1
            break
        # Partial match for major sites (e.g., 'facebook.' matches 'facebook.com')
        if '.' not in trusted and trusted in domain_clean:
            is_trusted = 1
            break
    
    
    f['is_trusted_domain'] = is_trusted
    f['trusted_weight_1'] = is_trusted * 100  # VERY STRONG
    f['trusted_weight_2'] = is_trusted * 200  # EXTREMELY STRONG
    f['trusted_weight_3'] = is_trusted * 500  # MAXIMUM STRENGTH
    
    phishing_keywords = ['verify', 'account', 'update', 'secure', 'banking', 
                         'login', 'signin', 'confirm', 'suspend', 'locked']
    f['has_phishing_keywords'] = sum(1 for keyword in phishing_keywords if keyword in url.lower())
    
    def calculate_entropy(s):
        import math
        if not s: return 0
        counts = Counter(s)
        total = len(s)
        return -sum((count/total) * math.log2(count/total) for count in counts.values())
    
    f['url_entropy'] = calculate_entropy(url)
    f['has_www'] = 1 if 'www.' in url.lower() else 0
    f['domain_to_url_ratio'] = f['domain_length'] / f['url_length'] if f['url_length'] > 0 else 0
    
    return f


def create_feature_dataframe(df, trusted_domains):
    """Create feature matrix"""
    print("\nExtracting URL features...")
    features_list = df['URL'].apply(lambda url: extract_url_features(url, trusted_domains)).tolist()
    features_df = pd.DataFrame(features_list)
    
    print("Computing TF-IDF features...")
    tfidf = TfidfVectorizer(analyzer='char', ngram_range=(3, 5), max_features=200, 
                           lowercase=True, min_df=2, max_df=0.95)
    tfidf_features = tfidf.fit_transform(df['URL']).toarray()
    tfidf_df = pd.DataFrame(tfidf_features, columns=[f'tfidf_{i}' for i in range(tfidf_features.shape[1])])
    
    final_features = pd.concat([features_df, tfidf_df], axis=1)
    print(f"Total features: {final_features.shape[1]}")
    return final_features, tfidf


def load_and_prepare_data(filepath='phishing_site_urls_cleaned.csv'):
    """Load dataset"""
    print("="*60)
    print("LOADING DATASET")
    print("="*60)
    
    df = pd.read_csv(filepath)
    print(f"\nDataset shape: {df.shape}")
    print(f"Label distribution:\n{df['Label'].value_counts()}")
    
    df['Label'] = df['Label'].map({'good': 0, 'bad': 1})
    df = df.dropna()
    return df


def train_xgboost_model(X_train, X_test, y_train, y_test):
    """Train model"""
    print("\n" + "="*60)
    print("TRAINING MODEL")
    print("="*60)
    
    model = xgb.XGBClassifier(
        n_estimators=150, max_depth=7, learning_rate=0.15,
        subsample=0.8, colsample_bytree=0.8, min_child_weight=3,
        gamma=0.2, reg_alpha=0.05, reg_lambda=0.5, scale_pos_weight=1.5,
        objective='binary:logistic', eval_metric='logloss',
        random_state=42, n_jobs=-1
    )
    
    print("\nTraining...")
    model.fit(X_train, y_train, eval_set=[(X_test, y_test)], verbose=10)
    return model


def evaluate_model(model, X_test, y_test):
    """Evaluate model"""
    print("\n" + "="*60)
    print("EVALUATION")
    print("="*60)
    
    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    prec, rec, f1, _ = precision_recall_fscore_support(y_test, y_pred, average='binary')
    
    print(f"\nAccuracy:  {acc:.4f}")
    print(f"Precision: {prec:.4f}")
    print(f"Recall:    {rec:.4f}")
    print(f"F1-Score:  {f1:.4f}")
    
    print("\n" + classification_report(y_test, y_pred, target_names=['Good URL', 'Bad URL']))


def save_model(model, tfidf, trusted_domains, filepath='phishing_xgboost_model.pkl'):
    """Save model"""
    print(f"\nSaving model...")
    with open(filepath, 'wb') as f:
        pickle.dump({'model': model, 'tfidf': tfidf, 'trusted_domains': trusted_domains}, f)
    print("✅ Saved!")


def predict_urls(urls, model, tfidf, trusted_domains):
    """Predict with trust override"""
    print("\n" + "="*60)
    print("TESTING")
    print("="*60)
    
    temp_df = pd.DataFrame({'URL': urls})
    features_list = temp_df['URL'].apply(lambda url: extract_url_features(url, trusted_domains)).tolist()
    features_df = pd.DataFrame(features_list)
    
    tfidf_features = tfidf.transform(temp_df['URL']).toarray()
    tfidf_df = pd.DataFrame(tfidf_features, columns=[f'tfidf_{i}' for i in range(tfidf_features.shape[1])])
    
    X = pd.concat([features_df, tfidf_df], axis=1)
    predictions = model.predict(X)
    probabilities = model.predict_proba(X)
    
    results = []
    for i, url in enumerate(urls):
        is_trusted = features_df.iloc[i]['is_trusted_domain']
        pred = predictions[i]
        conf = probabilities[i][pred] * 100
        
        # FORCE OVERRIDE for trusted domains
        if is_trusted == 1 and pred == 1:
            pred_label = 'good'
            confidence = max(probabilities[i][0] * 100, 95.0)  # Minimum 95% for trusted
            print(f"   ✓ TRUSTED: {url[:55]}")
        else:
            pred_label = 'bad' if pred == 1 else 'good'
            confidence = conf
        
        results.append({
            'URL': url,
            'Prediction': pred_label,
            'Confidence': f"{confidence:.2f}%"
        })
    
    return pd.DataFrame(results)


def main():
    """Main"""
    try:
        df = load_and_prepare_data('phishing_site_urls_cleaned.csv')
        trusted_domains = extract_trusted_domains_from_dataset(df, min_occurrences=3)
        X, tfidf = create_feature_dataframe(df, trusted_domains)
        y = df['Label'].values
        
        print("\n" + "="*60)
        print("SPLITTING")
        print("="*60)
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
        print(f"Train: {len(X_train):,} | Test: {len(X_test):,}")
        
        model = train_xgboost_model(X_train, X_test, y_train, y_test)
        evaluate_model(model, X_test, y_test)
        save_model(model, tfidf, trusted_domains)
        
        print("\n" + "="*60)
        print("SAMPLE TEST")
        print("="*60)
        
        test_urls = [
            "http://phishing-site.xyz/login",
            "https://www.google.com",
            "https://www.facebook.com",
            "https://www.paypal.com",
            "https://onlinesbi.sbi.bank.in",
            "http://verify-paypal.tk/secure"
        ]
        
        results = predict_urls(test_urls, model, tfidf, trusted_domains)
        print("\n", results.to_string(index=False))
        
        print("\n" + "="*60)
        print(f"✅ COMPLETE! Using {len(trusted_domains):,} trusted domains")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
