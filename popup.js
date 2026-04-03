// popup.js - All JavaScript logic

document.addEventListener('DOMContentLoaded', function() {
  console.log("Popup loaded");
  
  // Get elements
  const urlInput = document.getElementById('urlInput');
  const checkBtn = document.getElementById('checkBtn');
  const loading = document.getElementById('loading');
  const result = document.getElementById('result');
  
  // Load current tab URL
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    if (tabs[0] && tabs[0].url) {
      urlInput.value = tabs[0].url;
    }
  });
  
  // Check button click
  checkBtn.addEventListener('click', checkURL);
  
  // Enter key support
  urlInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
      checkURL();
    }
  });
  
  function checkURL() {
    const url = urlInput.value.trim();
    
    if (!url) {
      alert('Please enter a URL!');
      return;
    }
    
    console.log("Checking URL:", url);
    
    // Show loading
    loading.style.display = 'block';
    result.style.display = 'none';
    checkBtn.disabled = true;
    
    // Send message to background
    chrome.runtime.sendMessage(
      { action: 'checkURL', url: url },
      function(response) {
        console.log("Response received:", response);
        
        // Hide loading
        loading.style.display = 'none';
        checkBtn.disabled = false;
        
        // Show result
        displayResult(response);
      }
    );
  }
  
  function displayResult(response) {
    const resultDiv = document.getElementById('result');
    const resultTitle = document.getElementById('resultTitle');
    const resultText = document.getElementById('resultText');
    const resultURL = document.getElementById('resultURL');
    
    resultDiv.style.display = 'block';
    
    if (response.error) {
      // Error
      resultDiv.className = 'result error';
      resultTitle.textContent = '❌ Connection Error';
      resultText.textContent = response.error;
      resultURL.textContent = 'Make sure Flask is running: python app.py';
    } else if (response.result === 'SAFE') {
      // Safe
      resultDiv.className = 'result safe';
      resultTitle.textContent = '✅ SAFE URL';
      resultText.textContent = `Confidence: ${response.confidence}%`;
      resultURL.textContent = `URL: ${response.url}`;
    } else {
      // Phishing
      resultDiv.className = 'result danger';
      resultTitle.textContent = '⚠️ PHISHING DETECTED';
      resultText.textContent = `Confidence: ${response.confidence}%`;
      resultURL.textContent = `URL: ${response.url}`;
    }
  }
});
