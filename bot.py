import os, requests

TOKEN = os.environ["LINE_ACCESS_TOKEN"]

def get_pm25():
    r = requests.get(
        "https://air-quality-api.open-meteo.com/v1/air-quality",
        params={
            "latitude": 13.7563, "longitude": 100.5018,
            "hourly": "pm2_5",
            "timezone": "Asia/Bangkok",
            "forecast_days": 3,
        }, timeout=20)
    r.raise_for_status()
    h = r.json()["hourly"]["pm2_5"]

    def avg(i):
        vals = [v for v in h[i*24:(i+1)*24] if v is not None]
        return round(sum(vals) / len(vals)) if vals else None

    return avg(0), avg(1), avg(2)   # วันนี้, พรุ่งนี้, มะรืนนี้

def level(v):
    # เกณฑ์ PM2.5 เฉลี่ย 24 ชม. (ควรตรวจสอบเกณฑ์ล่าสุดของกรมควบคุมมลพิษอีกครั้ง)
    if v <= 15:   return "คุณภาพอากาศดีมาก", "#1E88E5", "ออกกำลังกายและทำกิจกรรมกลางแจ้งได้ตามปกติ"
    if v <= 25:   return "คุณภาพอากาศดี", "#43A047", "ทำกิจกรรมกลางแจ้งได้ตามปกติ"
    if v <= 37.5: return "คุณภาพอากาศปานกลาง", "#FBC02D", "กลุ่มเสี่ยงควรสังเกตอาการ"
    if v <= 75:   return "เริ่มมีผลกระทบต่อสุขภาพ", "#FB8C00", "สวมหน้ากาก N95 เมื่อออกนอกบ้าน และลดกิจกรรมกลางแจ้งนาน ๆ"
    return "มีผลกระทบต่อสุขภาพ", "#E53935", "งดกิจกรรมกลางแจ้ง สวมหน้ากาก N95 และพิจารณาทำงานจากที่บ้าน"

def build_flex(today, tmr):
    text, color, advice = level(tmr)
    diff = tmr - today
    if diff > 0:   trend = f"เพิ่มขึ้นจากวันนี้ {diff} µg/m³"
    elif diff < 0: trend = f"ลดลงจากวันนี้ {abs(diff)} µg/m³"
    else:          trend = "ใกล้เคียงกับวันนี้"

    return {
        "type": "flex",
        "altText": f"พยากรณ์ฝุ่นพรุ่งนี้: PM2.5 {tmr} µg/m³",
        "contents": {
            "type": "bubble",
            "body": {
                "type": "box", "layout": "vertical", "spacing": "md",
                "contents": [
                    {"type": "text", "text": "พยากรณ์ฝุ่นพรุ่งนี้ • กรุงเทพฯ", "weight": "bold"},
                    {"type": "text", "text": str(tmr), "size": "4xl", "weight": "bold", "color": color},
                    {"type": "text", "text": "µg/m³ (PM2.5 เฉลี่ยพรุ่งนี้)", "size": "xs", "color": "#888888"},
                    {"type": "text", "text": text, "weight": "bold", "color": color},
                    {"type": "text", "text": trend, "size": "sm", "color": "#555555"},
                    {"type": "separator"},
                    {"type": "text", "text": "คำแนะนำ", "weight": "bold", "size": "sm"},
                    {"type": "text", "text": advice, "wrap": True, "size": "sm"},
                    {"type": "text", "text": "ที่มา: Open-Meteo (ค่าจากแบบจำลอง)", "size": "xxs", "color": "#999999"},
                ],
            },
            "footer": {
                "type": "box", "layout": "vertical",
                "contents": [{
                    "type": "button", "style": "primary",
                    "action": {"type": "uri", "label": "ดูข้อมูลสถานีวัดจริง",
                               "uri": "https://air4thai.pcd.go.th/"},
                }],
            },
        },
    }

def broadcast(message):
    r = requests.post(
        "https://api.line.me/v2/bot/message/broadcast",
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
        json={"messages": [message]}, timeout=20)
    print(r.status_code, r.text)

if __name__ == "__main__":
    today, tmr, _ = get_pm25()
    if today is None or tmr is None:
        raise SystemExit("ดึงข้อมูลไม่สำเร็จ ข้ามการส่ง")
    broadcast(build_flex(today, tmr))
