import base64
import os
import threading
import webbrowser
from email.message import EmailMessage

from flask import Flask, request, render_template_string
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# ===== Gmailスコープ =====
SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

app = Flask(__name__)

# ===== HTML =====
HTML = """
<!doctype html>
<html>
<head>
  <title>メール送信システム</title>
</head>
<body>
  <h1>Gmail送信フォーム</h1>

  <form method="post">
    <label>宛先:</label><br>
    <input type="email" name="to" required><br><br>

    <label>件名:</label><br>
    <input type="text" name="subject" required><br><br>

    <label>本文:</label><br>
    <textarea name="body" rows="6" cols="40" required></textarea><br><br>

    <button type="submit">送信</button>
  </form>

  {% if result %}
    <p style="color:green;">送信成功！ Message ID: {{ result }}</p>
  {% endif %}

  {% if error %}
    <p style="color:red;">エラー: {{ error }}</p>
  {% endif %}
</body>
</html>
"""

# ===== Gmail認証 =====
def get_gmail_service():
    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "credentials.json", SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open("token.json", "w") as token:
            token.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)

# ===== メール作成 =====
def create_message(to, subject, body):
    message = EmailMessage()
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    encoded = base64.urlsafe_b64encode(message.as_bytes()).decode()
    return {"raw": encoded}

# ===== メール送信 =====
def send_email(to, subject, body):
    service = get_gmail_service()
    message = create_message(to, subject, body)

    sent = service.users().messages().send(
        userId="me",
        body=message
    ).execute()

    return sent.get("id")

# ===== ルーティング =====
@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    error = None

    if request.method == "POST":
        try:
            to = request.form["to"]
            subject = request.form["subject"]
            body = request.form["body"]

            result = send_email(to, subject, body)

        except Exception as e:
            error = str(e)

    return render_template_string(HTML, result=result, error=error)

# ===== 自動でブラウザ開く =====
def open_browser():
    webbrowser.open("http://127.0.0.1:5000")

if __name__ == "__main__":
    threading.Timer(1, open_browser).start()
    app.run(debug=False, use_reloader=False)