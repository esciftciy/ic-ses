import sqlite3

DB_NAME = "mindmetric.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        gender TEXT NOT NULL,
        birth_date TEXT NOT NULL,
        birth_time TEXT,
        birth_place TEXT NOT NULL,
        astro_summary TEXT,
        generated_questions TEXT,
        user_answers TEXT,
        ai_analysis TEXT,
        admin_notes TEXT DEFAULT '',
        status TEXT DEFAULT 'started',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Veritabanı ve tablolar başarıyla oluşturuldu!")