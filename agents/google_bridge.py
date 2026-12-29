"""Google Calendar + Gmail adapter for the Personal Secretary agent."""
import base64
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCOPES = [
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/gmail.readonly",
]


def notify_mac(title, message):
    """Show a native macOS notification (best-effort, no-op off macOS)."""
    safe_title = title.replace("\\", "\\\\").replace('"', '\\"')
    safe_msg = message.replace("\\", "\\\\").replace('"', '\\"')
    try:
        subprocess.run(
            ["osascript", "-e", f'display notification "{safe_msg}" with title "{safe_title}"'],
            capture_output=True,
            timeout=5,
        )
    except Exception:
        pass


def get_credentials(credentials_path="credentials.json", token_path="token.json"):
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError as e:
        raise SystemExit(
            "Missing Google API packages. Run: .venv/bin/pip install google-api-python-client google-auth-oauthlib"
        ) from e

    cred_file = Path(credentials_path)
    tok_file = Path(token_path)
    creds = Credentials.from_authorized_user_file(str(tok_file), SCOPES) if tok_file.exists() else None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not cred_file.exists():
                raise SystemExit(
                    f"Missing {cred_file}. Download your OAuth Desktop credentials.json from Google Cloud Console and place it here."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(cred_file), SCOPES)
            creds = flow.run_local_server(port=0)
        tok_file.write_text(creds.to_json(), encoding="utf-8")
    return creds


def _event_bounds(item):
    start = item.get("start", {}).get("dateTime") or item.get("start", {}).get("date")
    end = item.get("end", {}).get("dateTime") or item.get("end", {}).get("date")
    return start, end


def classify_calendar_items(items):
    """Split raw Google Calendar API items into confirmed events and pending invites."""
    events, invites = [], []
    for item in items:
        if item.get("status") == "cancelled":
            continue
        start, end = _event_bounds(item)
        if not start or not end or "T" not in start:
            continue
        me = next((a for a in item.get("attendees", []) if a.get("self")), None)
        title = item.get("summary") or "(No title)"
        organizer = item.get("organizer", {}).get("email", "unknown")
        if me and me.get("responseStatus") == "needsAction":
            invites.append({
                "id": item["id"],
                "title": title,
                "organizer": organizer,
                "start": start,
                "end": end,
                "status": "pending",
            })
        elif not me or me.get("responseStatus") == "accepted":
            events.append({
                "id": item["id"],
                "title": title,
                "start": start,
                "end": end,
                "source": "calendar",
            })
    return events, invites


def _extract_body(payload):
    if payload.get("body", {}).get("data"):
        raw = base64.urlsafe_b64decode(payload["body"]["data"] + "==")
        return raw.decode("utf-8", errors="replace")
    for part in payload.get("parts", []):
        if part.get("mimeType") == "text/plain" and part.get("body", {}).get("data"):
            raw = base64.urlsafe_b64decode(part["body"]["data"] + "==")
            return raw.decode("utf-8", errors="replace")
    return ""


def parse_gmail_message(msg, school_domains=(".edu",)):
    headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
    sender = headers.get("from", "unknown")
    is_school = any(dom.lower() in sender.lower() for dom in school_domains)
    return {
        "id": msg["id"],
        "source": "school" if is_school else "gmail",
        "from": sender,
        "subject": headers.get("subject", "(No subject)"),
        "snippet": msg.get("snippet", ""),
        "received": headers.get("date", ""),
        "body": _extract_body(msg.get("payload", {}))[:4000] or msg.get("snippet", ""),
    }


def load_google_day(
    credentials_path="credentials.json",
    token_path="token.json",
    days_ahead=7,
    max_emails=20,
    school_domains=(".edu",),
):
    """Fetch upcoming Google Calendar events/invites and recent Gmail messages."""
    from googleapiclient.discovery import build

    creds = get_credentials(credentials_path, token_path)
    cal = build("calendar", "v3", credentials=creds)
    gmail = build("gmail", "v1", credentials=creds)

    now = datetime.now(timezone.utc)
    time_min = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    time_max = (now + timedelta(days=days_ahead)).isoformat()

    cal_resp = cal.events().list(
        calendarId="primary",
        timeMin=time_min,
        timeMax=time_max,
        singleEvents=True,
        orderBy="startTime",
    ).execute()
    events, invites = classify_calendar_items(cal_resp.get("items", []))

    gmail_resp = gmail.users().messages().list(
        userId="me",
        q="newer_than:1d -category:promotions -category:social",
        maxResults=max_emails,
    ).execute()
    emails = []
    for ref in gmail_resp.get("messages", []):
        full = gmail.users().messages().get(userId="me", id=ref["id"], format="full").execute()
        emails.append(parse_gmail_message(full, school_domains=school_domains))

    def accept_on_google(invite_id):
        ev = cal.events().get(calendarId="primary", eventId=invite_id).execute()
        attendees = ev.get("attendees", [])
        for a in attendees:
            if a.get("self"):
                a["responseStatus"] = "accepted"
        cal.events().patch(
            calendarId="primary",
            eventId=invite_id,
            body={"attendees": attendees},
        ).execute()

    data = {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "events": events,
        "invites": invites,
        "emails": emails,
    }
    return data, accept_on_google
