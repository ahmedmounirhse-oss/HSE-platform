from fastapi import FastAPI, Form, UploadFile, File
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import psycopg2
import shutil
import os

app = FastAPI()

# ================= DB =================
conn = psycopg2.connect(
    host="localhost",
    database="HSE_platform",
    user="postgres",
    password="2032011"
)

# ================= STATIC =================
UPLOAD_DIR = "uploads"
STATIC_DIR = "static"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


# ================= HOME =================
@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <html>
    <head>
        <title>HSE Platform</title>
        <style>
            body {
                font-family: Arial;
                background:#eef2f7;
                display:flex;
                justify-content:center;
                align-items:center;
                height:100vh;
            }

            .card {
                background:white;
                padding:25px;
                width:380px;
                border-radius:12px;
                box-shadow:0 4px 12px rgba(0,0,0,0.12);
            }

            .logo {
                text-align:center;
                margin-bottom:10px;
            }

            .subtitle {
                text-align:center;
                font-size:13px;
                margin-bottom:15px;
                color:gray;
            }

            input, textarea {
                width:100%;
                padding:8px;
                margin-bottom:10px;
                border:1px solid #ddd;
                border-radius:6px;
            }

            button {
                width:100%;
                padding:10px;
                background:#0d6efd;
                color:white;
                border:none;
                border-radius:8px;
                font-size:16px;
                cursor:pointer;
            }

            button:hover {
                background:#0b5ed7;
            }

            .footer {
                text-align:center;
                margin-top:15px;
                font-size:12px;
                color:gray;
            }

            a {
                display:block;
                text-align:center;
                margin-top:10px;
            }
        </style>
    </head>

    <body>
        <div class="card">

            <div class="logo">
                <img src="/static/logo.png" width="150">
            </div>

            <div class="subtitle">
                Health • Safety • Environment
            </div>

            <h3 style="text-align:center;">🚨 Near Miss Report</h3>

            <form action="/reports" method="post" enctype="multipart/form-data">
                <input name="employee_id" placeholder="Employee Number" required>
                <input name="location" placeholder="Location" required>
                <input name="hazard_type" placeholder="Hazard Type" required>
                <textarea name="description" placeholder="Description" required></textarea>

                <input type="file" name="image">

                <button type="submit">Submit</button>
            </form>

            <a href="/dashboard">📊 Dashboard</a>

            <div class="footer">
                Together we prevent accidents.
            </div>
        </div>
    </body>
    </html>
    """


# ================= SUBMIT =================
@app.post("/reports", response_class=HTMLResponse)
def create_report(
    employee_id: str = Form(...),
    location: str = Form(...),
    hazard_type: str = Form(...),
    description: str = Form(...),
    image: UploadFile = File(None)
):
    cur = conn.cursor()

    cur.execute("SELECT id, name, total_points FROM users WHERE employee_id=%s", (employee_id,))
    user = cur.fetchone()

    if not user:
        cur.close()
        return "<h3>❌ Employee not found</h3><a href='/'>Back</a>"

    user_id, user_name, points = user

    image_path = None
    if image and image.filename:
        path = f"{UPLOAD_DIR}/{image.filename}"
        with open(path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
        image_path = path

    cur.execute("""
        INSERT INTO reports (user_id, location, hazard_type, description, image_url)
        VALUES (%s,%s,%s,%s,%s)
    """, (user_id, location, hazard_type, description, image_path))

    # ⭐ زيادة النقاط
    cur.execute("UPDATE users SET total_points = total_points + 10 WHERE id=%s", (user_id,))
    conn.commit()

    cur.execute("SELECT total_points FROM users WHERE id=%s", (user_id,))
    new_points = cur.fetchone()[0]

    cur.close()

    return f"""
    <html>
    <head>
        <style>
            body {{
                font-family: Arial;
                background:#f4f6f9;
                display:flex;
                justify-content:center;
                align-items:center;
                height:100vh;
            }}

            .card {{
                background:white;
                padding:30px;
                border-radius:12px;
                box-shadow:0 2px 10px rgba(0,0,0,0.1);
                text-align:center;
                width:350px;
            }}

            .name {{
                font-weight:bold;
                color:green;
                margin:10px 0;
                font-size:18px;
            }}

            .points {{
                margin-top:10px;
                font-size:16px;
                color:#0d6efd;
                font-weight:bold;
            }}
        </style>
    </head>

    <body>
        <div class="card">
            <h2>🙏 Thank You</h2>
            <div class="name">{user_name}</div>

            <p>Your report helps prevent accidents.</p>
            <p><b>Safety starts with you 👏</b></p>

            <div class="points">
                ⭐ Your Points: {new_points}
            </div>

            <br>
            <a href="/">Submit another report</a>
        </div>
    </body>
    </html>
    """


# ================= DASHBOARD =================
@app.get("/dashboard", response_class=HTMLResponse)
def dashboard():
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM reports")
    total_reports = cur.fetchone()[0]

    cur.execute("SELECT hazard_type, COUNT(*) FROM reports GROUP BY hazard_type")
    hazard_data = cur.fetchall()

    labels = [x[0] for x in hazard_data]
    values = [x[1] for x in hazard_data]

    # AI Areas
    cur.execute("""
        SELECT location, COUNT(*) c
        FROM reports
        GROUP BY location
        ORDER BY c DESC
        LIMIT 3
    """)
    top_locations = cur.fetchall()

    ai_areas = ""
    for i, x in enumerate(top_locations, 1):
        ai_areas += f"{i}- {x[0]} ({x[1]})<br>"
    if not ai_areas:
        ai_areas = "No data"

    predicted = top_locations[0][0] if top_locations else "N/A"

    recs = []
    for h, _ in hazard_data:
        hz = h.lower()
        if "slip" in hz:
            recs.append("Improve housekeeping.")
        elif "fire" in hz:
            recs.append("Check ignition sources.")
        else:
            recs.append("Increase supervision.")

    actions = "<br>".join(set(["- " + r for r in recs]))

    cur.close()

    return f"""
    <html>
    <head>
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
        <style>
            body {{ font-family: Arial; padding:20px; background:#f4f6f9; }}
            .box {{
                background:#fff3cd;
                padding:15px;
                border-radius:10px;
                margin-top:20px;
            }}
            .pie-small {{ width:280px; margin:auto; }}
        </style>
    </head>

    <body>
        <h1>📊 HSE Dashboard</h1>

        <h3>Total Reports: {total_reports}</h3>

        <h3>🥧 Hazard Percentage</h3>
        <div class="pie-small">
            <canvas id="pieChart"></canvas>
        </div>

        <h3>📊 Hazard Count (Click)</h3>
        <canvas id="barChart"></canvas>

        <div class="box">
            <h3>🤖 Top Risk Areas</h3>
            {ai_areas}
        </div>

        <div class="box">
            <h3>🔮 Predicted Hotspot</h3>
            {predicted}
        </div>

        <div class="box">
            <h3>🛠 Corrective Actions</h3>
            {actions}
        </div>

        <br>
        <a href="/">Back</a>

        <script>
            const labels = {labels};

            new Chart(document.getElementById('pieChart'), {{
                type: 'pie',
                data: {{ labels: labels, datasets: [{{ data: {values} }}] }}
            }});

            new Chart(document.getElementById('barChart'), {{
                type: 'bar',
                data: {{ labels: labels, datasets: [{{ data: {values} }}] }},
                options: {{
                    onClick: (e, el) => {{
                        if(el.length > 0){{
                            const hazard = labels[el[0].index];
                            window.location.href = '/hazard/' + hazard;
                        }}
                    }}
                }}
            }});
        </script>
    </body>
    </html>
    """


# ================= DETAILS =================
@app.get("/hazard/{hazard}", response_class=HTMLResponse)
def details(hazard: str):
    cur = conn.cursor()

    cur.execute("""
        SELECT location, description, created_at, image_url
        FROM reports
        WHERE hazard_type=%s
        ORDER BY created_at DESC
    """, (hazard,))

    data = cur.fetchall()
    cur.close()

    rows = ""
    for d in data:
        img = f"<img src='/{d[3]}' width='100'>" if d[3] else "No image"
        rows += f"<tr><td>{d[0]}</td><td>{d[1]}</td><td>{d[2]}</td><td>{img}</td></tr>"

    return f"""
    <h2>🚨 Reports – {hazard}</h2>
    <table border=1>
    <tr><th>Location</th><th>Description</th><th>Date</th><th>Image</th></tr>
    {rows}
    </table>
    <br><a href='/dashboard'>Back</a>
    """
