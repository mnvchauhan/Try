from flask import Flask, render_template, request
import pymysql
from datetime import datetime
import pytz
import requests
from dotenv import load_dotenv
import os

# Load env
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"), override=True)

ist = pytz.timezone("Asia/Kolkata")
app = Flask(__name__)

# ------------------ UTIL FUNCTIONS (FIRST) ------------------

def get_client_ip():
    if request.headers.get("X-Forwarded-For"):
        return request.headers.get("X-Forwarded-For").split(",")[0].strip()
    if request.headers.get("X-Real-IP"):
        return request.headers.get("X-Real-IP")
    return request.remote_addr


def get_country(ip):
    if ip.startswith(("127.", "192.168.", "10.")):
        return "Local"

    try:
        res = requests.get(f"https://ipinfo.io/{ip}/json", timeout=3)
        return res.json().get("country", "Unknown")
    except:
        return "Unknown"


# ------------------ DB ------------------

def getConnection():
    return pymysql.connect(
        host=os.environ["dbhost"],
        user=os.environ["dbuser"],
        password=os.environ["dbpassword"],
        database=os.environ["dbname"]
    )


def init_db():
    conn = getConnection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            date DATE NOT NULL,
            time TIME NOT NULL,
            ip VARCHAR(45) NOT NULL,
            country VARCHAR(50),
            pId VARCHAR(25),
            uId VARCHAR(25),
            status VARCHAR(20)
        );
    """)
    conn.commit()
    cur.close()
    conn.close()


# ------------------ ROUTES ------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/ending")
def ending():
    pid = request.args.get("pid")
    uid = request.args.get("uid")
    st = request.args.get("st")

    status_map = {
        "111": "Completed",
        "222": "Terminated",
        "333": "Quota Full"
    }
    status = status_map.get(st, "Unknown")

    now = datetime.now(ist)
    date = now.strftime("%Y-%m-%d")
    time = now.strftime("%H:%M:%S")

    ip = get_client_ip()
    country = get_country(ip)

    conn = getConnection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO users (date, time, ip, country, pId, uId, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (date, time, ip, country, pid, uid, status)
    )
    conn.commit()
    cur.close()
    conn.close()

    return render_template(
        "ending.html",
        pid=pid,
        uid=uid,
        status=status,
        date=date,
        time=time,
        ip=ip,
        country=country
    )


# ------------------ RUN ------------------

if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=50001, host="0.0.0.0")
