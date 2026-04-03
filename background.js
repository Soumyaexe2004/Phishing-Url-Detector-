// Background service worker with debugging
console.log("✅ PhishGuard AI started");

// Test connection on install
chrome.runtime.onInstalled.addListener(() => {
  console.log("Extension installed");
  testConnection();
});

async function testConnection() {
  try {
    console.log("Testing Flask connection...");
    const response = await fetch('http://localhost:5000/check', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ url: 'google.com' })
    });
    const data = await response.json();
    console.log("✅ Flask connection successful:", data);
  } catch (error) {
    console.error("❌ Flask connection failed:", error);
  }
}

// Listen for messages from popup
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  console.log("📨 Message received:", request);
  
  if (request.action === 'checkURL') {
    console.log("🔍 Checking URL:", request.url);
    
    checkURL(request.url)
      .then(result => {
        console.log("✅ Result:", result);
        sendResponse(result);
      })
      .catch(error => {
        console.error("❌ Error:", error);
        sendResponse({ error: error.message });
      });
    
    return true; // Keep channel open
  }
});

async function checkURL(url) {
  console.log("🌐 Fetching from Flask:", url);
  
  try {
    const response = await fetch('http://localhost:5000/check', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ url: url })
    });
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    
    const data = await response.json();
    console.log("📊 Flask response:", data);
    return data;
    
  } catch (error) {
    console.error("❌ Fetch error:", error);
    throw error;
  }
}
