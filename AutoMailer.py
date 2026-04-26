import os
import time
import random
import datetime
import smtplib
import pandas as pd

from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from email.header import Header


# =========================================================
# AutoMailer - Basic Configuration by Ethan
# =========================================================

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = xxx

SENDER_EMAIL = "your_email@gmail.com"
SENDER_PASSWORD = "your_app_password"

EMAIL_SUBJECT = "Collaboration Opportunity"


# =========================================================
# File Configuration
# =========================================================

EXCEL_FILE_NAME = "maillist.xlsx"
HTML_TEMPLATE_NAME = "email_template.html"
IMAGE_FILE_NAME = "collaboration_brief_sample.jpg"


# =========================================================
# Delay Configuration
# =========================================================

MIN_DELAY = 44
MAX_DELAY = 60


# =========================================================
# Path Configuration
# =========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

EXCEL_FILE = os.path.join(BASE_DIR, EXCEL_FILE_NAME)
HTML_TEMPLATE_FILE = os.path.join(BASE_DIR, HTML_TEMPLATE_NAME)
IMAGE_FILE = os.path.join(BASE_DIR, IMAGE_FILE_NAME)


# =========================================================
# Helper Functions
# =========================================================

def check_required_files():
    missing_files = []

    if not os.path.exists(EXCEL_FILE):
        missing_files.append(EXCEL_FILE_NAME)

    if not os.path.exists(HTML_TEMPLATE_FILE):
        missing_files.append(HTML_TEMPLATE_NAME)

    if not os.path.exists(IMAGE_FILE):
        missing_files.append(IMAGE_FILE_NAME)

    if missing_files:
        raise FileNotFoundError(
            "❌ Missing required file(s): "
            + ", ".join(missing_files)
        )


def check_email_config():
    if "your_email" in SENDER_EMAIL or "your_app_password" in SENDER_PASSWORD:
        raise ValueError("❌ Please update email config before running.")


def load_email_template():
    with open(HTML_TEMPLATE_FILE, "r", encoding="utf-8") as f:
        return f.read()


def get_latest_result_file():
    result_dir = os.path.join(BASE_DIR, "send_results")

    if not os.path.exists(result_dir):
        return None

    result_files = [
        f for f in os.listdir(result_dir)
        if f.startswith("send_result_") and f.endswith(".xlsx")
    ]

    if not result_files:
        return None

    latest_file = max(
        result_files,
        key=lambda f: os.path.getmtime(os.path.join(result_dir, f))
    )

    return os.path.join(result_dir, latest_file)


def load_maillist():
    df = pd.read_excel(EXCEL_FILE)

    required_columns = ["ID", "Email"]
    for col in required_columns:
        if col not in df.columns:
            raise ValueError(f"❌ Missing column: {col}")

    df["ID"] = df["ID"].fillna("").astype(str).str.strip()
    df["Email"] = df["Email"].fillna("").astype(str).str.strip()

    df = df[df["Email"] != ""].copy()

    latest_result_file = get_latest_result_file()

    if latest_result_file:
        print(f"📂 Continuing from: {os.path.basename(latest_result_file)}")

        result_df = pd.read_excel(latest_result_file)

        if "Status" in result_df.columns:
            result_df = result_df[["ID", "Email", "Status"]]
            df = pd.merge(df, result_df, on=["ID", "Email"], how="left", sort=False)
            df["Status"] = df["Status"].fillna(0).astype(int)
        else:
            df["Status"] = 0
    else:
        df["Status"] = 0

    return df


def create_result_file_path():
    result_dir = os.path.join(BASE_DIR, "send_results")

    if not os.path.exists(result_dir):
        os.makedirs(result_dir)

    now_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join(result_dir, f"send_result_{now_str}.xlsx")


def save_progress(df, result_path):
    df.to_excel(result_path, index=False)


def send_email(to_email, recipient_name, email_template):
    msg = MIMEMultipart("related")
    msg["From"] = SENDER_EMAIL
    msg["To"] = to_email
    msg["Subject"] = Header(EMAIL_SUBJECT, "utf-8")

    html_body = email_template.replace("{{name}}", recipient_name)

    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with open(IMAGE_FILE, "rb") as f:
        img = MIMEImage(f.read())
        img.add_header("Content-ID", "<brief_image>")
        img.add_header("Content-Disposition", "inline", filename=IMAGE_FILE_NAME)
        msg.attach(img)

    with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT) as server:
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.sendmail(SENDER_EMAIL, to_email, msg.as_string())


# =========================================================
# Main Program
# =========================================================

if __name__ == "__main__":
    print("🚀 AutoMailer started...\n")

    check_email_config()
    check_required_files()

    email_template = load_email_template()
    df = load_maillist()
    result_path = create_result_file_path()

    total_count = len(df)
    sent_count = int(df["Status"].sum())

    print(f"📋 Total: {total_count}")
    print(f"✅ Sent: {sent_count}")
    print(f"📨 Remaining: {total_count - sent_count}\n")

    save_progress(df, result_path)

    remaining_indices = df[df["Status"] != 1].index.tolist()

    for current_number, index in enumerate(remaining_indices, start=1):
        row = df.loc[index]

        recipient_name = row["ID"]
        email = row["Email"]

        print(f"📨 {current_number}/{len(remaining_indices)} → {recipient_name}")

        try:
            send_email(email, recipient_name, email_template)
            df.at[index, "Status"] = 1
            print("✅ Success")

        except Exception as e:
            df.at[index, "Status"] = 0
            print(f"❌ Failed: {e}")

        save_progress(df, result_path)

        if current_number < len(remaining_indices):
            delay = random.randint(MIN_DELAY, MAX_DELAY)
            time.sleep(delay)

    print("\n🎉 Done!")