import os
import json
import hmac
import hashlib
import secrets
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv

from database import get_db, init_db
from astrology_engine import calculate_astrology
from ai_engine import generate_custom_questions, generate_deep_analysis, generate_admin_compatibility_analysis

load_dotenv()
init_db()

def ensure_compatibility_column():
    conn = get_db()
    cursor = conn.cursor()
    cols = [col[1] for col in cursor.execute("PRAGMA table_info(sessions)").fetchall()]
    if "admin_compatibility" not in cols:
        cursor.execute("ALTER TABLE sessions ADD COLUMN admin_compatibility TEXT")
        conn.commit()
    conn.close()

ensure_compatibility_column()

app = FastAPI(title="MindMetric AI")
templates = Jinja2Templates(directory="templates")

ADMIN_USER = os.getenv("ADMIN_USERNAME", "sude")
ADMIN_PASS = os.getenv("ADMIN_PASSWORD", "12345")
SECRET_KEY = os.getenv("SECRET_KEY", "ic-ses-gizli-oturum-anahtari-2026")

def safe_json_loads(raw_text, default_value):
    if not raw_text:
        return default_value
    try:
        return json.loads(raw_text)
    except Exception:
        return default_value

def create_session_token(username: str) -> str:
    signature = hmac.new(SECRET_KEY.encode(), username.encode(), hashlib.sha256).hexdigest()
    return f"{username}:{signature}"

def is_admin_authenticated(request: Request) -> bool:
    token = request.cookies.get("admin_session")
    if not token or ":" not in token:
        return False
    username, _ = token.split(":", 1)
    expected = create_session_token(username)
    return secrets.compare_digest(token, expected) and secrets.compare_digest(username, ADMIN_USER)

# 1. Karşılama Ekranı (Kullanıcı Girişi / Yönetici Girişi)
@app.get("/", response_class=HTMLResponse)
async def portal(request: Request):
    return templates.TemplateResponse(request=request, name="portal.html")

# 2. Yönetici Login Sayfası (GET)
@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    if is_admin_authenticated(request):
        return RedirectResponse(url="/admin", status_code=303)
    return templates.TemplateResponse(request=request, name="login.html", context={"error": None})

# 3. Yönetici Login Form Kontrolü (POST)
@app.post("/login", response_class=HTMLResponse)
async def login_submit(request: Request, username: str = Form(...), password: str = Form(...)):
    is_user_ok = secrets.compare_digest(username.strip(), ADMIN_USER)
    is_pass_ok = secrets.compare_digest(password, ADMIN_PASS)

    if is_user_ok and is_pass_ok:
        response = RedirectResponse(url="/admin", status_code=303)
        response.set_cookie(
            key="admin_session",
            value=create_session_token(ADMIN_USER),
            httponly=True,
            samesite="lax",
            max_age=86400
        )
        return response

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": "Kullanıcı adı veya şifre hatalı."},
        status_code=401
    )

# 4. Yönetici Çıkış Yap
@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie("admin_session")
    return response

# 5. Kullanıcı Girişi -> Doğrudan Ad Soyad ve Doğum Bilgileri Formu
@app.get("/test", response_class=HTMLResponse)
async def user_entry_form(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")

# 6. Kullanıcı Bilgilerini Al, Harita + Özel Soruları Üret ve Teste Yönlendir
@app.post("/start", response_class=HTMLResponse)
async def start_test(
    request: Request,
    full_name: str = Form(...),
    gender: str = Form(...),
    birth_date: str = Form(...),
    birth_time: str = Form(""),
    birth_place: str = Form(...)
):
    astro_json = calculate_astrology(full_name, birth_date, birth_time, birth_place)
    questions_json = generate_custom_questions(full_name, gender, astro_json)

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO sessions (full_name, gender, birth_date, birth_time, birth_place, astro_summary, generated_questions, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'started')
    """, (full_name, gender, birth_date, birth_time, birth_place, astro_json, questions_json))
    session_id = cursor.lastrowid
    conn.commit()
    conn.close()

    parsed_q_obj = safe_json_loads(questions_json, {})
    parsed_questions = parsed_q_obj.get("questions", []) if isinstance(parsed_q_obj, dict) else []

    return templates.TemplateResponse(request=request, name="test.html", context={
        "session_id": session_id,
        "full_name": full_name,
        "questions": parsed_questions
    })

# 7. Cevapları Kaydet, Kullanıcı Analizini + Gizli Yönetici Uyum Analizini Üret
@app.post("/submit/{session_id}", response_class=HTMLResponse)
async def submit_test(request: Request, session_id: int):
    try:
        form_data = await request.form()
        answers = {key: value for key, value in form_data.items() if key.startswith("q_")}
        answers_json = json.dumps(answers, ensure_ascii=False)

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
        row = cursor.fetchone()

        if not row:
            conn.close()
            return HTMLResponse("Oturum bulunamadı.", status_code=404)

        session = dict(row)

        analysis_text = generate_deep_analysis(
            full_name=session["full_name"],
            gender=session["gender"],
            birth_date=session["birth_date"],
            birth_place=session["birth_place"],
            astro_summary_json=session["astro_summary"],
            questions_json=session["generated_questions"],
            answers_json=answers_json
        )

        compatibility_text = generate_admin_compatibility_analysis(
            full_name=session["full_name"],
            gender=session["gender"],
            birth_date=session["birth_date"],
            birth_place=session["birth_place"],
            astro_summary_json=session["astro_summary"],
            questions_json=session["generated_questions"],
            answers_json=answers_json
        )

        cols = [col[1] for col in cursor.execute("PRAGMA table_info(sessions)").fetchall()]
        analysis_col = "ai_analysis" if "ai_analysis" in cols else ("deep_analysis" if "deep_analysis" in cols else None)

        if analysis_col:
            cursor.execute(f"""
                UPDATE sessions
                SET user_answers = ?, {analysis_col} = ?, admin_compatibility = ?, status = 'completed'
                WHERE id = ?
            """, (answers_json, analysis_text, compatibility_text, session_id))
        else:
            cursor.execute("""
                UPDATE sessions
                SET user_answers = ?, admin_compatibility = ?, status = 'completed'
                WHERE id = ?
            """, (answers_json, compatibility_text, session_id))

        conn.commit()
        conn.close()

        return templates.TemplateResponse(request=request, name="completed.html", context={
            "full_name": session["full_name"],
            "analysis": analysis_text
        })
    except Exception:
        import traceback
        return HTMLResponse(f"<pre style='padding:20px;color:red;'>HATA DETAYI:\n{traceback.format_exc()}</pre>", status_code=500)

# 8. Sadece Senin Görebileceğin Şifreli Yönetici Paneli
@app.get("/admin", response_class=HTMLResponse)
async def admin_panel(request: Request):
    if not is_admin_authenticated(request):
        return RedirectResponse(url="/login", status_code=303)

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sessions ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()

    records = []
    for row in rows:
        item = dict(row)
        astro_data = safe_json_loads(item.get("astro_summary"), {})
        questions_data = safe_json_loads(item.get("generated_questions"), {})
        answers_data = safe_json_loads(item.get("user_answers"), {})

        item["astro_parsed"] = astro_data if isinstance(astro_data, dict) else {}
        if isinstance(questions_data, dict):
            item["questions_parsed"] = questions_data.get("questions", [])
        elif isinstance(questions_data, list):
            item["questions_parsed"] = questions_data
        else:
            item["questions_parsed"] = []
        item["answers_parsed"] = answers_data if isinstance(answers_data, dict) else {}
        records.append(item)

    return templates.TemplateResponse(request=request, name="admin.html", context={
        "records": records
    })

# 9. Yönetici Özel Not Kaydetme
@app.post("/admin/note/{session_id}")
async def save_note(request: Request, session_id: int, note: str = Form("")):
    if not is_admin_authenticated(request):
        return RedirectResponse(url="/login", status_code=303)

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE sessions SET admin_notes = ? WHERE id = ?", (note, session_id))
    conn.commit()
    conn.close()
    return RedirectResponse(url="/admin", status_code=303)

# 10. Yönetici Kayıt Silme
@app.post("/admin/delete/{session_id}")
async def delete_record(request: Request, session_id: int):
    if not is_admin_authenticated(request):
        return RedirectResponse(url="/login", status_code=303)

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    conn.commit()
    conn.close()
    return RedirectResponse(url="/admin", status_code=303)
# 11. Yönetici: Eski/Hatalı Kaydın Uyum Analizini Yeniden Üret
@app.post("/admin/regenerate-compat/{session_id}")
async def regenerate_compatibility(request: Request, session_id: int):
    if not is_admin_authenticated(request):
        return RedirectResponse(url="/login", status_code=303)

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
    row = cursor.fetchone()

    if row:
        session = dict(row)
        compatibility_text = generate_admin_compatibility_analysis(
            full_name=session["full_name"],
            gender=session["gender"],
            birth_date=session["birth_date"],
            birth_place=session["birth_place"],
            astro_summary_json=session["astro_summary"],
            questions_json=session["generated_questions"],
            answers_json=session["user_answers"]
        )
        cursor.execute(
            "UPDATE sessions SET admin_compatibility = ? WHERE id = ?",
            (compatibility_text, session_id)
        )
        conn.commit()

    conn.close()
    return RedirectResponse(url="/admin", status_code=303)


