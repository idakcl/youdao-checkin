"""Youdao Note daily check-in: sync + checkin + ad space, records history."""
import json, os
from datetime import datetime, timedelta, timezone
import requests

def parse_cookie(raw):
    cookies = {}
    for part in raw.replace("\n", ";").split(";"):
        part = part.strip()
        if "=" in part:
            k, v = part.split("=", 1)
            cookies[k.strip()] = v.strip()
    return cookies

def main():
    raw = os.getenv("YOUDAO_COOKIE", "")
    if not raw.strip():
        print("❌ 未配置 YOUDAO_COOKIE"); return 2
    cookies = parse_cookie(raw)
    s = requests.Session()
    r = s.get("https://note.youdao.com/login/acc/pe/getsess?product=YNOTE", cookies=cookies, timeout=20)
    cookies.update(dict(r.cookies))
    sync = s.post("https://note.youdao.com/yws/api/daupromotion?method=sync", cookies=cookies, timeout=20)
    if "error" in sync.text:
        print("❌ Cookie 可能过期"); return 1
    checkin = s.post("https://note.youdao.com/yws/mapi/user?method=checkin", cookies=cookies, timeout=20)
    ad_space = 0
    for _ in range(3):
        ad = s.post("https://note.youdao.com/yws/mapi/user?method=adRandomPrompt", cookies=cookies, timeout=20)
        try: ad_space += ad.json().get("space", 0)
        except ValueError: pass
    sync_space = 0
    try: sync_space = sync.json().get("rewardSpace", 0)
    except ValueError: pass
    checkin_space = 0; total = 0
    try:
        cj = checkin.json(); checkin_space = cj.get("space", 0); total = cj.get("total", 0)
    except ValueError: pass
    space = sync_space + checkin_space + ad_space
    print(f"✅ 有道云笔记签到 +{space/1048576:.2f} MB（同步 {sync_space/1048576:.2f} + 签到 {checkin_space/1048576:.2f} + 广告 {ad_space/1048576:.2f}），累计 {total/1048576:.2f} MB")
    # history
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sign-history.json")
    today = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d")
    try:
        history = json.load(open(path, encoding="utf-8"))
        if not isinstance(history, list): history = []
    except (OSError, ValueError): history = []
    history = [h for h in history if h.get("date") != today]
    history.append({"date": today, "reward_bytes": int(space), "accumulated_bytes": int(total)})
    history.sort(key=lambda h: h.get("date", ""))
    json.dump(history, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
