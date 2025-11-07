# vipbot_table.py
import time
import asyncio
import random
import requests
from telegram import Bot
from PIL import Image, ImageDraw, ImageFont
import io

# ================= CONFIG =================
BOT_TOKEN = "8133838497:AAEHiY7RV4yGeM9yVeCI9XuQtze9W7gOYKg"
CHANNEL_ID = "-1003192728290"
POLL_INTERVAL = 12          # seconds between API polls
HISTORY_ROWS = 6            # how many rows to show in the table image
BASE_AMOUNT = 10            # initial investment amount
API_URL_TEMPLATE = "https://draw.ar-lottery01.com/WinGo/WinGo_1M/GetHistoryIssuePage.json?ts={ts}"
# ==========================================

bot = Bot(token=BOT_TOKEN)

predictions = {}
history = []
current_amount = BASE_AMOUNT


# ✅ Load Font Helper
def load_font(size):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/system/fonts/Roboto-Bold.ttf",
        "/system/fonts/Roboto-Regular.ttf"
    ]
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except:
            continue
    return ImageFont.load_default()


# ✅ Fetch latest results safely
def fetch_latest_results():
    try:
        url = API_URL_TEMPLATE.format(ts=int(time.time()))
        r = requests.get(url, timeout=10)
        data = r.json()
        return data.get("data", {}).get("list", [])
    except Exception as e:
        print("Fetch error:", e)
        return []


# ✅ Parse number from API data
def parse_number(item):
    for k in ("number", "openNumber", "num", "result", "open_number"):
        if k in item:
            try:
                return int(str(item[k]).strip()[-1])
            except:
                pass
    return None


# ✅ Generate random prediction
def generate_prediction():
    number = random.randint(0, 9)
    size = "BIG" if number >= 5 else "SMALL"
    color = random.choice(["Red", "Green", "Violet"])
    return {"number": number, "size": size, "color": color}


# ✅ Create table image (fixed layout + color consistency)
def create_table_image(history_rows, title="Badon VIP Wingo 1 Minute"):
    width = 1200
    header_height = 200
    row_height = 80
    rows = max(len(history_rows), 1)
    height = header_height + rows * row_height + 80

    img = Image.new("RGB", (width, height), (18, 24, 38))
    draw = ImageDraw.Draw(img)

    f_title = load_font(44)
    f_sub = load_font(20)
    f_col_head = load_font(22)
    f_cell = load_font(22)
    f_badge = load_font(20)

    # Banner
    draw.rectangle([0, 0, width, header_height], fill=(10, 53, 140))
    draw.text((40, 30), title, font=f_title, fill=(255, 215, 0))
    draw.text((40, 100),
              "OFFICIAL CHANNEL: @BadonMods",
              font=f_sub, fill=(230, 230, 230))

    # Table header
    col_x = [50, 450, 720, 950]
    y = header_height + 10
    draw.rectangle([20, y, width - 20, y + row_height], fill=(6, 34, 96))
    headers = ["PERIOD", "INVESTMENT", "AMOUNT", "RESULT"]
    for i, h in enumerate(headers):
        draw.text((col_x[i], y + 25), h, font=f_col_head, fill=(255, 255, 255))

    # Table rows
    y += row_height
    for i, r in enumerate(history_rows):
        bg_color = (245, 245, 245) if i % 2 == 0 else (255, 255, 255)
        draw.rectangle([20, y, width - 20, y + row_height], fill=bg_color)
        draw.text((col_x[0], y + 25), str(r.get("period", "-")), font=f_cell, fill=(0, 0, 0))
        draw.text((col_x[1], y + 25), str(r.get("investment", "-")), font=f_cell, fill=(0, 0, 0))
        draw.text((col_x[2], y + 25), str(r.get("amount", "-")), font=f_cell, fill=(0, 0, 0))

        result = r.get("result", "")
        badge_color = (120, 120, 120)
        if result.upper() == "WIN":
            badge_color = (21, 140, 84)
        elif result.upper() == "LOSE":
            badge_color = (220, 60, 60)

        bx, by, bw, bh = col_x[3], y + 20, 110, 36
        draw.rounded_rectangle([bx, by, bx + bw, by + bh], radius=10, fill=badge_color)
        tw, th = draw.textsize(result or "-", font=f_badge)
        draw.text((bx + (bw - tw) / 2, by + (bh - th) / 2), result or "-", font=f_badge, fill=(255, 255, 255))
        y += row_height

    draw.text((40, height - 30), "Badon VIP • Auto-generated • Play at your own risk",
              font=load_font(18), fill=(200, 200, 200))

    bio = io.BytesIO()
    img.save(bio, format="PNG")
    bio.seek(0)
    return bio


# ✅ Send Image + Caption
def send_image_and_caption(img_io, caption=""):
    try:
        bot.send_photo(chat_id=CHANNEL_ID, photo=img_io, caption=caption)
        print("✅ Sent image.")
    except Exception as e:
        print("❌ Telegram send error:", e)


# ✅ Main Async Loop (fixed logic order)
async def run_bot():
    global current_amount
    print("🚀 Badon VIP Bot Started")
    last_issue = None

    while True:
        try:
            data = fetch_latest_results()
            if not data:
                await asyncio.sleep(POLL_INTERVAL)
                continue

            latest = data[0]
            issue_raw = latest.get("issueNumber") or latest.get("issue") or latest.get("issueNo")
            latest_issue = int(issue_raw) if issue_raw else None

            if latest_issue:
                next_period = latest_issue + 1

                # --- Prediction Stage ---
                if next_period not in predictions:
                    pred = generate_prediction()
                    predictions[next_period] = {
                        "period": next_period,
                        "number": pred["number"],
                        "size": pred["size"],
                        "color": pred["color"],
                        "amount": current_amount,
                    }

                    preview = [{
                        "period": next_period,
                        "investment": pred["size"],
                        "amount": current_amount,
                        "result": "PENDING"
                    }] + history[:HISTORY_ROWS - 1]

                    imgio = create_table_image(preview)
                    caption = (f"🎯 𝗕𝗮𝗱𝗼𝗻 𝗩𝗜𝗣 𝗣𝗿𝗲𝗱𝗶𝗰𝘁𝗶𝗼𝗻\n"
                               f"Period: {next_period}\n"
                               f"Investment: {pred['size']}  |  Amount: {current_amount}\n"
                               f"Prediction Number: {pred['number']}\nPlay at your own risk ⚠️")
                    send_image_and_caption(imgio, caption)
                    print(f"📡 Posted Prediction → {next_period}")

                # --- Result Stage ---
                if latest_issue in predictions:
                    actual_num = parse_number(latest)
                    if actual_num is not None:
                        actual_size = "BIG" if actual_num >= 5 else "SMALL"
                        pred = predictions[latest_issue]
                        status = "WIN" if pred["size"] == actual_size else "LOSE"

                        history.insert(0, {
                            "period": latest_issue,
                            "investment": pred["size"],
                            "amount": pred["amount"],
                            "result": status
                        })
                        history[:] = history[:HISTORY_ROWS]

                        imgio = create_table_image(history)
                        caption = (f"📊 𝗕𝗮𝗱𝗼𝗻 𝗩𝗜𝗣 𝗥𝗲𝘀𝘂𝗹𝘁\n"
                                   f"Period: {latest_issue}\n"
                                   f"Actual Number: {actual_num} ({actual_size})\n"
                                   f"Prediction: {pred['number']} ({pred['size']}) → {status}")
                        send_image_and_caption(imgio, caption)
                        print(f"✅ Posted Result → {latest_issue} ({status})")

                        # Update amount logic
                        if status == "LOSE":
                            current_amount = pred["amount"] * 3
                        else:
                            current_amount = BASE_AMOUNT

                        del predictions[latest_issue]

            await asyncio.sleep(POLL_INTERVAL)

        except Exception as e:
            print("⚠️ Loop Error:", e)
            await asyncio.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    asyncio.run(run_bot())