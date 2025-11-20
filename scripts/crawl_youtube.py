from googleapiclient.discovery import build
import pandas as pd
from tqdm import tqdm
import isodate

# ===== KONFIGURASI =====
API_KEY = "AIzaSyBYiuSm1fOeT9IcZaKvb7zDcTxlbzMoPsM"
CHANNEL_ID = "UC3rSkhwdqyIbX6bXno7UK9Q"  # contoh: Deddy Corbuzier
youtube = build("youtube", "v3", developerKey=API_KEY)

# ===== FUNGSI: Ambil semua video di channel =====
def get_videos_from_channel(channel_id):
    videos = []
    next_page_token = None
    while True:
        request = youtube.search().list(
            part="id",
            channelId=channel_id,
            maxResults=50,
            order="date",
            pageToken=next_page_token
        )
        response = request.execute()
        for item in response["items"]:
            if item["id"]["kind"] == "youtube#video":
                videos.append(item["id"]["videoId"])
        next_page_token = response.get("nextPageToken")
        if not next_page_token:
            break
    return videos

# ===== FUNGSI: Ambil detail tiap video =====
def get_video_details(video_ids):
    all_data = []
    for i in tqdm(range(0, len(video_ids), 50)):
        request = youtube.videos().list(
            part="snippet,contentDetails,statistics",
            id=",".join(video_ids[i:i+50])
        )
        response = request.execute()

        for video in response["items"]:
            # Konversi durasi ISO ke detik
            duration_iso = video["contentDetails"]["duration"]
            duration_seconds = isodate.parse_duration(duration_iso).total_seconds()

            data = {
                "video_id": video["id"],
                "title": video["snippet"]["title"],
                "publishedAt": video["snippet"]["publishedAt"],
                "duration_seconds": duration_seconds,
                "categoryId": video["snippet"].get("categoryId"),
                "views": int(video["statistics"].get("viewCount", 0)),
                "likes": int(video["statistics"].get("likeCount", 0)),
                "comments": int(video["statistics"].get("commentCount", 0))
            }
            all_data.append(data)
    return pd.DataFrame(all_data)

# ===== JALANKAN =====
if __name__ == "__main__":
    print("🔍 Mengambil daftar video...")
    video_ids = get_videos_from_channel(CHANNEL_ID)
    print(f"Total video ditemukan: {len(video_ids)}")

    print("📥 Mengambil detail video...")
    df = get_video_details(video_ids)

    # Simpan ke CSV
    output_path = "../data/youtube_videos.csv"
    df.to_csv(output_path, index=False)
    print(f"Data berhasil disimpan ke {output_path}")
