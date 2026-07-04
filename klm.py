import time
import json
import logging
import re
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# --- CONFIGURATION ---
BASE_DIR = Path(__file__).resolve().parent
TARGET_URL = "https://sunrisebeachtx.gov/forms/submit-an-open-records-request/"
PDF_NAME = "e3f9bd857fc8a701280628b05f44fc4c.pdf"
PDF_PATH = BASE_DIR / PDF_NAME

# JavaScript injection for XHR/Fetch interception
XHR_INTERCEPT_JS = """
(function () {
    window.__ajax_log = [];
    var _open = XMLHttpRequest.prototype.open;
    var _send = XMLHttpRequest.prototype.send;
    XMLHttpRequest.prototype.send = function (body) {
        var xhr = this;
        xhr.addEventListener('load', function () {
            if (xhr.responseURL.indexOf('admin-ajax.php') !== -1) {
                window.__ajax_log.push({url: xhr.responseURL, body: xhr.responseText});
            }
        });
        return _send.apply(this, arguments);
    };
})();
"""

def main():
    options = Options()
    options.add_argument("--start-maximized")
    driver = webdriver.Chrome(options=options)
    
    # Inject Interceptor
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": XHR_INTERCEPT_JS})
    
    try:
        driver.get(TARGET_URL)
        wait = WebDriverWait(driver, 20)
        
        file_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='file']")))
        driver.execute_script("arguments[0].style.display = 'block'; arguments[0].style.visibility = 'visible';", file_input)
        file_input.send_keys(str(PDF_PATH))
        
        print("⏳ Uploading... Polling for AJAX response...")
        
        start_time = time.time()
        while time.time() - start_time < 45:
            time.sleep(1.5)
            # Fetch logs from injected JS
            logs = driver.execute_script("return window.__ajax_log || [];")
            
            for entry in logs:
                body = entry.get("body", "")
                try:
                    data = json.loads(body)
                    # Logic: Check if success and URL exists in data
                    if data.get("success") == True and "data" in data and "url" in data["data"]:
                        url = data["data"]["url"].replace("\\/", "/")
                        print(f"\n🎉 SUCCESS! URL: {url}")
                        with open(BASE_DIR / "upload_result.txt", "w") as f: f.write(url)
                        return
                except:
                    continue
                    
        print("\n❌ Timeout: Could not capture the AJAX response.")
        
    finally:
        driver.quit()

if __name__ == "__main__":
    main()