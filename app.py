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
GEMINI_KEY = os.environ.get("GEMINI_KEY", "")

HTML_PAGE = (
    '<!DOCTYPE html><html lang="ru"><head><meta charset="UTF-8">'
    '<meta name="viewport" content="width=device-width, initial-scale=1.0">'
    '<title>Веб-бот ОГЭ / ЕГЭ — Онлайн-тренажёр</title><style>'
    ':root { --bg-grad: linear-gradient(135deg, #1e3c72, #2a5298); --box-bg: #ffffff; --chat-bg: #f4f7fb; --header-bg: #1a365d; --bot-bg: #ffffff; --bot-text: #1a202c; --bot-border: #e2e8f0; --accent: #2b6cb0; --panel-bg: #edf2f7; --input-bg: #ffffff; --input-text: #1a202c; }'
    '* { box-sizing: border-box; transition: background-color 0.25s ease, color 0.25s ease, border-color 0.25s ease; }'
    'body { font-family: "Segoe UI", Arial, sans-serif; background: var(--bg-grad); display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; padding: 10px; }'
    '.chat-container { width: 100%; max-width: 580px; height: 92vh; max-height: 760px; background: var(--box-bg); border-radius: 18px; box-shadow: 0 12px 35px rgba(0,0,0,0.35); display: flex; flex-direction: column; overflow: hidden; position: relative; }'
    '.chat-header { background: var(--header-bg); color: white; padding: 14px 18px; display: flex; align-items: center; justify-content: space-between; }'
    '.header-info h2 { margin: 0; font-size: 18px; display: flex; align-items: center; gap: 8px; } .header-info p { margin: 3px 0 0; font-size: 12px; opacity: 0.85; }'
    '.settings-btn { background: rgba(255,255,255,0.18); border: none; color: white; font-size: 20px; width: 40px; height: 40px; border-radius: 12px; cursor: pointer; display: flex; align-items: center; justify-content: center; }'
    '.settings-modal { display: none; position: absolute; top: 68px; left: 0; right: 0; bottom: 0; background: var(--box-bg); color: var(--bot-text); z-index: 25; padding: 20px; overflow-y: auto; flex-direction: column; gap: 18px; }'
    '.settings-modal.open { display: flex; }'
    '.st-card { background: var(--chat-bg); border: 1px solid var(--bot-border); border-radius: 14px; padding: 14px; }'
    '.st-card h4 { margin: 0 0 10px; font-size: 14px; opacity: 0.85; }'
    '.st-row { display: flex; gap: 8px; flex-wrap: wrap; }'
    '.st-chip { padding: 9px 14px; border-radius: 10px; border: 2px solid var(--bot-border); background: var(--box-bg); color: var(--bot-text); cursor: pointer; font-weight: 600; font-size: 13px; }'
    '.st-chip.active { border-color: var(--accent); background: var(--accent); color: #ffffff; }'
    '.chat-box { flex: 1; padding: 16px; overflow-y: auto; display: flex; flex-direction: column; gap: 12px; background: var(--chat-bg); }'
    '.message { max-width: 88%; padding: 12px 15px; border-radius: 14px; line-height: 1.5; white-space: pre-wrap; font-size: 14px; box-shadow: 0 2px 5px rgba(0,0,0,0.06); }'
    '.bot { background: var(--bot-bg); align-self: flex-start; color: var(--bot-text); border: 1px solid var(--bot-border); }'
    '.user { background: var(--accent); align-self: flex-end; color: white; }'
    '.quick-buttons { display: flex; gap: 8px; padding: 10px; background: var(--panel-bg); border-top: 1px solid var(--bot-border); flex-wrap: wrap; justify-content: center; }'
    '.quick-buttons button { padding: 8px 14px; border: none; background: var(--accent); color: white; border-radius: 9px; cursor: pointer; font-weight: 600; font-size: 13px; }'
    '.quick-buttons button:disabled { opacity: 0.5; cursor: not-allowed; }'
    '.input-area { display: flex; padding: 10px; background: var(--box-bg); border-top: 1px solid var(--bot-border); }'
    '.input-area input { flex: 1; padding: 10px 12px; border: 1px solid var(--bot-border); background: var(--input-bg); color: var(--input-text); border-radius: 9px; outline: none; font-size: 14px; }'
    '.input-area button { margin-left: 8px; padding: 10px 16px; background: var(--accent); color: white; border: none; border-radius: 9px; cursor: pointer; font-weight: bold; }'
    '</style></head><body><div class="chat-container">'
    '<div class="chat-header"><div class="header-info"><h2><span id="bot-emoji">🤖</span> Веб-помощник ОГЭ и ЕГЭ</h2><p>Информатика • Задачи + ИИ-разбор</p></div>'
    '<button class="settings-btn" onclick="toggleSettings()" title="Настройки оформления">⚙️</button></div>'
    '<div class="settings-modal" id="settings-modal">'
    '<div style="display:flex;justify-content:space-between;align-items:center;"><h3 style="margin:0;">🎨 Персонализация бота</h3><button class="st-chip" onclick="toggleSettings()">✕ Готово</button></div>'
    '<div class="st-card"><h4>1. Режим оформления:</h4><div class="st-row">'
    '<button class="st-chip" id="mode-light" onclick="setMode(\'light\')">☀️ Светлая тема</button>'
    '<button class="st-chip" id="mode-dark" onclick="setMode(\'dark\')">🌙 Тёмная тема</button></div></div>'
    '<div class="st-card"><h4>2. Цветовая палитра (меняет фон, акценты и стиль):</h4><div class="st-row">'
    '<button class="st-chip" id="col-blue" onclick="setColor(\'blue\')">🔵 Синий</button>'
    '<button class="st-chip" id="col-red" onclick="setColor(\'red\')">🔴 Красный</button>'
    '<button class="st-chip" id="col-green" onclick="setColor(\'green\')">🟢 Зелёный</button>'
    '<button class="st-chip" id="col-purple" onclick="setColor(\'purple\')">🟣 Фиолетовый</button>'
    '<button class="st-chip" id="col-orange" onclick="setColor(\'orange\')">🟠 Оранжевый</button></div></div>'
    '<div class="st-card"><h4>3. Значок бота в шапке:</h4><div class="st-row">'
    '<button class="st-chip" onclick="setEmoji(\'🤖\')">🤖 Робот</button>'
    '<button class="st-chip" onclick="setEmoji(\'👺\')">👺 Они</button>'
    '<button class="st-chip" onclick="setEmoji(\'🐉\')">🐉 Дракон</button>'
    '<button class="st-chip" onclick="setEmoji(\'👾\')">👾 Кибер</button>'
    '<button class="st-chip" onclick="setEmoji(\'🦊\')">🦊 Лис</button>'
    '<button class="st-chip" onclick="setEmoji(\'🧠\')">🧠 Интеллект</button></div></div>'
    '</div>'
    '<div class="chat-box" id="chat-box"><div class="message bot">Привет! Выбери экзамен ниже (в правом верхнем углу ⚙️ можно настроить светлую/тёмную тему, цвет и смайлик бота):</div></div>'
    '<div class="quick-buttons" id="quick-buttons">'
    '<button onclick="sendQuick(\'ОГЭ (9 класс)\')">ОГЭ (9 класс)</button>'
    '<button onclick="sendQuick(\'ЕГЭ (11 класс)\')">ЕГЭ (11 класс)</button>'
    '</div><div class="input-area">'
    '<input type="text" id="user-input" placeholder="Задай вопрос ИИ по текущей задаче..." onkeypress="if(event.key===\'Enter\') sendMessage()">'
    '<button onclick="sendMessage()">Отправить</button></div></div>'
    '<script>'
    'const PALETTES={'
    'blue:{accent:"#2b6cb0",hLight:"#1a365d",hDark:"#0f2342",bgLight:"linear-gradient(135deg,#1e3c72,#2a5298)",bgDark:"linear-gradient(135deg,#09111e,#13233d)",chatL:"#f4f7fb",chatD:"#0d1117",boxD:"#161b22",botD:"#1f2630",emoji:"🤖"},'
    'red:{accent:"#c53030",hLight:"#742a2a",hDark:"#4a1212",bgLight:"linear-gradient(135deg,#9b2c2c,#c53030)",bgDark:"linear-gradient(135deg,#1f0808,#3b1010)",chatL:"#fff5f5",chatD:"#160808",boxD:"#220d0d",botD:"#2e1212",emoji:"👺"},'
    'green:{accent:"#2f855a",hLight:"#22543d",hDark:"#113022",bgLight:"linear-gradient(135deg,#276749,#38a169)",bgDark:"linear-gradient(135deg,#071a11,#103322)",chatL:"#f0fff4",chatD:"#081710",boxD:"#0f2419",botD:"#163324",emoji:"🐉"},'
    'purple:{accent:"#6b46c1",hLight:"#44337a",hDark:"#251847",bgLight:"linear-gradient(135deg,#553c9a,#805ad5)",bgDark:"linear-gradient(135deg,#120b24,#241545)",chatL:"#faf5ff",chatD:"#100a1f",boxD:"#19112e",botD:"#231840",emoji:"👾"},'
    'orange:{accent:"#c05621",hLight:"#7b341e",hDark:"#4a1c0e",bgLight:"linear-gradient(135deg,#c05621,#dd6b20)",bgDark:"linear-gradient(135deg,#1f0e06,#3d1c0c)",chatL:"#fffaf0",chatD:"#170c06",boxD:"#24130a",botD:"#301a0e",emoji:"🦊"}'
    '};'
    'let curMode=localStorage.getItem("t_mode")||"light",curColor=localStorage.getItem("t_color")||"blue",curEmoji=localStorage.getItem("t_emoji")||"";'
    'function applyTheme(){const p=PALETTES[curColor]||PALETTES.blue,r=document.documentElement.style;r.setProperty("--accent",p.accent);'
    'if(curMode==="dark"){r.setProperty("--bg-grad",p.bgDark);r.setProperty("--header-bg",p.hDark);r.setProperty("--box-bg",p.boxD);r.setProperty("--chat-bg",p.chatD);r.setProperty("--bot-bg",p.botD);r.setProperty("--bot-text","#f1f5f9");r.setProperty("--bot-border","rgba(255,255,255,0.12)");r.setProperty("--panel-bg",p.boxD);r.setProperty("--input-bg",p.chatD);r.setProperty("--input-text","#ffffff");}'
    'else{r.setProperty("--bg-grad",p.bgLight);r.setProperty("--header-bg",p.hLight);r.setProperty("--box-bg","#ffffff");r.setProperty("--chat-bg",p.chatL);r.setProperty("--bot-bg","#ffffff");r.setProperty("--bot-text","#1a202c");r.setProperty("--bot-border","#e2e8f0");r.setProperty("--panel-bg","#edf2f7");r.setProperty("--input-bg","#ffffff");r.setProperty("--input-text","#1a202c");}'
    'document.getElementById("bot-emoji").innerText=curEmoji||p.emoji;'
    'document.querySelectorAll(".st-chip").forEach(el=>el.classList.remove("active"));const mEl=document.getElementById("mode-"+curMode);if(mEl)mEl.classList.add("active");const cEl=document.getElementById("col-"+curColor);if(cEl)cEl.classList.add("active");}'
    'function setMode(m){curMode=m;localStorage.setItem("t_mode",m);applyTheme();}'
    'function setColor(c){curColor=c;curEmoji="";localStorage.setItem("t_color",c);localStorage.removeItem("t_emoji");applyTheme();}'
    'function setEmoji(e){curEmoji=e;localStorage.setItem("t_emoji",e);applyTheme();}'
    'function toggleSettings(){document.getElementById("settings-modal").classList.toggle("open");}'
    'applyTheme();let isLoading=false;'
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

def ask_ai_tutor(question, context, right_ans=""):
    uid = get_user_uid()
    if uid not in USER_CHATS:
        USER_CHATS[uid] = []
    history = USER_CHATS[uid]
    ans_rule = f" ОБЯЗАТЕЛЬНО: эталонный ответ для этой задачи — {right_ans}. Перепроверь свои вычисления так, чтобы они строго привели к {right_ans}. Если ученик просит только подсказку или начало решения — не называй сам ответ {right_ans} сразу, а подведи к нему." if right_ans else ""
    sys_p = (
        "Ты сильный, строгий и понятный репетитор по информатике (ОГЭ/ЕГЭ). "
        "Пиши чётко по шагам, без символов ### и **. "
        "Для Задания 8 ЕГЭ пиши простые вложенные циклы for (без itertools). "
        "Для Задания 2 ЕГЭ — 4 вложенных цикла for x in 0, 1:. "
        "Для Задания 5 и 14 ЕГЭ — простой код на Python с bin() или циклом while. "
        "Текущий материал: " + str(context) + ans_rule
    )
    contents = [{"role": ("user" if h["role"] == "user" else "model"), "parts": [{"text": h["content"]}]} for h in history[-8:]]
    contents.append({"role": "user", "parts": [{"text": sys_p + "\n\nВопрос ученика: " + question}]})
    headers = {"Content-Type": "application/json", "x-goog-api-key": GEMINI_KEY}
    last_err = ""
    for m in ["gemini-3-flash-preview", "gemini-3.5-flash-lite", "gemini-flash-lite-latest"]:
        url = bytes.fromhex("68747470733a2f2f67656e657261746976656c616e67756167652e676f6f676c65617069732e636f6d2f7631626574612f6d6f64656c732f").decode() + m + ":generateContent"
        try:
            r = requests.post(url, headers=headers, json={"contents": contents, "generationConfig": {"maxOutputTokens": 4096, "thinkingConfig": {"thinkingBudget": 1024}}}, timeout=25)
            if r.status_code == 200 and r.text.strip().startswith("{") and "candidates" in r.json():
                ans = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                history.extend([{"role": "user", "content": question}, {"role": "assistant", "content": ans}])
                return "🤖 ИИ-репетитор:\n" + ans
            last_err = f"{m} ({r.status_code})"
        except Exception as e:
            last_err = str(e)
    return f"⚠️ Временная ошибка ИИ ({last_err}), попробуй ещё раз."

@app.route("/")
def index():
    get_user_uid()
    return render_template_string(HTML_PAGE)

@app.route("/chat", methods=["POST"])
def chat():
    raw_msg = request.json.get("message", "").strip()
    msg = raw_msg.lower()
    seen_list, uid = get_user_seen(), get_user_uid()
    if msg in ("меню", "старт", "привет"):
        session["exam"] = session["task"] = None
        session["current_answer"] = ""
        USER_CHATS[uid] = list()
        return jsonify({"reply": "Выбери экзамен:", "buttons": ["ОГЭ (9 класс)", "ЕГЭ (11 класс)"]})
    if "сбросить" in msg:
        seen_list.clear()
        USER_CHATS[uid] = list()
        return jsonify({"reply": "♻️ История задач очищена!", "buttons": ["📝 Новая задача (Live)", "Меню"]})
    if "огэ" in msg:
        session["exam"], session["task"], USER_CHATS[uid] = "oge", None, list()
        return jsonify({"reply": "Раздел ОГЭ (9 класс). Выбери номер:", "buttons": ["Задание 1", "Задание 3", "Задание 5", "Задание 8", "Задание 10", "Меню"]})
    if "егэ" in msg:
        session["exam"], session["task"], USER_CHATS[uid] = "ege", None, list()
        return jsonify({"reply": "Раздел ЕГЭ (11 класс). Выбери номер:", "buttons": ["Задание 1", "Задание 5", "Задание 8", "Задание 14", "Меню"]})
    exam = session.get("exam")
    if exam and ("задание" in msg or msg.isdigit()):
        num = "".join(filter(str.isdigit, msg))
        if (exam, num) in fipi_live.THEORY:
            session["task"], USER_CHATS[uid] = num, list()
            return jsonify({"reply": f"Выбрано Задание №{num} ({'ЕГЭ' if exam=='ege' else 'ОГЭ'}). Что открыть?", "buttons": ["📘 Теория", "📝 Новая задача (Live)", "Меню"]})
    task = session.get("task")
    if "теория" in msg and exam and task:
        t_txt = fipi_live.THEORY.get((exam, task), "Теория в разработке.")
        session["context"], session["current_answer"], USER_CHATS[uid] = t_txt, "", list()
        return jsonify({"reply": t_txt, "buttons": ["📝 Новая задача (Live)", "Меню"]})
    if "показать ответ" in msg:
        ans = session.get("current_answer", "")
        return jsonify({"reply": f"✅ Правильный ответ: {ans}" if ans else "⚠️ Сначала открой задачу!", "buttons": ["📘 Теория", "🔄 Другая задача", "♻️ Сбросить историю", "Меню"]})
    if ("задача" in msg or "практика" in msg) and exam and task:
        USER_CHATS[uid] = list()
        live_task, ans = fipi_live.get_one_task_realtime(exam, task, seen_list)
        session["context"], session["current_answer"] = live_task, ans
        btns = ["👁 Показать ответ", "📘 Теория", "🔄 Другая задача", "♻️ Сбросить историю", "Меню"] if ans else ["♻️ Сбросить историю", "Меню"]
        return jsonify({"reply": live_task, "buttons": btns})
    ai_reply = ask_ai_tutor(raw_msg, session.get("context", ""), session.get("current_answer", ""))
    return jsonify({"reply": ai_reply, "buttons": ["👁 Показать ответ", "📘 Теория", "🔄 Другая задача", "Меню"] if task else ["ОГЭ (9 класс)", "ЕГЭ (11 класс)"]})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
