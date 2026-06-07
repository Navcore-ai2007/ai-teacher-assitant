import pandas as pd
import streamlit as st
import sqlite3
import hashlib
import os
from datetime import datetime
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from pypdf import PdfReader
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

# ====================== DATABASE ======================

def update_streak(username):

    conn = sqlite3.connect(
        "school_ai.db"
    )

    c = conn.cursor()

    c.execute(
        """
        SELECT streak,last_login
        FROM users
        WHERE username=?
        """,
        (username,)
    )

    data = c.fetchone()

    today = datetime.now().strftime(
        "%Y-%m-%d"
    )

    streak = 0
    last = None

    if data:
        streak, last = data

    if last != today:

        streak += 1

        c.execute(
            """
            UPDATE users
            SET streak=?,
                last_login=?
            WHERE username=?
            """,
            (
                streak,
                today,
                username
            )
        )

    conn.commit()
    conn.close()
def get_all_students():
    conn = sqlite3.connect("school_ai.db")
    c = conn.cursor()

    c.execute("""
    SELECT username, role, score
    FROM users
    WHERE role='student'
    ORDER BY score DESC
    """)

    data = c.fetchall()
    conn.close()
    return data

def init_db():

    conn = sqlite3.connect("school_ai.db")
    c = conn.cursor()

    # Users table
    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        username TEXT PRIMARY KEY,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'student',
        score INTEGER DEFAULT 0
    )
    """)

    # Add streak
    try:
        c.execute(
            "ALTER TABLE users ADD COLUMN streak INTEGER DEFAULT 0"
        )
    except Exception:
        pass

    # Add last login
    try:
        c.execute(
            "ALTER TABLE users ADD COLUMN last_login TEXT"
        )
    except Exception:
        pass

    # Performance table
    
    c.execute("""
    CREATE TABLE IF NOT EXISTS performance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        topic TEXT,
        score INTEGER,
        date TEXT
    )
    """)
    c.execute("""
CREATE TABLE IF NOT EXISTS chat_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT,
    role TEXT,
    message TEXT
)
""")

    conn.commit()
    conn.close()

def add_user(username, password, role="student"):
    conn = sqlite3.connect("school_ai.db")
    c = conn.cursor()
    hashed = hashlib.sha256(password.encode()).hexdigest()
    c.execute("INSERT OR REPLACE INTO users (username, password, role) VALUES (?, ?, ?)", 
              (username, hashed, role))
    conn.commit()
    conn.close()

def authenticate(username, password):
    conn = sqlite3.connect("school_ai.db")
    c = conn.cursor()
    c.execute("SELECT password, role FROM users WHERE username = ?", (username,))
    data = c.fetchone()
    conn.close()
    if data and data[0] == hashlib.sha256(password.encode()).hexdigest():
        return data[1]
    return None

def update_score(username, points):
    conn = sqlite3.connect("school_ai.db")
    c = conn.cursor()
    c.execute("UPDATE users SET score = score + ? WHERE username = ?", (points, username))
    conn.commit()
    conn.close()

def get_user_score(username):
    conn = sqlite3.connect("school_ai.db")
    c = conn.cursor()
    c.execute("SELECT score FROM users WHERE username = ?", (username,))
    data = c.fetchone()
    conn.close()
    return data[0] if data else 0

def log_performance(username, topic, score):
    conn = sqlite3.connect("school_ai.db")
    c = conn.cursor()
    c.execute("INSERT INTO performance (username, topic, score, date) VALUES (?, ?, ?, ?)",
              (username, topic[:100], score, datetime.now().strftime("%Y-%m-%d")))
    conn.commit()
    conn.close()

def get_weak_topics(username, limit=5):
    conn = sqlite3.connect("school_ai.db")
    c = conn.cursor()
    c.execute("""SELECT topic FROM performance 
                 WHERE username = ? GROUP BY topic 
                 ORDER BY AVG(score) ASC LIMIT ?""", (username, limit))
    return [row[0] for row in c.fetchall()]

def get_leaderboard():
    
    
    conn = sqlite3.connect("school_ai.db")
    c = conn.cursor()
    c.execute("SELECT username, score FROM users ORDER BY score DESC LIMIT 10")
    return c.fetchall()
def save_chat(username, role, message):

    conn = sqlite3.connect("school_ai.db")

    c = conn.cursor()

    c.execute(
        """
        INSERT INTO chat_history
        (
            username,
            role,
            message
        )
        VALUES
        (?, ?, ?)
        """,
        (
            username,
            role,
            message
        )
    )

    conn.commit()
    conn.close()


def load_chat(username):

    conn = sqlite3.connect("school_ai.db")

    c = conn.cursor()

    c.execute(
        """
        SELECT role, message
        FROM chat_history
        WHERE username=?
        ORDER BY id ASC
        """,
        (
            username,
        )
    )

    rows = c.fetchall()

    conn.close()

    return [
        {
            "role": row[0],
            "content": row[1]
        }
        for row in rows
    ]

def get_student_progress():
    conn = sqlite3.connect("school_ai.db")

    query = """
    SELECT username, score
    FROM users
    WHERE role='student'
    ORDER BY score DESC
    """

    data = conn.execute(query).fetchall()
    conn.close()

    return data

def generate_study_plan(username):

    weak_topics = get_weak_topics(username)

    if not weak_topics:
        return "No weak topics found. Keep learning 🎉"

    prompt = f"""
Student weak topics:
{', '.join(weak_topics)}

Create:
1. 3 day study plan
2. One small practice task
3. Motivation line

Use simple English.
"""

    result = llm.invoke(prompt)

    return result.content
def get_level(score):

    if score >= 100:
        return "👑 Genius", 10

    elif score >= 60:
        return "🥇 Gold", 7

    elif score >= 30:
        return "🥈 Silver", 5

    elif score >= 10:
        return "🥉 Bronze", 2

    else:
        return "🌱 Beginner", 1
    
    
    
    
    

# ====================== PDF REPORT ======================
def generate_report(username, score):
    file_name = f"{username}_report.pdf"
    c = canvas.Canvas(file_name, pagesize=letter)
    height = letter[1]
    c.setFont("Helvetica-Bold", 20)
    c.drawString(100, height-100, "🎓 School AI v4 Report Card")
    c.setFont("Helvetica", 14)
    c.drawString(100, height-150, f"Student Name: {username}")
    c.drawString(100, height-180, f"Score: {score}")
    c.save()
    return file_name

# ====================== SETUP ======================
init_db()
load_dotenv()

add_user("student1", "1234", "student")
add_user("student2", "abcd", "student")
add_user("teacher1", "teacher123", "teacher")
add_user("admin", "admin123", "admin")

st.set_page_config(page_title="School AI v4", page_icon="🎓", layout="centered")
st.markdown("# 🎓 School AI v4 - Smart Tutor")
st.markdown("### 🧠 Powered by Naveen AI System")

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    st.error("GROQ API KEY missing in .env file")
    st.stop()

llm = ChatGroq(groq_api_key=api_key, model_name="llama-3.1-8b-instant", temperature=0.2)

# Session State

# Session State
defaults = {
    "logged_in": False,
    "username": "",
    "role": "",
    "quiz_active": False,
    "chat_history": {},
    "weak_topics": []
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value
if "quiz_active" not in st.session_state:
    st.session_state.quiz_active = False
if "chat_history" not in st.session_state:
    st.session_state.chat_history = {}

# ====================== LOGIN ======================
if not st.session_state.logged_in:
    st.title("🔐 Login to School AI")
    username = st.text_input("Username", value="student1")
    password = st.text_input("Password", value="1234", type="password")

    if st.button("Login"):
        role = authenticate(username, password)
        if role:
            st.session_state.logged_in = True
            update_streak(
    username
)
            st.session_state.username = username
            st.session_state.role = role
            st.session_state.chat_history[
    username
] = load_chat(
    username
)
            st.success("Login successful! 🎉")
            st.rerun()
        else:
            st.error("Invalid Username or Password")
    st.stop()

# ====================== SIDEBAR ======================
if st.sidebar.button(
    "🗑 Clear Chat"
):

    conn = sqlite3.connect(
        "school_ai.db"
    )

    conn.execute(
        """
        DELETE
        FROM chat_history
        WHERE username=?
        """,
        (
            st.session_state.username,
        )
    )

    conn.commit()

    st.rerun()

st.sidebar.markdown("## 🧠 Naveen AI System")
st.sidebar.write(f"👤 Logged in as: **{st.session_state.username}**")
score = get_user_score(
    st.session_state.username
)

badge, level = get_level(score)

st.sidebar.metric(
    "🏆 Score",
    score
)
conn = sqlite3.connect(
    "school_ai.db"
)

c = conn.cursor()

c.execute(
"""
SELECT streak
FROM users
WHERE username=?
""",
(
st.session_state.username,
)
)

s = c.fetchone()

conn.close()

st.sidebar.metric(
"🔥 Daily Streak",
s[0] if s else 0
)

st.sidebar.metric(
    "🎮 Level",
    level
)

st.sidebar.success(
    f"Badge: {badge}"
)

if st.sidebar.button("📄 Download Report Card"):
    score = get_user_score(st.session_state.username)
    file_name = generate_report(st.session_state.username, score)
    with open(file_name, "rb") as f:
        st.sidebar.download_button(label="⬇ Download PDF", data=f, file_name=file_name)

if st.sidebar.button("🧪 Start Quiz Mode"):
    st.session_state.quiz_active = True

# Logout Button
st.sidebar.markdown("---")

if st.sidebar.button("🚪 Logout", use_container_width=True):
    st.session_state.clear()
    st.success("Logged out successfully ✅")
    st.rerun()

# Leaderboard
st.sidebar.subheader("🏆 Leaderboard")
for user, score in get_leaderboard():
    st.sidebar.write(f"{user} : {score}")
    

# Weak Topics
st.sidebar.subheader("📊 Weak Topics")
for i, topic in enumerate(st.session_state.get("weak_topics", [])[-5:]):
    st.sidebar.write(f"{i+1}. {topic}")
    
    
    
    
    
    # ====================== TEACHER DASHBOARD ======================

# ====================== TEACHER DASHBOARD ======================

if st.session_state.role == "teacher":

    st.title("👨‍🏫 Teacher Analytics Dashboard")

    data = get_student_progress()

    if data:

        df = pd.DataFrame(
            data,
            columns=["Student", "Score"]
        )

        st.subheader("📋 Student Table")
        st.dataframe(df)

        st.subheader("📈 Student Score Chart")
        st.bar_chart(
            df.set_index("Student")
        )

        top = df.iloc[0]

        st.success(
            f"🏆 Top Student: {top['Student']} | Score: {top['Score']}"
        )

    else:
        st.warning("No student data")

    st.stop()

# ====================== MAIN AREA ======================

# ====================== AI STUDY PLAN ======================

if st.session_state.role == "student":

    st.subheader("🧠 Personal AI Study Plan")

    if st.button("Generate Study Plan"):

        with st.spinner("Analyzing..."):

            plan = generate_study_plan(
                st.session_state.username
            )

            st.success("Plan Ready ✅")

            st.write(plan)
mode = st.selectbox("Choose Mode", ["Normal Chat", "Quiz Mode", "Homework Help"])

uploaded_file = st.file_uploader("Upload PDF (Book/Notes)", type=["pdf"])

pdf_text = ""
if uploaded_file:
    reader = PdfReader(uploaded_file)
    pdf_text = "".join(page.extract_text() or "" for page in reader.pages)
    st.success("PDF Loaded Successfully!")

# Chat History Display
user_key = st.session_state.username
if user_key not in st.session_state.chat_history:
    st.session_state.chat_history[user_key] = []

for msg in st.session_state.chat_history[user_key]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ====================== QUIZ MODE ======================
# ====================== QUIZ MODE ======================

if st.session_state.quiz_active:

    st.subheader("🧪 Quiz Time!")

    if "quiz_question" not in st.session_state:

        st.session_state.quiz_question = llm.invoke([
            {
                "role": "system",
                "content": """
Create one MCQ.
Do NOT show correct answer.
Format:
Question
A)
B)
C)
D)
"""
            },
            {
                "role": "user",
                "content": "Generate one quiz question"
            }
        ]).content

    st.write(st.session_state.quiz_question)

    user_answer = st.text_input(
        "Your Answer (A/B/C/D)"
    )

    if st.button("Submit Answer"):

        evaluation = llm.invoke([
            {
                "role": "system",
                "content":
                "Check answer. Reply only: Correct or Wrong with short explanation."
            },
            {
                "role": "user",
                "content":
                f"Question:{st.session_state.quiz_question}\nAnswer:{user_answer}"
            }
        ]).content

        st.write(evaluation)

        if "Correct" in evaluation:

            update_score(
    st.session_state.username,
    5
)

            log_performance(
                st.session_state.username,
                st.session_state.quiz_question[:50],
                1
            )

            st.success("✅ Correct")

        else:

            log_performance(
                st.session_state.username,
                st.session_state.quiz_question[:50],
                0
            )

            st.error("❌ Wrong")

        # Hide quiz after submit
        st.session_state.quiz_active = False

        if "quiz_question" in st.session_state:
            del st.session_state.quiz_question

        st.rerun()
# ====================== CHAT INPUT - NICHE (Bottom) ======================
question = st.chat_input("Apna doubt poochho...")

if question:

    # ================= USER MESSAGE =================
    with st.chat_message("user"):
        st.markdown(question)

    st.session_state.chat_history[user_key].append(
        {
            "role": "user",
            "content": question
        }
    )

    save_chat(
        user_key,
        "user",
        question
    )

    # ================= SYSTEM PROMPT =================
    system_prompt = f"""
You are School AI Tutor for Class 1 to 12 students.

- Explain step-by-step
- Always give 1 example
- End with a small practice question
- Be friendly like a teacher
- Use simple Hindi or English

PDF CONTENT:
{pdf_text[:3000]}
"""

    # ================= AI RESPONSE =================
    answer = ""

    try:

        messages = [
            {
                "role": "system",
                "content": system_prompt
            }
        ] + st.session_state.chat_history[user_key][-15:]

        response = llm.invoke(messages)
        answer = response.content

    except Exception as e:

        st.error(f"Error: {e}")
        st.stop()

    # ================= ASSISTANT MESSAGE =================
    if answer:

        with st.chat_message("assistant"):
            st.markdown(answer)

        st.session_state.chat_history[user_key].append(
            {
                "role": "assistant",
                "content": answer
            }
        )

        save_chat(
            user_key,
            "assistant",
            answer
        )

        st.rerun()
    
   
# Footer
st.markdown("---")
st.markdown("### 👨‍💻 About Developer")
st.markdown("**Name:** Naveen Kumar  \n**Course:** B.Tech Computer Science Engineering")
st.markdown("© 2026 Naveen Kumar. All Rights Reserved.")