import html
import json
from datetime import datetime
from pathlib import Path

from django.http import HttpResponse, JsonResponse

POSTS_PATH = Path("storage_control/data/builders_blog_posts.json")

SEED_POSTS = [
    {
        "slug": "svyaz-chertezh-sklad-gpr",
        "audience": "Строители и ПТО",
        "title": "Почему на стройке рвётся связь между чертежом, складом и ГПР",
        "text": "Когда сноска из общих указаний попадает в складскую ведомость как товар, снабженец ищет несуществующие позиции, а прораб теряет смену. Разделяйте чистую закупку, зоны плана и узлы под АОСР на входе.",
        "cta_href": "/new-client/",
        "cta_label": "Проверить свой лист",
    },
    {
        "slug": "chistaya-zayavka-dlya-partnerov",
        "audience": "Партнёры и дилеры",
        "title": "Заявка, по которой дилер считает цену за 5 минут",
        "text": "Партнёру не нужны обрывки формул и анкеры в тоннах. В работу уходит очищенная спецификация с реальной единицей измерения, разделением поставки и монтажа и понятным объёмом партии.",
        "cta_href": "/partner-league/",
        "cta_label": "Открыть Лигу партнёров",
    },
]

def load_posts():
    if POSTS_PATH.is_file():
        data = json.loads(POSTS_PATH.read_text(encoding="utf-8"))
        if isinstance(data, list) and data:
            return data
    return list(SEED_POSTS)

def add_post(audience: str, title: str, text: str, cta_href: str = "/new-client/", cta_label: str = "Открыть"):
    posts = load_posts()
    slug = f"note-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    item = {
        "slug": slug,
        "audience": audience.strip() or "Строители и партнёры",
        "title": title.strip(),
        "text": text.strip(),
        "cta_href": cta_href.strip() or "/new-client/",
        "cta_label": cta_label.strip() or "Открыть",
    }
    posts.insert(0, item)
    POSTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    POSTS_PATH.write_text(json.dumps(posts, ensure_ascii=False, indent=2), encoding="utf-8")
    return item

def render_builders_blog(request):
    if request.method == "POST":
        title = (request.POST.get("title") or "").strip()
        text = (request.POST.get("text") or "").strip()
        audience = (request.POST.get("audience") or "Строители и партнёры").strip()
        if title and text:
            add_post(audience, title, text)
    if request.GET.get("format") == "json":
        return JsonResponse({"ok": True, "posts": load_posts()})

    cards = "".join(
        "<article style='padding:16px;border-radius:12px;background:#0b1222;border:1px solid #1e293b;display:grid;gap:8px;'>"
        f"<span style='font-size:11px;color:#38bdf8;font-weight:700;'>{html.escape(p['audience'])}</span>"
        f"<h2 style='margin:0;font-size:17px;color:#f8fafc;'>{html.escape(p['title'])}</h2>"
        f"<p style='margin:0;font-size:13px;line-height:1.55;color:#cbd5e1;'>{html.escape(p['text'])}</p>"
        f"<div><a href='{html.escape(p['cta_href'])}' style='display:inline-block;padding:6px 11px;border-radius:8px;background:#0f766e;color:#fff;text-decoration:none;font-size:12px;font-weight:700;'>{html.escape(p['cta_label'])}</a></div>"
        "</article>"
        for p in load_posts()
    )
    page = (
        "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>Журнал для строителей и партнёров | FM</title></head>"
        "<body style='margin:0;background:#050914;color:#e2e8f0;font-family:system-ui,sans-serif;padding:24px;'>"
        "<main style='max-width:860px;margin:0 auto;display:grid;gap:14px;'>"
        "<h1 style='margin:0;font-size:22px;'>Журнал для строителей и партнёров</h1>"
        "<form method='post' style='padding:14px;border-radius:12px;background:#0b1222;border:1px solid #334155;display:grid;gap:8px;'>"
        "<select name='audience' style='padding:7px;border-radius:7px;background:#020617;color:#e2e8f0;border:1px solid #334155;'>"
        "<option>Строители и ПТО</option><option>Партнёры и дилеры</option><option>Заказчики</option></select>"
        "<input name='title' placeholder='Короткий заголовок заметки' required style='padding:8px;border-radius:7px;background:#020617;color:#f8fafc;border:1px solid #334155;'>"
        "<textarea name='text' rows='3' placeholder='Живая мысль со стройки или разбор ситуации' required style='padding:8px;border-radius:7px;background:#020617;color:#f8fafc;border:1px solid #334155;'></textarea>"
        "<button type='submit' style='justify-self:start;padding:7px 14px;border:none;border-radius:8px;background:#0284c7;color:#fff;font-weight:700;cursor:pointer;'>Опубликовать заметку</button>"
        "</form>"
        f"{cards}</main></body></html>"
    )
    resp = HttpResponse(page)
    resp["Cache-Control"] = "no-store"
    return resp
