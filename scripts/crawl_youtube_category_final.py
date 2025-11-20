from googleapiclient.discovery import build
import pandas as pd
from tqdm import tqdm
import isodate
import time

# 🔑 Ganti dengan API key kamu
API_KEY = "AIzaSyBYiuSm1fOeT9IcZaKvb7zDcTxlbzMoPsM"
youtube = build("youtube", "v3", developerKey=API_KEY)

# --- Input kategori ---
category_id = input("Masukkan categoryId (misal: 27 untuk Education): ").strip()
print(f"🔍 Mengambil video dari kategori ID: {category_id}")

# --- Fungsi ambil video berdasarkan kategori ---
def get_videos_by_category(cat_id):
    videos = []
    next_page_token = None
    total_count = 0

    for _ in range(10):  # maksimal 10 halaman × 50 = 500 video
        request = youtube.videos().list(
            part="snippet,contentDetails,statistics",
            chart="mostPopular",
            regionCode="ID",
            videoCategoryId=cat_id,
            maxResults=50,
            pageToken=next_page_token
        )

        try:
            response = request.execute()
        except Exception as e:
            print(f"⚠️ Gagal mengambil data: {e}")
            break

        items = response.get("items", [])
        if not items:
            break

        for item in items:
            snippet = item.get("snippet", {})
            stats = item.get("statistics", {})
            content = item.get("contentDetails", {})

            # Konversi durasi ke detik
            duration = content.get("duration", None)
            try:
                duration_seconds = isodate.parse_duration(duration).total_seconds() if duration else None
            except:
                duration_seconds = None

            videos.append({
                "video_id": item.get("id"),
                "title": snippet.get("title"),
                "publishedAt": snippet.get("publishedAt"),
                "duration_seconds": duration_seconds,
                "categoryId": snippet.get("categoryId", cat_id),
                "views": stats.get("viewCount"),
                "likes": stats.get("likeCount"),
                "comments": stats.get("commentCount")
            })

        total_count += len(items)
        print(f"  ➕ {len(items)} video ditambahkan (total: {total_count})")

        next_page_token = response.get("nextPageToken")
        if not next_page_token:
            break

        time.sleep(1)  # delay biar gak kena rate limit

    return videos

# --- Ambil data ---
videos_data = get_videos_by_category(category_id)

if not videos_data:
    print("❌ Tidak ada video ditemukan untuk kategori ini.")
    exit()

# --- Buat DataFrame ---
df = pd.DataFrame(videos_data)

# --- Klasifikasi video Shorts vs Reguler ---
df["video_type"] = df.apply(
    lambda row: "Shorts" if (
        row["duration_seconds"] and row["duration_seconds"] <= 60
    ) or ("#shorts" in str(row["title"]).lower()) else "Reguler",
    axis=1
)

# --- Simpan hasil ---
output_path = f"../data/youtube_videos_category_{category_id}.csv"
df.to_csv(output_path, index=False, encoding="utf-8-sig")

print(f"✅ Total video tersimpan: {len(df)}")
print(f"✅ Data berhasil disimpan ke: {output_path}")
print(df.head(5))
