import os
import shutil
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

output_dir = "d:/song/project/图文/见家长翻车_服从性测试"
output_target = os.path.normpath(os.path.join(output_dir, "01_微信聊天记录_见家长洗碗.png"))
temp_clean = "temp_clean_wechat.png"
temp_final = "temp_final_wechat.png"

html_wechat = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background-color: #ededed;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Helvetica Neue", sans-serif;
    width: 390px;
    margin: 0;
    padding: 16px 12px 20px;
    -webkit-font-smoothing: antialiased;
  }
  .time-stamp {
    text-align: center;
    color: #b2b2b2;
    font-size: 11.5px;
    margin-bottom: 16px;
  }
  .msg-row {
    display: flex;
    align-items: flex-start;
    margin-bottom: 16px;
  }
  .msg-row.right {
    justify-content: flex-end;
  }
  
  /* 原生微信头像 40px，圆角 4px */
  .avatar-box {
    width: 40px;
    height: 40px;
    border-radius: 4px;
    flex-shrink: 0;
    overflow: hidden;
    background: #d8d8d8;
  }
  .avatar-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }

  .bubble-container {
    margin-left: 10px;
    max-width: 275px;
    position: relative;
  }
  .msg-row.right .bubble-container {
    margin-left: 0;
    margin-right: 10px;
  }
  .bubble {
    background-color: #ffffff;
    padding: 10px 13px;
    border-radius: 5px;
    font-size: 14.5px;
    line-height: 1.55;
    color: #191919;
    box-shadow: 0 1px 2px rgba(0,0,0,0.05);
    position: relative;
    word-break: break-all;
  }
  .msg-row.right .bubble {
    background-color: #95ec69;
  }
  .bubble::before {
    content: "";
    position: absolute;
    left: -6px;
    top: 13px;
    width: 0;
    height: 0;
    border-top: 5px solid transparent;
    border-bottom: 5px solid transparent;
    border-right: 6px solid #ffffff;
  }
  .msg-row.right .bubble::before {
    left: auto;
    right: -6px;
    border-right: none;
    border-left: 6px solid #95ec69;
  }
  
  /* 重点手绘红划线 */
  .red-highlight {
    border-bottom: 2px solid #eb3333;
    padding-bottom: 1px;
  }
</style>
</head>
<body>
  <div class="time-stamp">昨天 20:45</div>
  
  <!-- 男友发来质问 1 -->
  <div class="msg-row">
    <div class="avatar-box" id="avatar_bf1">
      <img class="avatar-img" src="https://images.unsplash.com/photo-1539571696357-5a69c17a67c6?auto=format&fit=crop&w=120&q=80" />
    </div>
    <div class="bubble-container">
      <div class="bubble">
        你今天到底什么意思？<span class="red-highlight">我妈让你洗个碗、擦下桌子怎么了？</span>那是把你当自家人，也是看你眼里有没有活儿、贤不贤惠！
      </div>
    </div>
  </div>

  <!-- 男友发来质问 2 -->
  <div class="msg-row">
    <div class="avatar-box" id="avatar_bf2">
      <img class="avatar-img" src="https://images.unsplash.com/photo-1539571696357-5a69c17a67c6?auto=format&fit=crop&w=120&q=80" />
    </div>
    <div class="bubble-container">
      <div class="bubble">
        长辈说你两句，你怎么拎包直接走人了？<span class="red-highlight">连这点教养都没有？</span>我妈气得高血压都犯了，你赶紧买点水果回来给她认个错！
      </div>
    </div>
  </div>

  <!-- 女生霸气回怼 -->
  <div class="msg-row right">
    <div class="bubble-container">
      <div class="bubble">
        第一，我是第一次上门做客的客人，带了两千块的烟酒礼品，不是你家雇的免费保姆！<br><br>
        第二，全家人吃完往沙发一躺，使唤客人洗碗，到底谁没有教养？这门服从性测试我不考了，留着你妈慢慢招保姆吧！<br><br>
        分手，互删，别再恶心我。
      </div>
    </div>
    <div class="avatar-box" id="avatar_gf">
      <img class="avatar-img" src="https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=120&q=80" />
    </div>
  </div>
</body>
</html>
"""

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 390, "height": 600}, device_scale_factor=2)
    page.set_content(html_wechat)
    
    avatar_elements = []
    for elem_id in ["#avatar_bf1", "#avatar_bf2", "#avatar_gf"]:
        box = page.locator(elem_id).bounding_box()
        if box:
            avatar_elements.append({
                "id": elem_id,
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

for i, item in enumerate(avatar_elements):
    x, y, w, h = item["x"], item["y"], item["w"], item["h"]
    cx, cy = x + w // 2, y + h // 2
    
    # 手指涂鸦笔刷宽度约为头像的 45%
    brush_w = int(w * 0.45)
    
    # 模拟手指在微信聊天截图上抹马赛克的真实手势
    if i == 0:
        # 男友1：从左上向右下重抹，再回拉一笔，带自然随机溢出
        mask_draw.line([(x + 4, y + 10), (cx - 2, cy - 3), (x + w - 4, cy + 5), (cx + 3, y + h - 5)], fill=255, width=brush_w)
        mask_draw.line([(x + w - 5, y + 8), (cx + 2, cy), (x + 8, cy + 6), (x + 14, y + h - 4)], fill=255, width=brush_w)
        mask_draw.ellipse((x + 4, y + 4, x + w - 4, y + h - 4), fill=255)
        # 边缘指尖划出
        mask_draw.line([(x + w - 4, cy + 2), (x + w + 5, cy - 2)], fill=255, width=brush_w // 2)

    elif i == 1:
        # 男友2：稍不同的手势，横向扫抹结合斜向回抹
        mask_draw.line([(x + 2, cy - 6), (cx + 2, cy - 3), (x + w - 3, cy - 4)], fill=255, width=brush_w)
        mask_draw.line([(x + w - 4, cy + 6), (cx - 2, cy + 4), (x + 5, cy + 8)], fill=255, width=brush_w)
        mask_draw.line([(cx - 3, y + 5), (cx + 2, y + h - 5)], fill=255, width=brush_w)
        mask_draw.ellipse((x + 5, y + 5, x + w - 5, y + h - 5), fill=255)
        # 底部指尖划出
        mask_draw.line([(cx, y + h - 4), (cx - 3, y + h + 5)], fill=255, width=brush_w // 2)

    else:
        # 女生：由右向左打圈滑抹
        mask_draw.line([(x + w - 4, y + 9), (cx, cy - 2), (x + 5, cy + 6), (cx - 2, y + h - 5)], fill=255, width=brush_w)
        mask_draw.line([(x + 6, y + 8), (cx + 3, cy + 2), (x + w - 5, cy + 4)], fill=255, width=brush_w)
        mask_draw.ellipse((x + 4, y + 4, x + w - 4, y + h - 4), fill=255)
        # 左侧指尖轻微划出
        mask_draw.line([(x + 4, cy - 2), (x - 4, cy + 3)], fill=255, width=brush_w // 2)

# 马赛克颗粒度 11，非常具有手机原生涂抹质感
block_size = 11
small = img.resize((max(1, W // block_size), max(1, H // block_size)), Image.NEAREST)
mosaic_layer = small.resize((W, H), Image.NEAREST)

final_img = Image.composite(mosaic_layer, img, mask)
final_img.save(temp_final)
shutil.copy2(temp_final, output_target)

for t in [temp_clean, temp_final]:
    if os.path.exists(t):
        os.remove(t)

print("Rendered WeChat chat with accurately centered natural doodle mosaic successfully:", output_target)
