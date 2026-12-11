import os
import shutil
import base64
import random
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

output_dir = "d:/song/project/图文/见家长翻车_服从性测试"
output_target = os.path.normpath(os.path.join(output_dir, "02_小红书评论区_人间清醒.png"))
temp_clean = "temp_clean_xhs_emojis.png"
temp_final = "temp_final_xhs_emojis.png"

emoji_dir = os.path.normpath(os.path.join(output_dir, "xhs_emojis"))

def to_b64(filename):
    p = os.path.join(emoji_dir, filename)
    with open(p, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("utf-8")

# Use official HD vector/master assets
b64_kure = to_b64("official_哭惹.png")     # 桃子大哭流泪池
b64_zhuakuang = to_b64("official_抓狂.png") # 桃子张嘴闭眼抓狂（对应用户截图1）
b64_chigua = to_b64("official_吃瓜.png")   # 桃子吃西瓜
b64_weixiao = to_b64("official_微笑.png") # 桃子微笑脸红
b64_shengqi = to_b64("official_生气.png") # 桃子冒火暴怒

html_code = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background-color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Segoe UI", Roboto, sans-serif;
    width: 390px;
    margin: 0;
    padding: 14px 16px 20px;
    color: #333333;
    -webkit-font-smoothing: antialiased;
  }}

  .comment-item {{
    display: flex;
    margin-bottom: 18px;
    position: relative;
  }}

  /* 主评论头像 36px */
  .avatar-box {{
    width: 36px;
    height: 36px;
    border-radius: 50%;
    overflow: hidden;
    flex-shrink: 0;
    margin-right: 12px;
    background: #f0f0f0;
  }}
  .avatar-img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
  }}

  .comment-content {{
    flex: 1;
  }}

  .user-line {{
    display: flex;
    align-items: center;
    gap: 6px;
    margin-bottom: 4px;
  }}
  .nickname {{
    font-size: 13px;
    color: #666666;
    font-weight: 500;
    line-height: 16px;
  }}

  /* 【作者】圆角胶囊药丸标 */
  .tag-author {{
    background-color: #ffecf0;
    color: #ff2442;
    font-size: 10px;
    line-height: 14px;
    padding: 1px 6px;
    border-radius: 10px;
    font-weight: 400;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }}

  .comment-text {{
    font-size: 14px;
    line-height: 1.5;
    color: #333333;
    word-break: break-all;
  }}

  /* 小红书原生官方表情包尺寸与微调对齐 */
  .xhs-emoji {{
    width: auto;
    height: 19px;
    max-height: 19px;
    vertical-align: -3.5px;
    margin: 0 1.5px;
    display: inline-block;
  }}

  .meta-line {{
    font-size: 11.5px;
    color: #999999;
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 5px;
  }}
  .meta-left span {{
    margin-right: 6px;
  }}
  .meta-right {{
    display: flex;
    align-items: center;
    gap: 14px;
  }}
  .like-wrap {{
    display: flex;
    align-items: center;
    gap: 3px;
    font-size: 12px;
    color: #666;
  }}
  .svg-heart {{
    width: 14px;
    height: 14px;
    fill: none;
    stroke: #666;
    stroke-width: 1.8;
  }}
  
  /* 右侧真实小红书图标：两道横线眼+平嘴 */
  .svg-neutral {{
    width: 14px;
    height: 14px;
    fill: none;
    stroke: #999999;
    stroke-width: 1.6;
  }}

  /* 【置顶评论】大圆角胶囊药丸形 */
  .tag-pinned {{
    display: inline-block;
    background-color: #ffecf0;
    color: #ff2442;
    font-size: 10px;
    line-height: 15px;
    padding: 1.5px 7px;
    border-radius: 10px;
    font-weight: 400;
    margin-top: 5px;
  }}

  /* 二级嵌套回复 */
  .sub-comment-row {{
    display: flex;
    margin-left: 48px;
    margin-top: 10px;
    margin-bottom: 8px;
  }}
  .sub-avatar-box {{
    width: 24px;
    height: 24px;
    border-radius: 50%;
    overflow: hidden;
    flex-shrink: 0;
    margin-right: 10px;
    background: #f0f0f0;
  }}

  .expand-line {{
    margin-left: 48px;
    margin-top: 6px;
    margin-bottom: 18px;
    font-size: 12px;
    color: #666666;
    display: flex;
    align-items: center;
    gap: 8px;
    font-weight: 500;
  }}
  .expand-line::before {{
    content: "";
    width: 16px;
    height: 1px;
    background: #dddddd;
    display: inline-block;
  }}
</style>
</head>
<body>

  <!-- 评论 1：作者置顶评论（带官方哭惹/抓狂表情） -->
  <div class="comment-item" id="c1">
    <div class="avatar-box" id="avatar1">
      <img class="avatar-img" src="https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=120&q=80" />
    </div>
    <div class="comment-content">
      <div class="user-line">
        <span class="nickname" id="name1">林小鹿呀</span>
        <span class="tag-author">作者</span>
      </div>
      <div class="comment-text">
        后续是，回程车上直接把他和他妈微信全拉黑了。两千块钱的燕窝烟酒就当喂了狗，幸亏没结婚，逃过一劫！<img class="xhs-emoji" src="{b64_zhuakuang}" />
      </div>
      <div class="meta-line">
        <div class="meta-left">
          <span>昨天 21:18</span>
          <span>江苏</span>
          <span>回复</span>
        </div>
        <div class="meta-right">
          <div class="like-wrap">
            <svg class="svg-heart" viewBox="0 0 24 24"><path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z"/></svg>
            <span>3840</span>
          </div>
          <svg class="svg-neutral" viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="10"/>
            <line x1="7.5" y1="9.5" x2="10.5" y2="9.5" stroke-linecap="round"/>
            <line x1="13.5" y1="9.5" x2="16.5" y2="9.5" stroke-linecap="round"/>
            <line x1="8" y1="15" x2="16" y2="15" stroke-linecap="round"/>
          </svg>
        </div>
      </div>
      <div>
        <span class="tag-pinned">置顶评论</span>
      </div>
    </div>
  </div>

  <!-- 评论 2：高赞置顶神评（带官方吃瓜表情） -->
  <div class="comment-item" id="c2">
    <div class="avatar-box" id="avatar2">
      <img class="avatar-img" src="https://images.unsplash.com/photo-1517841905240-472988babdf9?auto=format&fit=crop&w=120&q=80" />
    </div>
    <div class="comment-content">
      <div class="user-line">
        <span class="nickname" id="name2">一只橘猫酱</span>
      </div>
      <div class="comment-text">
        客上天然三分敬！第一次登门是贵客，哪有让客人洗碗擦桌子的？这根本不是勤快，这是吃绝户心态的“服从性测试”，试探你能不能当免费保姆！分得太解气了！<img class="xhs-emoji" src="{b64_chigua}" />
      </div>
      <div class="meta-line">
        <div class="meta-left">
          <span>昨天 21:30</span>
          <span>山东</span>
          <span>回复</span>
        </div>
        <div class="meta-right">
          <div class="like-wrap">
            <svg class="svg-heart" viewBox="0 0 24 24"><path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z"/></svg>
            <span>5120</span>
          </div>
          <svg class="svg-neutral" viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="10"/>
            <line x1="7.5" y1="9.5" x2="10.5" y2="9.5" stroke-linecap="round"/>
            <line x1="13.5" y1="9.5" x2="16.5" y2="9.5" stroke-linecap="round"/>
            <line x1="8" y1="15" x2="16" y2="15" stroke-linecap="round"/>
          </svg>
        </div>
      </div>
    </div>
  </div>

  <!-- 二级嵌套评论（带官方微笑脸红表情） -->
  <div class="sub-comment-row" id="c_sub">
    <div class="sub-avatar-box" id="avatar_sub">
      <img class="avatar-img" src="https://images.unsplash.com/photo-1544005313-94ddf0286df2?auto=format&fit=crop&w=120&q=80" />
    </div>
    <div class="comment-content">
      <div class="user-line">
        <span class="nickname" id="name_sub">听风的微雨</span>
      </div>
      <div class="comment-text">
        太赞同了！真把自己当太上皇了，我第一次去我老公家，公婆恨不得把水果削皮切好递到我手上，深怕我拘束。这种家庭趁早远离！<img class="xhs-emoji" src="{b64_weixiao}" />
      </div>
      <div class="meta-line">
        <div class="meta-left">
          <span>昨天 21:48</span>
          <span>浙江</span>
          <span>回复</span>
        </div>
        <div class="meta-right">
          <div class="like-wrap">
            <svg class="svg-heart" viewBox="0 0 24 24"><path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z"/></svg>
            <span>1230</span>
          </div>
          <svg class="svg-neutral" viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="10"/>
            <line x1="7.5" y1="9.5" x2="10.5" y2="9.5" stroke-linecap="round"/>
            <line x1="13.5" y1="9.5" x2="16.5" y2="9.5" stroke-linecap="round"/>
            <line x1="8" y1="15" x2="16" y2="15" stroke-linecap="round"/>
          </svg>
        </div>
      </div>
    </div>
  </div>

  <!-- 展开更多回复 -->
  <div class="expand-line">展开 18 条回复</div>

  <!-- 评论 3：高赞清醒金句（带官方生气表情） -->
  <div class="comment-item" id="c3">
    <div class="avatar-box" id="avatar3">
      <img class="avatar-img" src="https://images.unsplash.com/photo-1524504388940-b1c1722653e1?auto=format&fit=crop&w=120&q=80" />
    </div>
    <div class="comment-content">
      <div class="user-line">
        <span class="nickname" id="name3">半颗清柠糖</span>
      </div>
      <div class="comment-text">
        真正有家教的家庭，女孩第一次上门连厨房都不会让她进！一家人吃完往沙发一躺使唤你，男朋友还在旁边剥水果看戏……姐妹你跑得太对了，这是老天在救你！<img class="xhs-emoji" src="{b64_shengqi}" />
      </div>
      <div class="meta-line">
        <div class="meta-left">
          <span>昨天 22:05</span>
          <span>广东</span>
          <span>回复</span>
        </div>
        <div class="meta-right">
          <div class="like-wrap">
            <svg class="svg-heart" viewBox="0 0 24 24"><path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z"/></svg>
            <span>2930</span>
          </div>
          <svg class="svg-neutral" viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="10"/>
            <line x1="7.5" y1="9.5" x2="10.5" y2="9.5" stroke-linecap="round"/>
            <line x1="13.5" y1="9.5" x2="16.5" y2="9.5" stroke-linecap="round"/>
            <line x1="8" y1="15" x2="16" y2="15" stroke-linecap="round"/>
          </svg>
        </div>
      </div>
    </div>
  </div>

</body>
</html>
"""

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 390, "height": 480}, device_scale_factor=2)
    page.set_content(html_code)
    
    elements_to_mosaic = []
    for elem_id, elem_type in [
        ("#avatar1", "avatar"), ("#name1", "name"),
        ("#avatar2", "avatar"), ("#name2", "name"),
        ("#avatar_sub", "sub_avatar"), ("#name_sub", "name"),
        ("#avatar3", "avatar"), ("#name3", "name")
    ]:
        box = page.locator(elem_id).bounding_box()
        if box:
            elements_to_mosaic.append({
                "type": elem_type,
                "x": int(box["x"] * 2),
                "y": int(box["y"] * 2),
                "w": int(box["width"] * 2),
                "h": int(box["height"] * 2)
            })
            
    page.locator("body").screenshot(path=temp_clean)
    browser.close()

# 用 Pillow 施加自然不规则手指马赛克涂抹
img = Image.open(temp_clean).convert("RGBA")
W, H = img.size

mask = Image.new("L", (W, H), 0)
mask_draw = ImageDraw.Draw(mask)

for i, item in enumerate(elements_to_mosaic):
    x, y, w, h = item["x"], item["y"], item["w"], item["h"]
    cx, cy = x + w // 2, y + h // 2
    
    if "avatar" in item["type"]:
        brush_w = int(w * 0.44)
        mask_draw.line([(x + 3, y + 8), (cx - 2, cy - 2), (x + w - 2, cy + 5), (cx + 3, y + h - 4)], fill=255, width=brush_w)
        mask_draw.line([(x + w - 3, y + 6), (cx + 1, cy + 2), (x + 5, cy + 4), (x + 10, y + h - 5)], fill=255, width=brush_w)
        r_inner = int(w * 0.38)
        mask_draw.ellipse((cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner), fill=255)
        if i % 2 == 1:
            mask_draw.line([(x + w - 4, cy - 2), (x + w + 4, cy + 3)], fill=255, width=brush_w // 2)

    elif item["type"] == "name":
        sw = int(h * 0.85)
        start_x = x - 3
        end_x = x + w + 5
        dx = (end_x - start_x)
        p1 = (start_x, cy)
        p2 = (start_x + int(dx * 0.35), cy - 2)
        p3 = (start_x + int(dx * 0.7), cy + 1)
        p4 = (end_x, cy)
        mask_draw.line([p1, p2, p3, p4], fill=255, width=sw)
        mask_draw.line([(start_x + 4, cy + 1), (start_x + int(dx * 0.55), cy - 1), (end_x - 3, cy)], fill=255, width=sw - 3)

block_size = 11
small = img.resize((max(1, W // block_size), max(1, H // block_size)), Image.NEAREST)
mosaic_layer = small.resize((W, H), Image.NEAREST)

final_img = Image.composite(mosaic_layer, img, mask)
final_img.save(temp_final)
shutil.copy2(temp_final, output_target)

for t in [temp_clean, temp_final]:
    if os.path.exists(t):
        os.remove(t)

print("Rendered with official lossless RedNote HD emojis successfully:", output_target)
