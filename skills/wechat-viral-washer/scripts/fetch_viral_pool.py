import urllib.request
import re
import sys

DEFAULT_MEDIA_URL = "https://www.163.com/dy/media/T1556440223541.html"

KEYWORDS = [
    "妈妈", "女儿", "婆婆", "男友", "结婚", "分手", "相亲", "彩礼",
    "父母", "孩子", "外婆", "奶奶", "老公", "妻子", "婚礼", "家庭",
    "酒店", "蛋糕", "网友", "女友", "退婚", "家务", "洗碗", "零花钱"
]

def fetch_pool(media_url=DEFAULT_MEDIA_URL, check_top_n=12):
    req = urllib.request.Request(media_url, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=10).read().decode("utf-8", "ignore")
    items = re.findall(r'href="(https?://www\.163\.com/dy/article/[^"]+)"[^>]*>(.*?)</a>', html, re.S)

    seen = set()
    candidates = []
    for u, t in items:
        clean_u = u.split("?")[0]
        clean_t = re.sub(r"<[^>]+>", "", t).strip()
        if len(clean_t) > 6 and clean_u not in seen:
            seen.add(clean_u)
            score = sum(1 for kw in KEYWORDS if kw in clean_t)
            candidates.append((score, clean_u, clean_t))

    candidates.sort(key=lambda x: x[0], reverse=True)
    print(f"Found {len(candidates)} articles. Inspecting top {check_top_n} emotional/family candidates:\n")

    for idx, (score, u, title) in enumerate(candidates[:check_top_n], start=1):
        try:
            art_html = urllib.request.urlopen(
                urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=8
            ).read().decode("utf-8", "ignore")
            body = art_html.split("post_body")[1].split("post_statement")[0] if "post_body" in art_html else ""
            imgs = re.findall(r'https?://nimg\.ws\.126\.net/\?url=([^\x22\x27&]+)', body)
            print(f"[{idx:02d}] 配图数: {len(imgs):02d}张 | 标题: {title}")
            print(f"     链接: {u}")
        except Exception as e:
            print(f"[{idx:02d}] 标题: {title} | 抓取失败: {e}")

if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_MEDIA_URL
    fetch_pool(url)
