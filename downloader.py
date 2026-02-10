import pandas as pd
import requests
import time
import random
import os
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed

# --- CONFIGURATION ---
INPUT_CSV = "links.csv"
OUTPUT_FOLDER = "downloaded_pdfs"
MAX_WORKERS = 4  # Number of simultaneous downloads (Keep this low, e.g., 3-5)
# If you have the JWT token from the previous step, paste it here. Otherwise leave None.
JWT_TOKEN = None 

def get_headers():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Referer": "https://www.google.com/"
    }
    if JWT_TOKEN:
        headers["Authorization"] = f"Bearer {JWT_TOKEN}"
    return headers

def download_single_url(url, row_index):
    """
    Function to handle a single URL download. 
    This is what runs inside each thread.
    """
    try:
        url = str(url).strip()
        if not url.startswith('http'):
            return f"Row {row_index}: Skipped (Invalid URL)"

        # 1. Random short delay per thread to reduce "burst" patterns
        time.sleep(random.uniform(1, 3))

        # 2. Determine Filename
        parsed_url = urlparse(url)
        filename = os.path.basename(parsed_url.path)
        if not filename or not filename.lower().endswith('.pdf'):
            filename = f"document_{row_index}.pdf"
        
        save_path = os.path.join(OUTPUT_FOLDER, filename)

        # 3. Download
        response = requests.get(url, headers=get_headers(), stream=True, timeout=20)
        
        if response.status_code == 200:
            with open(save_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            return f"Row {row_index}: Success ({filename})"
        else:
            return f"Row {row_index}: Failed (Status {response.status_code})"

    except Exception as e:
        return f"Row {row_index}: Error ({str(e)})"

def main():
    # 1. Setup
    if not os.path.exists(OUTPUT_FOLDER):
        os.makedirs(OUTPUT_FOLDER)
    
    if not os.path.exists(INPUT_CSV):
        print(f"File {INPUT_CSV} not found.")
        return

    # 2. Read CSV
    try:
        df = pd.read_csv(INPUT_CSV, header=None)
        urls = df.iloc[:, 0].dropna().tolist()
        print(f"Loaded {len(urls)} links. Starting download with {MAX_WORKERS} threads...")
    except Exception as e:
        print(f"Error reading CSV: {e}")
        return

    # 3. Parallel Execution
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Submit all tasks to the pool
        # We store the 'future' objects in a dictionary to track them
        future_to_url = {executor.submit(download_single_url, url, i+1): url for i, url in enumerate(urls)}
        
        # Process results as they finish (in whatever order they finish)
        for future in as_completed(future_to_url):
            result = future.result()
            print(result)

if __name__ == "__main__":
    main()