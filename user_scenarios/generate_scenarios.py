# -*- coding: utf-8 -*-
import os
import math
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = SCRIPT_DIR
SCREENS_OUT_DIR = os.path.join(OUT_DIR, "screens")
os.makedirs(SCREENS_OUT_DIR, exist_ok=True)

RAW_DIR = r"C:\Users\admin\.gemini\antigravity\brain\91d6aa6e-e1c7-4ac0-9a86-21b78f00153c\browser_sandbox\screenshots"

SHOTS = {
    "landing": os.path.join(RAW_DIR, "step_2_shot_1_01_landing.png"),
    "auth_login": os.path.join(RAW_DIR, "step_4_shot_1_02_auth_modal_login.png"),
    "auth_register": os.path.join(RAW_DIR, "step_6_shot_1_03_auth_modal_register.png"),
    "calc_input": os.path.join(RAW_DIR, "step_8_shot_1_04_calc_initial.png"),
    "calc_top_guest": os.path.join(RAW_DIR, "step_8.png"),
    "calc_results_guest": os.path.join(RAW_DIR, "step_10_shot_1_05_calc_results.png"),
    "card_detail_modal": os.path.join(RAW_DIR, "step_10_shot_2_06_card_detail_modal.png"),
    "catalog": os.path.join(RAW_DIR, "step_12_shot_1_07_catalog_screen.png"),
    "catalog_added": os.path.join(RAW_DIR, "step_16_shot_1_08_catalog_added.png"),
    "my_cards_holder": os.path.join(RAW_DIR, "step_18.png"),
    "my_cards_focus_modal": os.path.join(RAW_DIR, "step_20.png"),
    "calc_my_cards": os.path.join(RAW_DIR, "step_26.png"),
    "calc_paid_toast": os.path.join(RAW_DIR, "step_32_shot_1_10_calc_paid_toast.png"),
    "my_cards_updated": os.path.join(RAW_DIR, "step_32_shot_2_11_my_cards_updated.png"),
    "purchases_modal": os.path.join(RAW_DIR, "step_32_shot_3_12_purchases_modal.png"),
    "account_menu": os.path.join(RAW_DIR, "step_34_shot_1_13_account_menu.png"),
    "delete_account_modal": os.path.join(RAW_DIR, "step_34_shot_2_14_delete_account_modal.png"),
}

BG_COLOR = (240, 245, 243)
GRID_DOT = (212, 224, 219)
HEADER_BG = (14, 38, 31)
HEADER_ACCENT = (16, 150, 104)
WHITE = (255, 255, 255)
TEXT_DARK = (15, 24, 20)
TEXT_MUTED = (55, 72, 65)
BORDER_LIGHT = (195, 212, 204)
SHADOW_COLOR = (210, 222, 216)

GREEN = (13, 148, 98)
BLUE = (37, 99, 235)
PURPLE = (124, 58, 237)
AMBER = (217, 119, 6)
RED = (210, 45, 45)


def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    fonts_dir = r"C:\Windows\Fonts"
    candidates = (
        ["segoeuib.ttf", "arialbd.ttf", "calibrib.ttf"]
        if bold
        else ["segoeui.ttf", "arial.ttf", "calibri.ttf"]
    )
    for name in candidates:
        path = os.path.join(fonts_dir, name)
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list:
    words = text.split(" ")
    lines = []
    cur = ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=font) <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def create_canvas(width: int, height: int, title: str, subtitle: str, badge_text: str):
    img = Image.new("RGB", (width, height), BG_COLOR)
    draw = ImageDraw.Draw(img)

    step = 28
    for x in range(20, width, step):
        for y in range(145, height - 65, step):
            draw.point((x, y), fill=GRID_DOT)
            draw.point((x + 1, y), fill=GRID_DOT)

    # Larger top header banner (134px)
    draw.rectangle([0, 0, width, 134], fill=HEADER_BG)
    draw.rectangle([0, 128, width, 134], fill=HEADER_ACCENT)

    # Brand pill
    draw.rounded_rectangle([40, 22, 285, 62], radius=18, fill=(24, 62, 50))
    draw.ellipse([52, 31, 74, 53], fill=HEADER_ACCENT)
    draw.text((84, 29), "КЭШБЕКЕР · РЕАЛЬНЫЙ UI", font=get_font(16, True), fill=(185, 245, 220))

    # Right badge
    f_badge = get_font(18, True)
    bw = int(draw.textlength(badge_text, font=f_badge)) + 44
    draw.rounded_rectangle([width - bw - 40, 24, width - 40, 68], radius=20, fill=HEADER_ACCENT)
    draw.text((width - bw - 18, 33), badge_text, font=f_badge, fill=WHITE)

    # Large Title & Subtitle
    draw.text((310, 16), title, font=get_font(34, True), fill=WHITE)
    draw.text((310, 72), subtitle, font=get_font(21, False), fill=(195, 225, 212))

    # Larger Footer (58px)
    draw.rectangle([0, height - 58, width, height], fill=(225, 235, 230))
    draw.line([(0, height - 58), (width, height - 58)], fill=BORDER_LIGHT, width=2)
    draw.text(
        (40, height - 42),
        "Кэшбекер (http://localhost:5173)  |  Пользовательские сценарии и переходы экранов (реальные скриншоты сайта)",
        font=get_font(18, False),
        fill=TEXT_MUTED,
    )
    draw.text(
        (width - 470, height - 42),
        "Материалы для зачёта по фронтенд-разработке",
        font=get_font(18, True),
        fill=TEXT_DARK,
    )
    return img, draw


def place_real_screenshot(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    shot_key: str,
    x: int,
    y: int,
    w: int,
    step_badge: str,
    title: str,
    caption: str,
    accent_color=GREEN,
    large_mode: bool = True,
) -> tuple:
    """
    Places a real screenshot inside a crisp browser card frame with EXTRA-LARGE readable header & footer text.
    """
    src = Image.open(SHOTS[shot_key]).convert("RGB")
    if src.width > 900:
        src = src.crop((0, 0, src.width - 18, src.height))

    f_badge = get_font(18 if large_mode else 15, True)
    f_title = get_font(23 if large_mode else 18, True)
    f_cap = get_font(19 if large_mode else 15, True)

    cap_lines = wrap_text(draw, caption, f_cap, w - 36)
    line_h = 26 if large_mode else 21

    header_h = 82 if large_mode else 68
    footer_h = len(cap_lines) * line_h + 24
    img_w = w - 16
    img_h = int(src.height * (img_w / src.width))
    total_h = header_h + img_h + footer_h + 8

    # Shadow
    draw.rounded_rectangle([x + 7, y + 9, x + w + 7, y + total_h + 9], radius=18, fill=SHADOW_COLOR)

    # Frame background
    draw.rounded_rectangle([x, y, x + w, y + total_h], radius=18, fill=WHITE, outline=accent_color, width=3)

    # Top bar
    draw.rounded_rectangle([x, y, x + w, y + header_h], radius=18, fill=(238, 247, 242))
    draw.rectangle([x, y + header_h - 16, x + w, y + header_h], fill=(238, 247, 242))
    draw.line([(x, y + header_h), (x + w, y + header_h)], fill=accent_color, width=2)

    # Traffic dots
    draw.ellipse([x + 16, y + 14, x + 28, y + 26], fill=(248, 113, 113))
    draw.ellipse([x + 34, y + 14, x + 46, y + 26], fill=(251, 191, 36))
    draw.ellipse([x + 52, y + 14, x + 64, y + 26], fill=(52, 211, 153))

    # Step badge pill
    bw = int(draw.textlength(step_badge, font=f_badge)) + 26
    bh = 30 if large_mode else 26
    draw.rounded_rectangle([x + 76, y + 7, x + 76 + bw, y + 7 + bh], radius=10, fill=accent_color)
    draw.text((x + 89, y + 9), step_badge, font=f_badge, fill=WHITE)

    # Title (large & bold)
    draw.text((x + 16, y + (43 if large_mode else 37)), title, font=f_title, fill=TEXT_DARK)

    # Resize and paste real screenshot
    resized = src.resize((img_w, img_h), Image.Resampling.LANCZOS)
    canvas.paste(resized, (x + 8, y + header_h + 4))
    draw.rectangle([x + 8, y + header_h + 4, x + 8 + img_w, y + header_h + 4 + img_h], outline=BORDER_LIGHT, width=1)

    # Bottom caption box with high-contrast background
    fy = y + header_h + img_h + 8
    draw.rounded_rectangle(
        [x + 8, fy + 2, x + w - 8, y + total_h - 8],
        radius=12,
        fill=(243, 248, 245),
        outline=BORDER_LIGHT,
        width=1,
    )
    for idx, ln in enumerate(cap_lines):
        draw.text((x + 18, fy + 10 + idx * line_h), ln, font=f_cap, fill=TEXT_DARK)

    return (x, y, w, total_h)


def draw_arrow(
    draw: ImageDraw.ImageDraw,
    pts: list,
    label: str = "",
    color=GREEN,
    dashed: bool = False,
    label_seg: int = 0,
    label_pos: float = 0.5,
    font_size: int = 20,
):
    for i in range(len(pts) - 1):
        sx, sy = pts[i]
        ex, ey = pts[i + 1]
        if dashed:
            dist = math.hypot(ex - sx, ey - sy)
            if dist > 0:
                steps = max(int(dist // 12), 1)
                for s in range(0, steps, 2):
                    t0 = s / steps
                    t1 = min((s + 1) / steps, 1.0)
                    draw.line(
                        [(sx + (ex - sx) * t0, sy + (ey - sy) * t0), (sx + (ex - sx) * t1, sy + (ey - sy) * t1)],
                        fill=color,
                        width=5,
                    )
        else:
            draw.line([(sx, sy), (ex, ey)], fill=color, width=5)

    # Start circle
    draw.ellipse([pts[0][0] - 7, pts[0][1] - 7, pts[0][0] + 7, pts[0][1] + 7], fill=color)

    # Large Arrowhead
    sx, sy = pts[-2]
    ex, ey = pts[-1]
    angle = math.atan2(ey - sy, ex - sx)
    ah_len = 20
    ah_angle = 0.48
    ax1 = ex - ah_len * math.cos(angle - ah_angle)
    ay1 = ey - ah_len * math.sin(angle - ah_angle)
    ax2 = ex - ah_len * math.cos(angle + ah_angle)
    ay2 = ey - ah_len * math.sin(angle + ah_angle)
    draw.polygon([(ex, ey), (ax1, ay1), (ax2, ay2)], fill=color)

    if label:
        seg = min(label_seg, len(pts) - 2)
        ax, ay = pts[seg]
        bx, by = pts[seg + 1]
        lx = int(ax + (bx - ax) * label_pos)
        ly = int(ay + (by - ay) * label_pos)

        font = get_font(font_size, True)
        lines = label.split("\n")
        line_step = font_size + 7
        max_lw = max(int(draw.textlength(ln, font=font)) for ln in lines)
        pw = max_lw + 34
        ph = len(lines) * line_step + 18

        # Pill shadow
        draw.rounded_rectangle(
            [lx - pw // 2 + 3, ly - ph // 2 + 4, lx + pw // 2 + 3, ly + ph // 2 + 4],
            radius=14,
            fill=SHADOW_COLOR,
        )
        # Pill box
        draw.rounded_rectangle(
            [lx - pw // 2, ly - ph // 2, lx + pw // 2, ly + ph // 2],
            radius=14,
            fill=WHITE,
            outline=color,
            width=3,
        )
        for idx, ln in enumerate(lines):
            lw = int(draw.textlength(ln, font=font))
            draw.text((lx - lw // 2, ly - ph // 2 + 7 + idx * line_step), ln, font=font, fill=TEXT_DARK)


# ==============================================================================
# 00. ОБЩАЯ КАРТА ВСЕХ ЭКРАНОВ И МОДАЛЬНЫХ ОКОН (8 РЕАЛЬНЫХ СКРИНШОТОВ)
# ==============================================================================
def build_00_master_flow():
    W, H = 2660, 1740
    img, draw = create_canvas(
        W,
        H,
        "Общая карта переходов между экранами сайта (Master Screen Flow)",
        "Полная схема навигации Кэшбекер из реальных скриншотов всех экранов и модальных окон",
        "СХЕМА 00 · КАРТА ВСЕХ ЭКРАНОВ",
    )

    cw = 470
    # Top row: 4 real screens
    b1 = place_real_screenshot(
        img, draw, "landing", 45, 160, cw,
        "ЭКРАН 1", "Приветственный лендинг",
        "Кнопки «Войти», «Регистрация» и круг «Рассчитать без входа»",
        GREEN, large_mode=False
    )
    b2 = place_real_screenshot(
        img, draw, "calc_input", 745, 160, cw,
        "ЭКРАН 2А", "Быстрый расчёт: ввод покупки",
        "Голосовой ввод, поиск магазина и выбор категории / суммы",
        GREEN, large_mode=False
    )
    b3 = place_real_screenshot(
        img, draw, "calc_top_guest", 1445, 160, cw,
        "ЭКРАН 2Б", "Быстрый расчёт: Топ-карты",
        "Ранжирование карт по выгоде в рублях и % с учётом лимитов",
        GREEN, large_mode=False
    )
    b4 = place_real_screenshot(
        img, draw, "card_detail_modal", 2145, 160, cw,
        "МОДАЛКА 1", "Подробные условия карты",
        "Правила начисления, лимиты в месяц и кнопка «+ Добавить»",
        PURPLE, large_mode=False
    )

    # Bottom row: 4 real screens
    b5 = place_real_screenshot(
        img, draw, "auth_login", 45, 955, cw,
        "МОДАЛКА 2", "Вход и Регистрация",
        "Авторизация пользователя для сохранения карт и покупок",
        PURPLE, large_mode=False
    )
    b6 = place_real_screenshot(
        img, draw, "catalog", 745, 955, cw,
        "ЭКРАН 3", "Каталог карт банков",
        "Поиск по названию, фильтры по категории и банку",
        BLUE, large_mode=False
    )
    b7 = place_real_screenshot(
        img, draw, "my_cards_updated", 1445, 955, cw,
        "ЭКРАН 4", "Мои карты и Копилка",
        "Статистика за месяц, стопка карт и выбор категорий",
        AMBER, large_mode=False
    )
    b8 = place_real_screenshot(
        img, draw, "purchases_modal", 2145, 955, cw,
        "МОДАЛКА 3", "Покупки за месяц",
        "История учтённых покупок с суммами кэшбэка",
        PURPLE, large_mode=False
    )

    # Arrows with large 18pt font
    draw_arrow(draw, [(515, 390), (745, 390)], "Клик «Рассчитать\nбез входа»", GREEN, font_size=18)
    draw_arrow(draw, [(1215, 420), (1445, 420)], "Выбор категории\nи суммы 2 500 ₽", GREEN, font_size=18)
    draw_arrow(draw, [(1915, 420), (2145, 420)], "Клик по карте /\n«Все условия»", PURPLE, font_size=18)
    draw_arrow(draw, [(280, b1[1] + b1[3]), (280, 955)], "Клик «Войти» /\n«Регистрация»", PURPLE, font_size=18)
    draw_arrow(draw, [(515, 1220), (745, 1220)], "Вход выполнен ->\n«Каталог карт»", BLUE, font_size=18)
    draw_arrow(draw, [(980, b2[1] + b2[3]), (980, 955)], "Вкладка\n«Каталог карт»", BLUE, font_size=18)
    draw_arrow(draw, [(1215, 1220), (1445, 1220)], "«+ В мои карты» ->\nВкладка «Мои карты»", AMBER, font_size=18)
    draw_arrow(draw, [(1680, b3[1] + b3[3]), (1680, 955)], "«Оплатил этой картой»\n(обновляет копилку)", GREEN, font_size=18)
    draw_arrow(draw, [(1915, 1220), (2145, 1220)], "Клик «Посмотреть\nпокупки»", PURPLE, font_size=18)

    out = os.path.join(OUT_DIR, "00_master_screen_flow.jpg")
    img.save(out, "JPEG", quality=95, subsampling=0)
    print("Saved:", out)


# ==============================================================================
# 01. СЦЕНАРИЙ 1: БЫСТРЫЙ РАСЧЁТ НА КАССЕ БЕЗ РЕГИСТРАЦИИ
# ==============================================================================
def build_01_guest_calc():
    W, H = 2400, 1740
    img, draw = create_canvas(
        W,
        H,
        "Сценарий 1: Быстрый расчёт выгодной карты на кассе (Гостевой режим)",
        "Пошаговые переходы экранов: от открытия лендинга до получения лучшей карты и просмотра её условий",
        "СЦЕНАРИЙ 01 · БЫСТРЫЙ РАСЧЁТ",
    )

    cw = 630
    b1 = place_real_screenshot(
        img, draw, "landing", 100, 160, cw,
        "ШАГ 1", "1. Открытие стартового экрана (Лендинг)",
        "Пользователь открывает сайт и нажимает зелёный круг «Рассчитать без входа» в центре витрины карт",
        GREEN, large_mode=True
    )
    b2 = place_real_screenshot(
        img, draw, "calc_input", 1570, 160, cw,
        "ШАГ 2", "2. Экран «Быстрый расчёт»: выбор покупки",
        "Выбирает категорию «Супермаркеты» (или нажимает «Сказать голосом») и указывает сумму 2 500 ₽",
        GREEN, large_mode=True
    )
    b3 = place_real_screenshot(
        img, draw, "calc_top_guest", 100, 965, cw,
        "ШАГ 3", "3. Карусель лучших карт («Топ карт каталога»)",
        "На 1-й экран поднимается блок результатов: 1 место — Апельсиновая карта (+175 ₽ кэшбэка, 7%)",
        GREEN, large_mode=True
    )
    b4 = place_real_screenshot(
        img, draw, "card_detail_modal", 1570, 965, cw,
        "ШАГ 4", "4. Модальное окно условий выбранной карты",
        "Проверка лимитов (50 000 баллов / 5 000 ₽ в месяц), минимального чека (от 100 ₽) и кнопка «+ Добавить»",
        PURPLE, large_mode=True
    )

    draw_arrow(
        draw,
        [(730, 440), (1570, 440)],
        "Клик «Рассчитать без входа»\n(переход в калькулятор)",
        GREEN,
        font_size=22,
    )
    draw_arrow(
        draw,
        [(1885, b2[1] + b2[3]), (1885, 902), (415, 902), (415, 965)],
        "Выбор категории «Супермаркеты» + пресет «2 500 ₽»  ->  Автоматический показ Топ-карт",
        GREEN,
        label_seg=1,
        label_pos=0.5,
        font_size=22,
    )
    draw_arrow(
        draw,
        [(730, 1300), (1570, 1300)],
        "Клик по карточке карты /\nкнопке «Все условия»",
        PURPLE,
        font_size=22,
    )

    out = os.path.join(OUT_DIR, "01_scenario_guest_quick_calc.jpg")
    img.save(out, "JPEG", quality=95, subsampling=0)
    print("Saved:", out)


# ==============================================================================
# 02. СЦЕНАРИЙ 2: РЕГИСТРАЦИЯ, КАТАЛОГ КАРТ И НАСТРОЙКА КОШЕЛЬКА
# ==============================================================================
def build_02_wallet_setup():
    W, H = 2400, 1740
    img, draw = create_canvas(
        W,
        H,
        "Сценарий 2: Регистрация аккаунта, выбор карт в «Каталоге» и категории",
        "Пошаговые переходы экранов: создание профиля, добавление своих карт из каталога и выбор категорий на месяц",
        "СЦЕНАРИЙ 02 · КОШЕЛЁК И КАТАЛОГ",
    )

    cw = 630
    b1 = place_real_screenshot(
        img, draw, "auth_register", 100, 160, cw,
        "ШАГ 1", "1. Модальное окно «Регистрация»",
        "Пользователь вводит электронную почту и пароль, затем нажимает «Создать аккаунт»",
        PURPLE, large_mode=True
    )
    b2 = place_real_screenshot(
        img, draw, "catalog", 1570, 160, cw,
        "ШАГ 2", "2. Переход в раздел «Каталог карт»",
        "Поиск карт по названию и фильтрация списка по категории кэшбэка или конкретному банку",
        BLUE, large_mode=True
    )
    b3 = place_real_screenshot(
        img, draw, "catalog_added", 100, 965, cw,
        "ШАГ 3", "3. Добавление карт в кошелёк («В моих картах»)",
        "Пользователь нажимает «+ В мои карты» на своих картах (Т-Банк Black, Альфа-Карта, СберКарта)",
        GREEN, large_mode=True
    )
    b4 = place_real_screenshot(
        img, draw, "my_cards_focus_modal", 1570, 965, cw,
        "ШАГ 4", "4. Выбор категорий на месяц в «Моих картах»",
        "Клик по карте в стопке открывает окно выбора повышенных категорий на текущий месяц (до 4 из 4)",
        AMBER, large_mode=True
    )

    draw_arrow(
        draw,
        [(730, 470), (1570, 470)],
        "Клик «Создать аккаунт» ->\nВкладка «Каталог карт»",
        PURPLE,
        font_size=22,
    )
    draw_arrow(
        draw,
        [(1885, b2[1] + b2[3]), (1885, 902), (415, 902), (415, 965)],
        "Клик «+ В мои карты» на карточках банков  ->  Кнопка меняется на «В моих картах»",
        BLUE,
        label_seg=1,
        label_pos=0.5,
        font_size=22,
    )
    draw_arrow(
        draw,
        [(730, 1300), (1570, 1300)],
        "Переход во вкладку «Мои карты» ->\nКлик по карте T-Bank Black",
        AMBER,
        font_size=22,
    )

    out = os.path.join(OUT_DIR, "02_scenario_auth_and_wallet_setup.jpg")
    img.save(out, "JPEG", quality=95, subsampling=0)
    print("Saved:", out)


# ==============================================================================
# 03. СЦЕНАРИЙ 3: ПЕРСОНАЛЬНЫЙ РАСЧЁТ, ОПЛАТА КАРТОЙ И ИСТОРИЯ ПОКУПОК
# ==============================================================================
def build_03_purchase_flow():
    W, H = 2400, 1740
    img, draw = create_canvas(
        W,
        H,
        "Сценарий 3: Расчёт по своим картам, фиксация оплаты и история покупок",
        "Пошаговые переходы экранов: рекомендация карты из кошелька -> учёт оплаты -> копилка и окно покупок",
        "СЦЕНАРИЙ 03 · ОПЛАТА И ИСТОРИЯ",
    )

    cw = 630
    b1 = place_real_screenshot(
        img, draw, "calc_my_cards", 100, 160, cw,
        "ШАГ 1", "1. Рекомендация лучшей карты из «Моих карт»",
        "Для чека 2 500 ₽ в Супермаркетах сервис рекомендует вашу T-Bank Black (+125 ₽, 5% рублями)",
        GREEN, large_mode=True
    )
    b2 = place_real_screenshot(
        img, draw, "calc_paid_toast", 1570, 160, cw,
        "ШАГ 2", "2. Подтверждение оплаты («Покупка записана»)",
        "После клика «Оплатил этой картой» появляется зелёный баннер: +125 ₽ учтены в лимите карты",
        GREEN, large_mode=True
    )
    b3 = place_real_screenshot(
        img, draw, "my_cards_updated", 100, 965, cw,
        "ШАГ 3", "3. Обновление копилки в разделе «Мои карты»",
        "В верхней панели со свинкой-копилкой автоматически увеличивается сумма кэшбэка (+375 ₽)",
        AMBER, large_mode=True
    )
    b4 = place_real_screenshot(
        img, draw, "purchases_modal", 1570, 965, cw,
        "ШАГ 4", "4. Модальное окно «Покупки за ноябрь 2026»",
        "Список всех зафиксированных покупок с датой, картой, суммой чека и начисленным кэшбэком",
        PURPLE, large_mode=True
    )

    draw_arrow(
        draw,
        [(730, 470), (1570, 470)],
        "Клик «Оплатил этой картой»\n(запись покупки в БД)",
        GREEN,
        font_size=22,
    )
    draw_arrow(
        draw,
        [(1885, b2[1] + b2[3]), (1885, 902), (415, 902), (415, 965)],
        "Переход во вкладку «Мои карты»  ->  Копилка и остаток лимита карты обновлены",
        AMBER,
        label_seg=1,
        label_pos=0.5,
        font_size=22,
    )
    draw_arrow(
        draw,
        [(730, 1300), (1570, 1300)],
        "Клик «Посмотреть покупки»\nв панели копилки",
        PURPLE,
        font_size=22,
    )

    out = os.path.join(OUT_DIR, "03_scenario_purchase_and_limits.jpg")
    img.save(out, "JPEG", quality=95, subsampling=0)
    print("Saved:", out)


# ==============================================================================
# 04. СЦЕНАРИЙ 4: УПРАВЛЕНИЕ АККАУНТОМ, ВЫХОД И УДАЛЕНИЕ ПРОФИЛЯ
# ==============================================================================
def build_04_account_flow():
    W, H = 2400, 1740
    img, draw = create_canvas(
        W,
        H,
        "Сценарий 4: Авторизация, меню профиля, выход и удаление аккаунта",
        "Пошаговые переходы экранов: управление пользовательской сессией в шапке приложения",
        "СЦЕНАРИЙ 04 · ПРОФИЛЬ И СЕССИЯ",
    )

    cw = 630
    b1 = place_real_screenshot(
        img, draw, "auth_login", 100, 160, cw,
        "ШАГ 1", "1. Модальное окно «Вход в аккаунт»",
        "Ввод электронной почты и пароля зарегистрированного пользователя -> клик «Войти»",
        PURPLE, large_mode=True
    )
    b2 = place_real_screenshot(
        img, draw, "account_menu", 1570, 160, cw,
        "ШАГ 2", "2. Выпадающее меню аккаунта в шапке сайта",
        "Клик по email пользователя в правом верхнем углу открывает меню: «Выйти» и «Удалить аккаунт»",
        BLUE, large_mode=True
    )
    b3 = place_real_screenshot(
        img, draw, "delete_account_modal", 100, 965, cw,
        "ШАГ 3", "3. Модальное окно «Удалить аккаунт?»",
        "Защита от случайного удаления: необходимо ввести текущий пароль и нажать «Да, удалить аккаунт»",
        RED, large_mode=True
    )
    b4 = place_real_screenshot(
        img, draw, "landing", 1570, 965, cw,
        "ШАГ 4", "4. Завершение сессии и возврат на Лендинг",
        "После выхода или удаления аккаунта сессия очищается и пользователь возвращается на стартовый экран",
        GREEN, large_mode=True
    )

    draw_arrow(
        draw,
        [(730, 470), (1570, 470)],
        "Вход выполнен -> Клик по кнопке\nаккаунта (email) в шапке",
        BLUE,
        font_size=22,
    )
    draw_arrow(
        draw,
        [(1885, b2[1] + b2[3]), (1885, 902), (415, 902), (415, 965)],
        "Клик по пункту меню «Удалить аккаунт»  ->  Открытие модального окна подтверждения",
        RED,
        label_seg=1,
        label_pos=0.5,
        font_size=22,
    )
    draw_arrow(
        draw,
        [(730, 1300), (1570, 1300)],
        "Подтверждение удаления\n(или клик «Выйти» в меню)",
        RED,
        font_size=22,
    )

    out = os.path.join(OUT_DIR, "04_scenario_profile_and_session.jpg")
    img.save(out, "JPEG", quality=95, subsampling=0)
    print("Saved:", out)


if __name__ == "__main__":
    build_00_master_flow()
    build_01_guest_calc()
    build_02_wallet_setup()
    build_03_purchase_flow()
    build_04_account_flow()
    print("ALL LARGE-TEXT REAL-SCREENSHOT FLOWS GENERATED SUCCESSFULLY.")
