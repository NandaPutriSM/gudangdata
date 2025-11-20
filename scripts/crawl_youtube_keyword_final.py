from googleapiclient.discovery import build 
import pandas as pd
from tqdm import tqdm
import isodate
import time

API_KEY = "AIzaSyA84bBmEziPerO66aeHiD3fGX86Ogno_vY"
KEYWORD = input("Masukkan keyword pencarian YouTube: ").strip()

youtube = build("youtube", "v3", developerKey=API_KEY)
print(f"Mengambil video dengan keyword: '{KEYWORD}'")

video_ids = []
request = youtube.search().list(
    q=KEYWORD,
    part="snippet",
    maxResults=50,
    type="video",
    order="viewCount",
    publishedAfter="2025-05-01T00:00:00Z"
)
response = request.execute()

video_ids += [item["id"]["videoId"] for item in response["items"]]
next_page_token = response.get("nextPageToken")

# === Pagination ===
while next_page_token:
    request = youtube.search().list(
        q=KEYWORD,
        part="snippet",
        maxResults=50,
        type="video",
        order="viewCount",
        publishedAfter="2025-05-01T00:00:00Z",
        pageToken=next_page_token
    )
    response = request.execute()
    video_ids += [item["id"]["videoId"] for item in response["items"]]
    next_page_token = response.get("nextPageToken")
    time.sleep(1)

print(f"Total video ditemukan: {len(video_ids)}")

# === Ambil detail video ===
videos_data = []
for i in tqdm(range(0, len(video_ids), 50)):
    request = youtube.videos().list(
        part="snippet,statistics,contentDetails",
        id=",".join(video_ids[i:i+50])
    )
    response = request.execute()

    for item in response["items"]:
        snippet = item["snippet"]
        stats = item.get("statistics", {})
        content = item.get("contentDetails", {})

        # Konversi durasi ISO 8601 ke detik
        duration = content.get("duration")
        try:
            duration_seconds = isodate.parse_duration(duration).total_seconds()
        except:
            duration_seconds = None

        videos_data.append({
            "video_id": item["id"],
            "title": snippet["title"],
            "channel_id": snippet["channelId"],
            "channel_title": snippet["channelTitle"],
            "category_id": snippet.get("categoryId"),
            "publishedAt": snippet["publishedAt"],
            "duration_seconds": duration_seconds,
            "views": stats.get("viewCount"),
            "likes": stats.get("likeCount"),
            "comments": stats.get("commentCount")
        })

# === Ambil data subscriber dari channel ===
channel_ids = list(set([v["channel_id"] for v in videos_data]))
channels_data = []

print(f"\nMengambil data subscriber untuk {len(channel_ids)} channel...")

for i in tqdm(range(0, len(channel_ids), 50)):
    request = youtube.channels().list(
        part="statistics",
        id=",".join(channel_ids[i:i+50])
    )
    response = request.execute()

    for item in response["items"]:
        stats = item["statistics"]
        channels_data.append({
            "channel_id": item["id"],
            "subscribers": stats.get("subscriberCount")
        })
    time.sleep(1)

df_videos = pd.DataFrame(videos_data)
df_channels = pd.DataFrame(channels_data)

# === Gabung data video dan channel ===
df = df_videos.merge(df_channels, on="channel_id", how="left")

# === Klasifikasi Shorts vs Reguler (1–3 menit) ===
def classify_video(row):
    dur = row["duration_seconds"] or 0
    title = str(row["title"]).lower()

    if dur <= 60 or "#shorts" in title:
        return "Shorts"
    else:
        return "Reguler"

df["video_type"] = df.apply(classify_video, axis=1)

# === (Opsional) Simpan semua video tapi tetap bisa filter nanti ===
safe_keyword = KEYWORD.replace(" ", "_").lower()
output_path = f"../data/youtube_videos_{safe_keyword}_all.csv"
df.to_csv(output_path, index=False, encoding="utf-8-sig")

print(f"\n✅ Data lengkap berhasil disimpan ke {output_path}")
print(df.head())
