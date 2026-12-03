import random
import re
import urllib.parse
import requests
from bs4 import BeautifulSoup

SL = chr(47)
GLOBAL_SEEN = set()

THEORY = {
    ("oge", "1"): (
        "📘 ТЕОРИЯ (Задание 1 ОГЭ — Объём информации):\n"
        "1. Главная формула: I = K × i (I — объём, K — количество символов, i — вес 1 символа).\n"
        "2. Перевод единиц: 1 байт = 8 бит; 1 Кбайт = 1024 байта.\n"
        "3. Если из текста вычеркнули слово, запятую и пробел — делим изменение объёма (в байтах) на вес 1 символа (в байтах) и вычитаем 2 лишних символа (запятую и пробел)."
    ),
    ("oge", "3"): (
        "📘 ТЕОРИЯ (Задание 3 ОГЭ — Алгебра логики):\n"
        "1. Избавляемся от частицы НЕ перед скобками: НЕ (x < 5) превращается в (x >= 5) — строгий знак меняется на нестрогий и наоборот.\n"
        "2. Союз И требует, чтобы выполнялись ОБА условия одновременно.\n"
        "3. Союз ИЛИ истинен, если выполняется ХОТЯ БЫ ОДНО условие."
    ),
    ("oge", "8"): (
        "📘 ТЕОРИЯ (Задание 8 ОГЭ — Круги Эйлера и запросы):\n"
        "1. Формула для двух множеств: N(А | Б) = N(А) + N(Б) - N(А & Б).\n"
        "2. Знак | означает логическое ИЛИ (объединение, запросов больше), знак & означает И (пересечение, запросов меньше)."
    ),
    ("oge", "10"): (
        "📘 ТЕОРИЯ (Задание 10 ОГЭ — Системы счисления):\n"
        "1. Перевод в 10-ю систему: нумеруем цифры справа налево с 0 и умножаем каждую цифру на основание системы в степени её разряда.\n"
        "2. Буквы в 16-ричной системе: A=10, B=11, C=12, D=13, E=14, F=15.\n"
        "3. В Python можно быстро проверить перевод функцией int('23', 16)."
    ),
    ("ege", "1"): (
        "📘 ТЕОРИЯ (Задание 1 ЕГЭ — Графы и таблицы):\n"
        "1. Считаем степени вершин на графе (сколько дорог выходит из каждой буквы).\n"
        "2. Считаем количество заполненных ячеек в каждой строке таблицы.\n"
        "3. Находим уникальные вершины и по связям раскручиваем остальные пункты."
    ),
    ("ege", "5"): (
        "📘 ТЕОРИЯ (Задание 5 ЕГЭ — Анализ алгоритмов на Python):\n"
        "1. Переводим число n в двоичную запись: s = bin(n)[2:].\n"
        "2. Выполняем условия из задачи со строкой s (добавляем остатки или цифры в конец через s = s + '...').\n"
        "3. Переводим обратно в 10-ю систему: r = int(s, 2) и проверяем условие на R."
    ),
    ("ege", "8"): (
        "📘 ТЕОРИЯ (Задание 8 ЕГЭ — Комбинаторика через вложенные циклы):\n"
        "1. Заводим строку с нужными буквами строго по алфавиту: s = 'АБВГ'.\n"
        "2. Пишем столько вложенных циклов for, сколько букв в слове:\n"
        "k = 0\n"
        "s = 'АБВГ'\n"
        "for a1 in s:\n"
        "  for a2 in s:\n"
        "    for a3 in s:\n"
        "      word = a1 + a2 + a3\n"
        "      k += 1\n"
        "      if word.count('А') == 1:\n"
        "        print(k, word)\n"
        "3. Если буквы в слове не должны повторяться, проверяем len(set(word)) == len(word)."
    )
}

OGE_SEARCH_QUERIES = {
    "1": list(("кодируется битами вычеркнул", "информационный объём рассказа страниц", "кодировке UTF-16 символ кодируется", "ученик вычеркнул название")),
    "3": list(("наименьшее целое число истинно высказывание", "наибольшее целое число истинно высказывание", "напишите число для которого истинно", "высказывание ложно")),
    "8": list(("поисковых запросов страниц тыс", "языка запросов поискового сервера", "приведены запросы и количество найденных", "запросу найдено страниц")),
    "10": list(("записанных в различных системах счисления", "переведите число из десятичной системы", "сколько единиц в двоичной записи", "наибольшее из чисел в десятичной"))
}

OGE_ID_POOL = {"1": list(), "3": list(), "8": list(), "10": list()}
OGE_STATE = {"1": list((0, 1)), "3": list((0, 1)), "8": list((0, 1)), "10": list((0, 1))}

def clear_all_history():
    GLOBAL_SEEN.clear()
    for k in OGE_ID_POOL:
        OGE_ID_POOL[k].clear()
        OGE_STATE[k] = list((0, 1))

def refill_oge_pool(task_num, headers):
    queries = OGE_SEARCH_QUERIES.get(task_num, list(("информатика",)))
    q_idx, page = OGE_STATE[task_num]
    if q_idx >= len(queries):
        return
    encoded_q = urllib.parse.quote(queries[q_idx])
    found_any = False
    for p in range(page, page + 3):
        search_url = f"https:{SL}{SL}inf-oge.sdamgia.ru{SL}search?search={encoded_q}&cb=1&body=1&page={p}"
        try:
            r = requests.get(search_url, headers=headers, timeout=8)
            found = re.findall(r'problem\?id=(\d+)', r.text)
            if found:
                found_any = True
            for pid in found:
                if pid not in OGE_ID_POOL[task_num]:
                    OGE_ID_POOL[task_num].append(pid)
        except Exception:
            pass
    if not found_any or page >= 10:
        OGE_STATE[task_num] = list((q_idx + 1, 1))
    else:
        OGE_STATE[task_num] = list((q_idx, page + 3))

def get_one_task_realtime(exam="ege", task_num="8", seen_list=None):
    """Возвращает кортеж: (текст_задачи_без_ответа, правильный_ответ)"""
    if seen_list is None:
        seen_list = list()

    all_seen = GLOBAL_SEEN.union(set(seen_list))
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "ru-RU,ru;q=0.9"
    }

    if exam == "ege":
        url = f"https:{SL}{SL}kompege.ru{SL}api{SL}v1{SL}task{SL}number{SL}{task_num}"
        try:
            r = requests.get(url, headers=headers, timeout=10)
            tasks = r.json()
            candidates = list((t for t in tasks if f"ege_{t.get('taskId', '')}" not in all_seen))
            if not candidates:
                return "⚠️ Вы уже просмотрели все доступные задачи этого номера на КЕГЭ! Нажмите «♻️ Сбросить историю».", ""

            chosen = random.choice(candidates)
            raw_tid = str(chosen.get("taskId"))
            key_id = f"ege_{raw_tid}"
            GLOBAL_SEEN.add(key_id)
            seen_list.append(key_id)

            soup = BeautifulSoup(chosen.get("text", ""), "html.parser")
            imgs_html = ""
            for img in soup.find_all("img"):
                src = img.get("src", "")
                if src.startswith(SL):
                    src = f"https:{SL}{SL}kompege.ru{src}"
                if src:
                    imgs_html += f'<br><img src="{src}" style="max-width:100%; border-radius:8px; margin-top:8px;">'

            for tr in soup.find_all("tr"):
                cells = list((td.get_text(strip=True) or "—" for td in tr.find_all(list(("td", "th")))))
                tr.replace_with("\n" + " | ".join(cells))

            clean_text = re.sub(r"\n\s*\n", "\n", soup.get_text(separator="\n").strip())
            answer = str(chosen.get("key", "не указан"))
            task_body = (
                f"💻 КЕГЭ • Задание №{task_num} (ID {raw_tid}):\n\n"
                f"{clean_text}{imgs_html}\n\n"
                "💡 Реши сам и нажми «👁 Показать ответ», либо задай вопрос ИИ ниже!"
            )
            return task_body, answer
        except Exception as e:
            return f"⚠️ Ошибка подключения к КЕГЭ: {e}", ""

    if exam == "oge":
        for _ in range(8):
            all_seen = GLOBAL_SEEN.union(set(seen_list))
            unseen = list((pid for pid in OGE_ID_POOL[task_num] if f"oge_{pid}" not in all_seen))
            if len(unseen) >= 3 or OGE_STATE[task_num][0] >= len(OGE_SEARCH_QUERIES.get(task_num, list())):
                break
            refill_oge_pool(task_num, headers)

        all_seen = GLOBAL_SEEN.union(set(seen_list))
        unseen = list((pid for pid in OGE_ID_POOL[task_num] if f"oge_{pid}" not in all_seen))
        random.shuffle(unseen)

        for pid in unseen:
            key_id = f"oge_{pid}"
            GLOBAL_SEEN.add(key_id)
            seen_list.append(key_id)
            prob_url = f"https:{SL}{SL}inf-oge.sdamgia.ru{SL}problem?id={pid}"
            try:
                pr = requests.get(prob_url, headers=headers, timeout=8)
                soup = BeautifulSoup(pr.text, "html.parser")
                pbody = soup.find("div", class_="pbody")
                ans_div = soup.find("div", class_="answer")
                if not pbody:
                    continue

                imgs_html = ""
                for img in pbody.find_all("img"):
                    src = img.get("src", "")
                    if src.startswith(SL):
                        src = f"https:{SL}{SL}inf-oge.sdamgia.ru{src}"
                    if src:
                        imgs_html += f'<br><img src="{src}" style="max-width:100%; border-radius:8px; margin-top:8px;">'

                for tr in pbody.find_all("tr"):
                    cells = list((td.get_text(strip=True) or "—" for td in tr.find_all(list(("td", "th")))))
                    tr.replace_with("\n" + " | ".join(cells))

                cond = re.sub(r"\n\s*\n", "\n", pbody.get_text(separator="\n").strip())
                if ".rar" in cond or ".zip" in cond or len(cond) < 35:
                    continue

                ans_txt = ans_div.get_text(" ", strip=True) if ans_div else "Ответ не указан на сайте"
                task_body = (
                    f"📝 ОГЭ (ФИПИ) • Задание №{task_num} (ID {pid}):\n\n"
                    f"{cond}{imgs_html}\n\n"
                    "💡 Реши сам и нажми «👁 Показать ответ», либо спроси объяснение у ИИ!"
                )
                return task_body, ans_txt
            except Exception:
                continue

        return "⚠️ Все доступные задачи этого номера ОГЭ просмотрены! Нажмите «♻️ Сбросить историю».", ""

    return "⚠️ Не удалось загрузить задачу.", ""
