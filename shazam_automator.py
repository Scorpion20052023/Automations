import os
import sys
import time
import csv
import argparse

def ensure_dependencies():
    missing = []
    try:
        import ytmusicapi
    except ImportError:
        missing.append("ytmusicapi")
    try:
        import yt_dlp
    except ImportError:
        missing.append("yt-dlp")
    try:
        import imageio_ffmpeg
    except ImportError:
        missing.append("imageio-ffmpeg")
        
    if missing:
        print("="*60)
        print("Missing required libraries: " + ", ".join(missing))
        print("Please install them by running:")
        print(f"pip install {' '.join(missing)}")
        print("="*60)
        sys.exit(1)

ensure_dependencies()

from ytmusicapi import YTMusic
import yt_dlp
import imageio_ffmpeg
from yt_dlp.utils import sanitize_filename

# ---------------------------------------------------------
# Part 1: Shazam to YouTube Music
# ---------------------------------------------------------

def check_auth_exists():
    auth_file = "headers_auth.json"
    if not os.path.exists(auth_file):
        print("="*60)
        print("    YouTube Music Authentication Required!    ")
        print("="*60)
        print("We need to securely connect to your YouTube Music account.")
        print("1. Open Chrome or Edge and go to https://music.youtube.com (make sure you are logged in).")
        print("2. Press F12 to open Developer Tools, and click the 'Network' tab.")
        print("3. In the 'Filter' box in the Network tab, type: browse")
        print("4. On the actual webpage, click on 'Library' or 'Home' to trigger a network request.")
        print("5. In the Developer Tools, SINGLE-CLICK (do not double-click!) on the 'browse' request that appears with a POST method.")
        print("6. Find the 'Request Headers' section.")
        print("7. Copy ALL text from that section (starting with 'accept: ...' and going down).")
        print("8. Paste the text below, press ENTER, and then press Ctrl+Z (Windows) or Ctrl+D (Mac/Linux), then ENTER to finish.")
        print("="*60)
        
        try:
            from ytmusicapi.setup import setup as ytsetup
            ytsetup(filepath=auth_file)
            print("Authentication saved successfully!")
        except Exception as e:
            from ytmusicapi import YTMusic
            YTMusic.setup(filepath=auth_file)
            print("Authentication saved successfully!")
            
    return auth_file

def upload_to_youtube_music():
    csv_file_path = input("\nEnter the path to your Shazam CSV (leave blank for 'shazamlibrary.csv'): ").strip()
    if not csv_file_path:
        csv_file_path = 'shazamlibrary.csv'

    if not os.path.exists(csv_file_path):
        print(f"\nError: '{csv_file_path}' was not found in the current folder.")
        return

    auth_file = check_auth_exists()
        
    print("\nInitializing YouTube Music connection...")
    try:
        ytmusic = YTMusic(auth_file)
    except Exception as e:
        print(f"\nFailed to login to YouTube Music. Your headers_auth.json might be expired. Error: {e}")
        print("Try deleting headers_auth.json and running the script again.")
        return

    print(f"Reading Shazam library from '{csv_file_path}'...")
    songs_to_search = []
    
    try:
        with open(csv_file_path, mode='r', encoding='utf-8') as file:
            lines = file.readlines()
            start_index = 0
            for i, line in enumerate(lines):
                if line.strip().startswith("Index") or "Title" in line.split(',') or "Title" in line:
                    start_index = i
                    break
                    
            reader = csv.DictReader(lines[start_index:])
            for row in reader:
                title = row.get("Title", "Unknown")
                artist = row.get("Artist", "Unknown")
                if title != "Unknown" and artist != "Unknown":
                    songs_to_search.append((artist, title))
    except Exception as e:
        print(f"Failed to read CSV: {e}")
        return

    print(f"Found {len(songs_to_search)} songs to search.")
    
    video_ids = []
    failed_songs = []
    cache_file = "youtube_search_cache.txt"
    cache = {}
    if os.path.exists(cache_file):
        with open(cache_file, "r", encoding="utf-8") as f:
            for line in f:
                parts = line.strip().split("\t")
                if len(parts) == 2:
                    cache[parts[0]] = parts[1]

    print("\n--- Searching YouTube Music ---")
    for i, (artist, title) in enumerate(songs_to_search):
        query = f"{artist} {title}"
        print(f"Searching [{i+1}/{len(songs_to_search)}]: {query}", end=" ... ", flush=True)
        
        if query in cache:
            if cache[query] == "NOT_FOUND":
                print("Loaded from Cache (Not Found)")
                failed_songs.append(query)
            else:
                print("Loaded from Cache (Found!)")
                video_ids.append(cache[query])
            continue

        retry_count = 0
        while retry_count < 3:
            try:
                results = ytmusic.search(query, filter="songs", limit=1)
                if results and len(results) > 0:
                    video_id = results[0].get('videoId')
                    if video_id:
                        video_ids.append(video_id)
                        cache[query] = video_id
                        print("Found!")
                    else:
                        print("No Valid Video ID")
                        cache[query] = "NOT_FOUND"
                        failed_songs.append(query)
                else:
                    print("Not Found")
                    cache[query] = "NOT_FOUND"
                    failed_songs.append(query)
                break
            except Exception as e:
                retry_count += 1
                if retry_count < 3:
                    print("\n[Rate Limited! Sleeping for 15s to cool down...] ", end="", flush=True)
                    time.sleep(15)
                    print(f"Retrying...", end=" ", flush=True)
                else:
                    print(f"Error ({e}). Giving up on this song.")
                    failed_songs.append(query)
                    
        if query in cache:
            with open(cache_file, "a", encoding="utf-8") as f:
                f.write(f"{query}\t{cache[query]}\n")
            
        time.sleep(1.5)
        
    if not video_ids:
        print("\nNo video IDs were found. Exiting.")
        return
        
    print(f"\nSuccessfully found IDs for {len(video_ids)} out of {len(songs_to_search)} songs.")
    
    playlist_name = input("\nEnter a name for your new YouTube Music playlist (default: 'Imported from Shazam'): ").strip()
    if not playlist_name:
        playlist_name = "Imported from Shazam"
        
    print(f"Creating playlist '{playlist_name}'...")
    try:
        playlist_id = ytmusic.create_playlist(playlist_name, "Playlist generated by Shazam Automator")
        print(f"Playlist created! ID: {playlist_id}")
    except Exception as e:
        print(f"Failed to create playlist: {e}")
        return
        
    print("Adding songs to the playlist in batches of 50...")
    batch_size = 50
    for i in range(0, len(video_ids), batch_size):
        batch = video_ids[i:i + batch_size]
        print(f"Adding batch {i//batch_size + 1}... ", end="", flush=True)
        try:
            ytmusic.add_playlist_items(playlist_id, batch, duplicates=True)
            print("Done")
            time.sleep(2)
        except Exception as e:
            print(f"Failed: {e}")
            
    print("\n" + "="*50)
    print(" Playlist Import Complete! ")
    print(" Head over to https://music.youtube.com to verify.")
    if failed_songs:
        print(f" Note: {len(failed_songs)} songs could not be found.")
    print("="*50)

# ---------------------------------------------------------
# Part 2: YT Playlist to MP3
# ---------------------------------------------------------

def download_playlist_to_mp3():
    print("\nIMPORTANT: Ensure your playlist privacy is set to 'Unlisted' or 'Public'.")
    playlist_url = input("Enter the YouTube Playlist Link (URL): ").strip()
    if not playlist_url:
        return
        
    start_index = input("Enter item number to start from (e.g., 1954), or leave blank to resume where left off: ").strip()
        
    output_dir = "Music"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"\nCreated output directory: {output_dir}")
        
    ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
    
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(output_dir, '%(title)s.%(ext)s'),
        'ffmpeg_location': ffmpeg_path,
        'download_archive': 'download_log.txt',  
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '256',
        }],
        'retries': 20,                
        'fragment_retries': 20,       
        'sleep_interval': 1,          
        'max_sleep_interval': 3,
        'sleep_interval_requests': 1, 
        'ignoreerrors': True,  
        'quiet': False,
        'no_warnings': False,
        'extract_flat': False
    }
    
    if start_index.isdigit():
        ydl_opts['playlist_items'] = f'{start_index}-'
        print(f"\n[Index Override] Skipping straight to item {start_index}!")

    print("\nStarting download...")
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([playlist_url])
        print(f"\nSuccess! All MP3s saved to the '{os.path.abspath(output_dir)}' folder.")
    except Exception as e:
        print(f"\nAn error occurred during download: {e}")

# ---------------------------------------------------------
# Part 3: Repair Download Log
# ---------------------------------------------------------

def repair_download_log():
    print("\nThis tool recovers your download log by matching existing MP3 files against the playlist.")
    playlist_url = input("Enter your playlist URL: ").strip()
    if not playlist_url: return
    
    print("\nScanning playlist (fast, bypasses rate limits)...")
    ydl_opts = {
        'extract_flat': 'in_playlist',
        'quiet': True,
        'ignoreerrors': True
    }
    
    log_file = 'download_log.txt'
    existing_ids = set()
    if os.path.exists(log_file):
        with open(log_file, 'r', encoding='utf-8') as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) == 2:
                    existing_ids.add(parts[1])
                    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(playlist_url, download=False)
            
        if 'entries' in info:
            entries = list(info['entries'])
        else:
            print("No entries found.")
            return

        print(f"Verified {len(entries)} items on YouTube.")
        
        recovered_count = 0
        with open(log_file, 'a', encoding='utf-8') as f:
            for entry in entries:
                if not entry: continue
                title = entry.get('title', '')
                vid_id = entry.get('id')
                
                if vid_id in existing_ids:
                    continue
                    
                sanitized = sanitize_filename(title, restricted=False)
                target_mp3 = os.path.join("Music", f"{sanitized}.mp3")
                
                if os.path.exists(target_mp3):
                    f.write(f"youtube {vid_id}\n")
                    existing_ids.add(vid_id)
                    recovered_count += 1
                    
        print(f"\nSuccessfully repaired log! Associated {recovered_count} recovered songs.")
    except Exception as e:
        print(f"Error: {e}")

# ---------------------------------------------------------
# Menu Shell
# ---------------------------------------------------------

def main_menu():
    while True:
        print("\n" + "="*50)
        print("              SHAZAM AUTOMATOR v1.0")
        print("="*50)
        print("1. Upload Shazam CSV to YouTube Music Playlist")
        print("2. Download YouTube Playlist to MP3s")
        print("3. Repair Download Log (Fix Missing Syncs)")
        print("4. Exit")
        print("="*50)
        choice = input("Select an option (1-4): ").strip()
        
        if choice == '1':
            upload_to_youtube_music()
        elif choice == '2':
            download_playlist_to_mp3()
        elif choice == '3':
            repair_download_log()
        elif choice == '4':
            print("Exiting. Have a great day!")
            break
        else:
            print("Invalid choice. Please select 1, 2, 3, or 4.")

if __name__ == "__main__":
    main_menu()
