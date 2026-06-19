import os
import requests
from datetime import date, datetime
import pytz

TODOIST_TOKEN = os.environ["TODOIST_TOKEN"]
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

MOSCOW_TZ = pytz.timezone("Europe/Moscow")

PRIORITY_EMOJI = {4: "🔴", 3: "🟠", 2: "🟡", 1: "⚪"}


def get_tasks():
    headers = {"Authorization": f"Bearer {TODOIST_TOKEN}"}
    resp = requests.get(
        "https://api.todoist.com/rest/v2/tasks",
        headers=headers,
        params={"filter": "(today | overdue)"},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def parse_due_date(due: dict) -> date:
    raw = due.get("date", "")
    if "T" in raw:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return dt.astimezone(MOSCOW_TZ).date()
    return date.fromisoformat(raw)


def parse_due_time(due: dict) -> str:
    raw = due.get("date", "")
    if "T" in raw:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return dt.astimezone(MOSCOW_TZ).strftime("%H:%M")
    return ""


def build_digest(tasks: list) -> str:
    today = datetime.now(MOSCOW_TZ).date()
    overdue, today_tasks = [], []

    for task in tasks:
        due = task.get("due")
        if not due:
            continue
        due_date = parse_due_date(due)
        due_time = parse_due_time(due)
        entry = {
            "content": task["content"],
            "priority": task.get("priority", 1),
            "due_date": due_date,
            "due_time": due_time,
        }
        if due_date < today:
            entry["overdue_days"] = (today - due_date).days
            overdue.append(entry)
        else:
            today_tasks.append(entry)

    # higher priority number = more urgent in Todoist API (4=p1, 1=p4)
    overdue.sort(key=lambda x: (-x["priority"], -x["overdue_days"]))
    today_tasks.sort(key=lambda x: (-x["priority"], x["due_time"]))

    lines = [f"🌅 *Утренний дайджест — {today.strftime('%d.%m.%Y')}*\n"]

    if overdue:
        lines.append("*🔴 ПРОСРОЧЕНО:*")
        for t in overdue:
            em = PRIORITY_EMOJI.get(t["priority"], "⚪")
            days = t["overdue_days"]
            lines.append(f"{em} {t['content']} _({days} дн. просрочено)_")
        lines.append("")

    if today_tasks:
        lines.append("*📋 СЕГОДНЯ:*")
        for t in today_tasks:
            em = PRIORITY_EMOJI.get(t["priority"], "⚪")
            time_str = f" в {t['due_time']}" if t["due_time"] else ""
            lines.append(f"{em} {t['content']}{time_str}")

    if not overdue and not today_tasks:
        lines.append("✅ Задач на сегодня нет — чистый день!")

    return "\n".join(lines)


def send_telegram(text: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    resp = requests.post(
        url,
        json={"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "Markdown"},
        timeout=10,
    )
    resp.raise_for_status()
    print(f"Отправлено ✅  message_id={resp.json()['result']['message_id']}")


if __name__ == "__main__":
    tasks = get_tasks()
    digest = build_digest(tasks)
    print(digest)
    send_telegram(digest)
