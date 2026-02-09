import pandas as pd
import psycopg2

# =========================
# الاتصال بقاعدة البيانات
# =========================
conn = psycopg2.connect(
    host="localhost",
    database="HSE_platform",
    user="postgres",
    password="2032011"   # لو غيرته عدله هنا
)

# =========================
# مسار ملف الاكسيل
# =========================
file_path = r"D:\HSE-Platform\اسماء بترومنت.xlsx"

# قراءة الملف
df = pd.read_excel(file_path)

cur = conn.cursor()

# =========================
# إدخال العمال
# =========================
for index, row in df.iterrows():
    cur.execute(
        """
        INSERT INTO users (employee_id, name, department, password)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (employee_id) DO NOTHING
        """,
        (
            str(row["رقم القيد بترومنت"]),
            str(row["الأسم"]).strip(),
            str(row["القسم"]).strip(),
            "123"
        )
    )

conn.commit()
cur.close()
conn.close()

print("Import completed successfully")
