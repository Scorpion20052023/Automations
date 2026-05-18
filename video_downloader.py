import os
import sys

try:
    import yt_dlp
    import imageio_ffmpeg
except ImportError:
    print("Error: Required libraries not found. Please run 'pip install yt-dlp imageio-ffmpeg'")
    sys.exit(1)

def main():
    print("=" * 60)
    print("   Universal Video Downloader (YouTube, TikTok, FB...)   ")
    print("=" * 60)
    
    print("\nPaste ANY video or playlist link! Supported sites include:")
    print("YouTube, Facebook, TikTok, Instagram, Twitter/X, Reddit, and 1000+ more.")
    playlist_url = input("Enter the URL: ").strip()
    if not playlist_url:
        print("No URL provided. Exiting.")
        return
        
    print("\nSelect maximum video resolution:")
    print("1: 2160p (4k)")
    print("2: 1440p (2k)")
    print("3: 1080p (Full HD)")
    print("4: 720p  (HD)")
    print("5: 480p  (SD)")
    
    choice = input("\nEnter your choice (1-5) [Default: 3]: ").strip()
    
    # Map choice to height constraint
    res_map = {
        '1': '2160',
        '2': '1440',
        '3': '1080',
        '4': '720',
        '5': '480'
    }
    
    target_res = res_map.get(choice, '1080')
    print(f"\n=> Selected Target Resolution: Up to {target_res}p")
    
    output_dir = "Videos"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"Created output directory: {output_dir}")
        
    ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
    
    # yt-dlp powerful format selection:
    # bestvideo[height<=target_res]+bestaudio : Grabs highest video up to target res, and highest audio, merges them.
    # /best[height<=target_res]               : Fallback if they contain audio+video pre-merged.
    # /best                                   : Final fallback if the above somehow fail.
    
    format_selector = f'bestvideo[height<={target_res}]+bestaudio/best[height<={target_res}]/best'
    
    ydl_opts = {
        'format': format_selector,
        'outtmpl': os.path.join(output_dir, '%(title)s.%(ext)s'),
        'ffmpeg_location': ffmpeg_path,
        'postprocessors': [{
            'key': 'FFmpegVideoConvertor',
            'preferedformat': 'mp4',  # Forces ffmpeg to transcode any odd 4K codecs (like VP9) into standard .mp4
        }],
        'download_archive': os.path.join(output_dir, 'video_download_log.txt'),  # Protect against restarts
        'retries': 20,                
        'fragment_retries': 20,
        'sleep_interval': 1,
        'max_sleep_interval': 3,
        'sleep_interval_requests': 1,
        'ignoreerrors': True,  # Skip unplayable/blocked videos without stopping the entire script
        'quiet': False
    }

    print("\nStarting video downloads...")
    print("NOTE: Downloading high-quality video and merging audio takes compute power and network speed.")
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([playlist_url])
        print(f"\nSuccess! All videos have been saved to the '{os.path.abspath(output_dir)}' folder.")
    except Exception as e:
        print(f"\nAn error occurred during download: {e}")

if __name__ == "__main__":
    main()
