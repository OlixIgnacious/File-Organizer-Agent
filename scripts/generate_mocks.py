import os
import urllib.request
import shutil

def generate_mock_folder(base_dir="../mock_messy_folder"):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    target_dir = os.path.abspath(os.path.join(script_dir, base_dir))
    
    if not os.path.exists(target_dir):
        os.makedirs(target_dir, exist_ok=True)
        
    print(f"Generating mock test data in {target_dir}...")
    
    # We use reliable public URLs that return actual encoded image bytes
    images = {
        "cat_photo.jpg": "https://upload.wikimedia.org/wikipedia/commons/3/3a/Cat03.jpg",
        "flower_garden.jpg": "https://upload.wikimedia.org/wikipedia/commons/a/a9/Example.jpg",
        "paris_vacation.jpg": "https://upload.wikimedia.org/wikipedia/commons/8/85/Tour_Eiffel_Wikimedia_Commons.jpg",
        "random_dice.png": "https://upload.wikimedia.org/wikipedia/commons/4/47/PNG_transparency_demonstration_1.png",
        "document_scan.png": "https://placehold.co/600x800/png?text=Invoice+Document+Mock",
        "random_meme.png": "https://placehold.co/400x400/png?text=Funny+Meme+Text"
    }
    
    for filename, url in images.items():
        filepath = os.path.join(target_dir, filename)
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
            with urllib.request.urlopen(req) as response, open(filepath, 'wb') as out_file:
                shutil.copyfileobj(response, out_file)
            print(f"Downloaded: {filename}")
        except Exception as e:
            print(f"Failed to download {filename}: {e}")
            
    # Create duplicates to test md5 hashing duplicate detection
    source_dup = os.path.join(target_dir, "cat_photo.jpg")
    if os.path.exists(source_dup):
        duplicate_path = os.path.join(target_dir, "WhatsApp_Image_2023-11-01_at_10.15.30.jpeg")
        shutil.copy(source_dup, duplicate_path)
        print("Created duplicate: WhatsApp_Image_2023-11-01_at_10.15.30.jpeg")
        
    print("Mock generation complete.")

if __name__ == "__main__":
    generate_mock_folder()
