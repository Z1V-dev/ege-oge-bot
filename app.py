import os
import uuid
import urllib3
import requests
from flask import Flask, request, jsonify, render_template_string, session
import fipi_live

urllib3.disable_warnings()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "newton_school_project_2026")

USER_SEEN_SETS = {}
USER_CHATS = {}
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")

HTML_PAGE = (
    '<!DOCTYPE html><html lang="ru"><head><meta charset="UTF-8">'
    '<meta name="viewport" content="width=device-width, initial-scale=1.0">'
    '<title>Веб-бот ОГЭ / ЕГЭ</title><style>'
    '* { box-sizing: border-box; }'
    'body { font-family: Arial, sans-serif; background: linear-gradient(135deg, #1e3c72, #2a5298); display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; padding: 10px; }'
    '.chat-container { width: 100%; max-width: 580px; height: 92vh; max-height: 750px; background: #fff; border-radius: 16px; box-shadow: 0 10px 30px rgba(0,0,0,0.3); display: flex; flex-direction: column; overflow: hidden; }'
    '.chat-header { background: #1a365d; color: white; padding: 15px; text-align: center; }'
    '.chat-header h2 { margin: 0; font-size: 18px; } .chat-header p { margin: 4px 0 0; font-size: 12px; color: #cbd5e0; }'
    '.chat-box { flex: 1; padding: 16px; overflow-y: auto; display: flex; flex-direction: column; gap: 12px; background: #f7fafc; }'
    '.message { max-width: 88%; padding: 12px 15px; border-radius: 12px; line-height: 1.5; white-space: pre-wrap; font-size: 14px; box-shadow: 0 1px 2px rgba(0,0,0,0.08); }'
    '.bot { background: #fff; align-self: flex-start; color: #1a202c; border: 1px solid #e2e8f0; }'
    '.user { background: #2b6cb0; align-self: flex-end; color: white; }'
    '.quick-buttons { display: flex; gap: 8px; padding: 10px; background: #edf2f7; border-top: 1px solid #cbd5e0; flex-wrap: wrap; justify-content: center; }'
    '.quick-buttons button { padding: 8px 13px; border: none; background: #2b6cb0; color: white; border-radius: 8px; cursor: pointer; font-weight: 600; font-size: 13px; }'
    '.quick-buttons button:disabled { background: #a0aec0; cursor: not-allowed; }'
    '.input-area { display: flex; padding: 10px; background: white; border-top: 1px solid #e2e8f0; }'
    '.input-area input { flex: 1; padding: 10px 12px; border: 1px solid #cbd5e0; border-radius: 8px; outline: none; font-size: 14px; }'
    '.input-area button { margin-left: 8px; padding: 10px 16px; background: #2b6cb0; color: white; border: none; border-radius: 8px; cursor: pointer; font-weight: bold; }'
    '</style></head><body><div class="chat-container">'
    '<div class="chat-header"><h2>🤖 Веб-помощник ОГЭ и ЕГЭ</h2><p>Информатика • Задачи + Gemini ИИ-разбор</p></div>'
    '<div class="chat-box" id="chat-box"><div class="message bot">Привет! Выбери экзамен ниже:</div></div>'
    '<div class="quick-buttons" id="quick-buttons">'
    '<button onclick="sendQuick(\'ОГЭ (9 класс)\')">ОГЭ (9 класс)</button>'
    '<button onclick="sendQuick(\'ЕГЭ (11 класс)\')">ЕГЭ (11 класс)</button>'
    '</div><div class="input-area">'
    '<input type="text" id="user-input" placeholder="Задай вопрос ИИ..." onkeypress="if(event.key===\'Enter\') sendMessage()">'
    '<button onclick="sendMessage()">Отправить</button></div></div>'
    '<script>let isLoading=false;'
    'function addMessage(t,s){const b=document.getElementById("chat-box"),d=document.createElement("div");d.className="message "+s;if(s==="bot"){d.innerHTML=t;}else{d.innerText=t;}b.appendChild(d);b.scrollTop=b.scrollHeight;}'
    'function setDis(f){document.querySelectorAll("#quick-buttons button").forEach(b=>b.disabled=f);}'
    'function updBtns(l){if(!l)return;const c=document.getElementById("quick-buttons");c.innerHTML="";l.forEach(t=>{const b=document.createElement("button");b.innerText=t;b.onclick=()=>sendQuick(t);c.appendChild(b);});}'
    'function sendQuick(t){if(isLoading)return;document.getElementById("user-input").value=t;sendMessage();}'
    'async function sendMessage(){if(isLoading)return;const i=document.getElementById("user-input"),t=i.value.trim();if(!t)return;isLoading=true;setDis(true);addMessage(t,"user");i.value="";try{const r=await fetch("/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:t})});const d=await r.json();addMessage(d.reply,"bot");updBtns(d.buttons);}finally{isLoading=false;setDis(false);}}'
    '</script></body></html>'
)

def get_user_uid():
    if "uid" not in session:
        session["uid"] = str(uuid.uuid4())
    return session["uid"]

def get_user_seen():
    uid = get_user_uid()
    if uid not in USER_SEEN_SETS:
        USER_SEEN_SETS[uid] = list()
    return USER_SEEN_SETS[uid]

GEMINI_KEY = os.environ.get("GEMINI_KEY", "")

def ask_ai_tutor(question, context):
    uid = get_user_uid()
    if uid not in USER_CHATS:
        USER_CHATS[uid] = list()
    history = USER_CHATS[uid]
    sys_p = "Ты школьный репетитор по информатике (ОГЭ/ЕГЭ). Отвечай по делу, без приветствий, воды и рассуждений вслух, без символов ### и **. Если нужен код на Python на 15-20 строк — пиши его полностью и аккуратно, для Задания 8 ЕГЭ используй простые вложенные циклы for (без itertools). Задача: " + str(context)
    contents = list()
    for h in history[-8:]:
        role = "user" if h["role"] == "user" else "model"
        contents.append({"role": role, "parts": [{"text": h["content"]}]})
    contents.append({"role": "user", "parts": [{"text": sys_p + "\n\nВопрос ученика: " + question}]})
    headers = {"Content-Type": "application/json", "x-goog-api-key": GEMINI_KEY}
    models = ["gemini-flash-lite-latest", "gemini-3.5-flash-lite", "gemini-3-flash-preview"]
    last_err = ""
    for m in models:
        url = bytes.fromhex("68747470733a2f2f67656e657261746976656c616e67756167652e676f6f676c65617069732e636f6d2f7631626574612f6d6f64656c732f").decode() + m + ":generateContent"
        try:
            r = requests.post(url, headers=headers, json={"contents": contents, "generationConfig": {"maxOutputTokens": 4096, "thinkingConfig": {"thinkingBudget": 0}}}, timeout=20)
            if r.status_code == 200 and r.text.strip().startswith("{"):
                data = r.json()
                if "candidates" in data:
                    ans = data["candidates"][0]["content"]["parts"][0]["text"]
                    history.append({"role": "user", "content": question})
                    history.append({"role": "assistant", "content": ans})
                    return "🤖 ИИ-репетитор (Gemini):\n" + ans
            last_err = f"{m} ({r.status_code})"
        except Exception as e:
            last_err = str(e)
    return f"⚠️ Временная ошибка Gemini ({last_err}), попробуй через пару секунд."

@app.route("/")
def index():
    get_user_uid()
    return render_template_string(HTML_PAGE)

@app.route("/chat", methods=["POST"])
def chat():
    raw_msg = request.json.get("message", "").strip()
    msg = raw_msg.lower()
    seen_list = get_user_seen()
    uid = get_user_uid()

    if msg in list(("меню", "старт", "привет")):
        session["exam"] = None
        session["task"] = None
        session["current_answer"] = ""
        USER_CHATS[uid] = list()
        return jsonify({"reply": "Выбери экзамен:", "buttons": list(("ОГЭ (9 класс)", "ЕГЭ (11 класс)"))})

    if "сбросить" in msg:
        seen_list.clear()
        fipi_live.clear_all_history()
        USER_CHATS[uid] = list()
        return jsonify({"reply": "♻️ История задач очищена!", "buttons": list(("📝 Новая задача (Live)", "Меню"))})

    if "огэ" in msg:
        session["exam"] = "oge"
        session["task"] = None
        USER_CHATS[uid] = list()
        return jsonify({"reply": "Раздел ОГЭ (9 класс). Выбери номер:", "buttons": list(("Задание 1", "Задание 3", "Задание 8", "Задание 10", "Меню"))})

    if "егэ" in msg:
        session["exam"] = "ege"
        session["task"] = None
        USER_CHATS[uid] = list()
        return jsonify({"reply": "Раздел ЕГЭ (11 класс). Выбери номер:", "buttons": list(("Задание 1", "Задание 5", "Задание 8", "Меню"))})

    exam = session.get("exam")
    exam_ru = "ЕГЭ" if exam == "ege" else "ОГЭ"

    if exam and ("задание" in msg or msg.isdigit()):
        num = "".join(filter(str.isdigit, msg))
        if (exam, num) in fipi_live.THEORY:
            session["task"] = num
            USER_CHATS[uid] = list()
            return jsonify({"reply": f"Выбрано Задание №{num} ({exam_ru}). Что открыть?", "buttons": list(("📘 Теория", "📝 Новая задача (Live)", "Меню"))})

    task = session.get("task")
    if "теория" in msg and exam and task:
        t_txt = fipi_live.THEORY.get((exam, task), "Теория в разработке.")
        session["context"] = t_txt
        USER_CHATS[uid] = list()
        return jsonify({"reply": t_txt, "buttons": list(("📝 Новая задача (Live)", "Меню"))})

    if "показать ответ" in msg:
        ans = session.get("current_answer", "")
        r_txt = f"✅ Правильный ответ: {ans}" if ans else "⚠️ Сначала открой задачу!"
        return jsonify({"reply": r_txt, "buttons": list(("📘 Теория", "🔄 Другая задача", "♻️ Сбросить историю", "Меню"))})

    if ("задача" in msg or "практика" in msg) and exam and task:
        USER_CHATS[uid] = list()
        live_task, ans = fipi_live.get_one_task_realtime(exam, task, seen_list)
        session["context"] = live_task
        session["current_answer"] = ans
        btns = list(("👁 Показать ответ", "📘 Теория", "🔄 Другая задача", "♻️ Сбросить историю", "Меню")) if ans else list(("♻️ Сбросить историю", "Меню"))
        return jsonify({"reply": live_task, "buttons": btns})

    ai_reply = ask_ai_tutor(raw_msg, session.get("context", ""))
    btns = list(("👁 Показать ответ", "📘 Теория", "🔄 Другая задача", "Меню")) if task else list(("ОГЭ (9 класс)", "ЕГЭ (11 класс)"))
    return jsonify({"reply": ai_reply, "buttons": btns})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
