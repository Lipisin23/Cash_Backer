from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher

import httpx

from app.core.config import settings

logger = logging.getLogger("cashbacker.voice_nlu")

CATEGORY_NAMES: dict[str, str] = {
    "SUPERMARKETS": "Супермаркеты",
    "CAFE": "Кафе и рестораны",
    "TAXI": "Такси и транспорт",
    "FUEL": "АЗС и топливо",
    "PHARMACY": "Аптеки",
    "MARKETPLACES": "Маркетплейсы",
    "ELECTRONICS": "Электроника",
    "CLOTHING": "Одежда и обувь",
    "TRAVEL": "Путешествия",
    "ALL_PURCHASES": "Все покупки",
}


@dataclass(frozen=True)
class MerchantEntry:
    id: str
    name: str
    category_code: str
    patterns: tuple[str, ...]


# Patterns match Russian inflections cleanly using Cyrillic-aware boundaries.
MERCHANT_CATALOG: tuple[MerchantEntry, ...] = (
    # Супермаркеты
    MerchantEntry("pyaterochka", "Пятёрочка", "SUPERMARKETS", (r"пятероч[а-я]*", r"пятерк[а-я]*", r"5ka", r"5-?к[аеу]", r"pyaterochka")),
    MerchantEntry("perekrestok", "Перекрёсток", "SUPERMARKETS", (r"перекрест[а-я]*", r"perekrestok")),
    MerchantEntry("magnit", "Магнит", "SUPERMARKETS", (r"магнит[а-я]*(?:\s+косметик)?", r"гипермаркет[а-я]*\s+магнит[а-я]*", r"magnit")),
    MerchantEntry("lenta", "Лента", "SUPERMARKETS", (r"(?:гипер\s+)?лент[аеуыо][а-я]*", r"lenta")),
    MerchantEntry("dixy", "Дикси", "SUPERMARKETS", (r"дикси", r"dixy")),
    MerchantEntry("vkusvill", "ВкусВилл", "SUPERMARKETS", (r"вкус\s*вилл?[а-я]*", r"избенк[а-я]*", r"vkusvill")),
    MerchantEntry("auchan", "Ашан", "SUPERMARKETS", (r"ашан[а-я]*", r"auchan")),
    MerchantEntry("okey", "О’КЕЙ", "SUPERMARKETS", (r"о[’']?кей", r"окей", r"okey")),
    MerchantEntry("metro", "METRO", "SUPERMARKETS", (r"метро\s+кэш", r"metro\s+cash", r"\bmetro\b")),
    MerchantEntry("kb", "Красное&Белое", "SUPERMARKETS", (r"красн[а-я]+\s*(?:и|&)\s*бел[а-я]+", r"к&б", r"кб")),
    MerchantEntry("bristol", "Бристоль", "SUPERMARKETS", (r"бристол[а-я]*", r"bristol")),
    MerchantEntry("verny", "Верный", "SUPERMARKETS", (r"(?:(?:в|из|до|у)\s+|магазин[а-я]*\s+)верн(?:ый|ом|ого|ому|ым)", r"\bверный\b", r"verny")),
    MerchantEntry("azbuka", "Азбука Вкуса", "SUPERMARKETS", (r"азбук[аеиу]\s+вкус[а-я]*", r"azbuka\s*vkusa")),
    MerchantEntry("chizhik", "Чижик", "SUPERMARKETS", (r"чижик[а-я]*", r"chizhik")),
    MerchantEntry("svetofor", "Светофор", "SUPERMARKETS", (r"(?:магазин[а-я]*\s+)?светофор[а-я]*", r"svetofor")),
    MerchantEntry("samokat", "Самокат", "SUPERMARKETS", (r"(?<!на )(?<!электро)самокат[а-я]*", r"samokat")),
    MerchantEntry("lavka", "Яндекс Лавка", "SUPERMARKETS", (r"(?:яндекс\s+)?лавк[аеуи][а-я]*", r"yandex\s*lavka")),
    MerchantEntry("kuper", "Купер (СберМаркет)", "SUPERMARKETS", (r"купер[а-я]*", r"сбер\s*маркет[а-я]*", r"sbermarket")),
    MerchantEntry("globus", "Глобус", "SUPERMARKETS", (r"глобус[а-я]*", r"globus")),
    MerchantEntry("spar", "SPAR / Eurospar", "SUPERMARKETS", (r"(?:евро)?спар[а-я]*", r"(?:euro)?spar")),

    # АЗС и топливо
    MerchantEntry("lukoil", "Лукойл", "FUEL", (r"лукойл[а-я]*", r"lukoil")),
    MerchantEntry("gazpromneft", "Газпромнефть", "FUEL", (r"газпром\s*нефт[а-я]*", r"газпром[а-я]*\s+азс", r"азс\s+газпром[а-я]*", r"гпн", r"gazpromneft")),
    MerchantEntry("rosneft", "Роснефть", "FUEL", (r"роснефт[а-я]*", r"rosneft")),
    MerchantEntry("tatneft", "Татнефть", "FUEL", (r"татнефт[а-я]*", r"танек[а-я]*", r"tatneft")),
    MerchantEntry("bashneft", "Башнефть", "FUEL", (r"башнефт[а-я]*", r"bashneft")),
    MerchantEntry("teboil", "Teboil (Shell)", "FUEL", (r"тебойл[а-я]*", r"teboil", r"шелл[а-я]*", r"shell")),
    MerchantEntry("bp", "BP", "FUEL", (r"\bbp\b", r"бп", r"азс\s+бп")),
    MerchantEntry("neftmagistral", "Нефтьмагистраль", "FUEL", (r"нефть\s*магистрал[а-я]*", r"neftmagistral")),
    MerchantEntry("trassa", "Трасса", "FUEL", (r"азс\s+трасс[а-я]*",)),
    MerchantEntry("yandex-zapravki", "Яндекс Заправки", "FUEL", (r"яндекс\s+заправ[а-я]*",)),

    # Кафе и рестораны
    MerchantEntry("vkusno-i-tochka", "Вкусно - и точка", "CAFE", (r"вкусно\s*(?:и|-)\s*точк[а-я]*", r"макд[а-я]*", r"макдак[а-я]*", r"биг[\s-]*мак[а-я]*", r"(?:в|из|до|заш[её]л\s+в|поел\s+в|сижу\s+в|ид[уё]\s+в)\s+мак(?:е|у|а)?", r"mcdonalds")),
    MerchantEntry("rostics", "Rostic’s (KFC)", "CAFE", (r"ростикс[а-я]*", r"rostic[a-z'’]*", r"кфс", r"к\s+ф\s+с", r"кей\s+эф\s+си", r"kfc")),
    MerchantEntry("burger-king", "Burger King", "CAFE", (r"бургер\s*кинг[а-я]*", r"burger\s*king", r"бк")),
    MerchantEntry("dodo", "Додо Пицца", "CAFE", (r"додо\s*(?:пи[цс]+[а-я]*)?", r"dodo")),
    MerchantEntry("teremok", "Теремок", "CAFE", (r"терем[а-я]*", r"teremok")),
    MerchantEntry("kroshka-kartoshka", "Крошка Картошка", "CAFE", (r"крошк[а-я]*\s+картошк[а-я]*",)),
    MerchantEntry("shokoladnitsa", "Шоколадница", "CAFE", (r"шоколадниц[а-я]*", r"shokoladnitsa")),
    MerchantEntry("cofix", "Cofix", "CAFE", (r"кофикс[а-я]*", r"cofix")),
    MerchantEntry("surf-coffee", "Surf Coffee", "CAFE", (r"серф\s*коф[а-я]*", r"сёрф\s*коф[а-я]*", r"surf\s*coffee")),
    MerchantEntry("one-price-coffee", "One Price Coffee", "CAFE", (r"ван\s*прайс\s*коф[а-я]*", r"one\s*price\s*coffee")),
    MerchantEntry("stars-coffee", "Stars Coffee", "CAFE", (r"старс\s*коф[а-я]*", r"старбакс[а-я]*", r"stars\s*coffee", r"starbucks")),
    MerchantEntry("tanuki", "Тануки", "CAFE", (r"тануки", r"tanuki")),
    MerchantEntry("yakitoriya", "Якитория", "CAFE", (r"якитори[а-я]*", r"yakitoriya")),
    MerchantEntry("mu-mu", "Му-Му", "CAFE", (r"му[\s-]?му",)),
    MerchantEntry("grabli", "Грабли", "CAFE", (r"грабл[а-я]*", r"grabli")),
    MerchantEntry("yandex-eda", "Яндекс Еда", "CAFE", (r"яндекс\s+ед[аеуы]", r"yandex\s*eda")),
    MerchantEntry("delivery-club", "Маркет Деливери (Delivery)", "CAFE", (r"(?:маркет\s+)?деливери(?:\s+клаб)?", r"delivery(?:\s+club)?")),

    # Маркетплейсы
    MerchantEntry("wildberries", "Wildberries", "MARKETPLACES", (r"вайлд?бер+и[зс][а-я]*", r"вайлбер[а-я]*", r"валд?берис[а-я]*", r"wildberries", r"вб", r"(?:в|на|с)\s+в\s+б", r"wb")),
    MerchantEntry("ozon", "Ozon", "MARKETPLACES", (r"озон[а-я]*", r"азон[а-я]*", r"осон[а-я]*", r"ozon")),
    MerchantEntry("yandex-market", "Яндекс Маркет", "MARKETPLACES", (r"яндекс\s+маркет[а-я]*", r"yandex\s*market")),
    MerchantEntry("megamarket", "Мегамаркет", "MARKETPLACES", (r"(?:сбер)?мега\s*маркет[а-я]*", r"megamarket")),
    MerchantEntry("aliexpress", "AliExpress", "MARKETPLACES", (r"али\s*экспресс[а-я]*", r"алик[а-я]*", r"aliexpress")),
    MerchantEntry("lamoda", "Lamoda", "CLOTHING", (r"ламод[а-я]*", r"lamoda")),
    MerchantEntry("kazanexpress", "Магнит Маркет (KazanExpress)", "MARKETPLACES", (r"магнит\s+маркет[а-я]*", r"казань\s*экспресс[а-я]*", r"kazanexpress")),
    MerchantEntry("avito", "Авито Доставка", "MARKETPLACES", (r"авито(?:\s+доставк[а-я]*)?", r"avito")),

    # Аптеки
    MerchantEntry("rigla", "Ригла", "PHARMACY", (r"ригл[а-я]*", r"rigla")),
    MerchantEntry("366", "Аптека 36,6", "PHARMACY", (r"(?:аптек[а-я]*\s+)?36(?:[.,]\s*|\s+и\s+)6", r"тридцать\s+шесть\s+и\s+шесть")),
    MerchantEntry("gorzdrav", "Горздрав", "PHARMACY", (r"горздрав[а-я]*", r"gorzdrav")),
    MerchantEntry("stolichki", "Столички", "PHARMACY", (r"столичк[а-я]*", r"stolichki")),
    MerchantEntry("planetazdorovya", "Планета Здоровья", "PHARMACY", (r"планет[а-я]+\s+здоровь[а-я]+",)),
    MerchantEntry("eapteka", "ЕАПТЕКА (Сбер Еаптека)", "PHARMACY", (r"(?:сбер\s+)?еаптек[а-я]*", r"eapteka")),
    MerchantEntry("zdravcity", "Здравсити", "PHARMACY", (r"здравсити", r"zdravcity")),
    MerchantEntry("aptekavitaplus", "Вита Экспресс", "PHARMACY", (r"вит[аеу]\s+экспресс", r"аптек[а-я]*\s+вит[аеу]")),
    MerchantEntry("aptekiru", "Аптека.ру", "PHARMACY", (r"аптек[аи]\s*[.\s]*ру", r"apteka\.ru")),
    MerchantEntry("neopharm", "Неофарм", "PHARMACY", (r"неофарм[а-я]*", r"neopharm")),
    MerchantEntry("evalar", "Эвалар", "PHARMACY", (r"эвалар[а-я]*", r"evalar")),

    # Электроника
    MerchantEntry("dns", "DNS", "ELECTRONICS", (r"днс[а-я]*", r"д\s+н\s+с", r"дэ\s*эн\s*эс", r"дэнээс", r"dns")),
    MerchantEntry("mvideo", "М.Видео", "ELECTRONICS", (r"м[\s.]*видео", r"эм\s*видео", r"mvideo")),
    MerchantEntry("eldorado", "Эльдорадо", "ELECTRONICS", (r"эльдорад[а-я]*", r"eldorado")),
    MerchantEntry("citilink", "Ситилинк", "ELECTRONICS", (r"ситилинк[а-я]*", r"citilink")),
    MerchantEntry("restore", "re:Store", "ELECTRONICS", (r"ре[\s:]*стор[а-я]*", r"re[\s:]*store")),
    MerchantEntry("technopark", "Технопарк", "ELECTRONICS", (r"технопарк[а-я]*", r"technopark")),
    MerchantEntry("mts-shop", "МТС (салон связи)", "ELECTRONICS", (r"(?:салон[а-я]*\s+)?мтс",)),
    MerchantEntry("beeline-shop", "Билайн (салон)", "ELECTRONICS", (r"билайн[а-я]*", r"beeline")),
    MerchantEntry("megafon-shop", "МегаФон (салон)", "ELECTRONICS", (r"мегафон[а-я]*", r"megafon")),

    # Одежда и обувь
    MerchantEntry("sportmaster", "Спортмастер", "CLOTHING", (r"спортмастер[а-я]*", r"sportmaster")),
    MerchantEntry("ostin", "O’STIN", "CLOTHING", (r"остин[а-я]*", r"o[’']?stin")),
    MerchantEntry("gloria-jeans", "Gloria Jeans", "CLOTHING", (r"глори[а-я]+\s+джинс[а-я]*", r"gloria\s*jeans")),
    MerchantEntry("befree", "Befree", "CLOTHING", (r"бифри", r"befree")),
    MerchantEntry("zarina", "Zarina", "CLOTHING", (r"зарин[аеуы]", r"zarina")),
    MerchantEntry("lime", "LIMÉ", "CLOTHING", (r"(?:в|из|до|магазин[а-я]*|одежд[а-я]*)\s+лайм[аеу]?", r"lime")),
    MerchantEntry("henderson", "HENDERSON", "CLOTHING", (r"хендерсон[а-я]*", r"henderson")),
    MerchantEntry("kari", "Kari", "CLOTHING", (r"кари", r"kari")),
    MerchantEntry("rendez-vous", "Rendez-Vous", "CLOTHING", (r"рандеву", r"rendez[\s-]*vous")),
    MerchantEntry("ekonika", "Эконика", "CLOTHING", (r"эконик[а-я]*", r"ekonika")),
    MerchantEntry("maag", "MAAG", "CLOTHING", (r"мааг[а-я]*", r"maag")),
    MerchantEntry("sela", "SELA", "CLOTHING", (r"(?:в|из|до|магазин[а-я]*|одежд[а-я]*|бренд[а-я]*)\s+сел[аеу]", r"sela")),
    MerchantEntry("tvoe", "ТВОЕ", "CLOTHING", (r"(?:в|из|до|магазин[а-я]*|одежд[а-я]*)\s+тво[её]", r"tvoe")),

    # Такси и транспорт
    MerchantEntry("yandex-go", "Яндекс Go (Такси)", "TAXI", (r"яндекс\s*(?:такси|го|go)", r"убер[а-я]*", r"uber")),
    MerchantEntry("citymobil", "Ситимобил", "TAXI", (r"ситимобил[а-я]*", r"citymobil")),
    MerchantEntry("maxim", "Такси Максим", "TAXI", (r"такси\s+максим[а-я]*",)),
    MerchantEntry("delimobil", "Делимобиль", "TAXI", (r"делимобил[а-я]*", r"delimobil")),
    MerchantEntry("yandex-drive", "Яндекс Драйв", "TAXI", (r"яндекс\s*драйв[а-я]*",)),
    MerchantEntry("citydrive", "Ситидрайв", "TAXI", (r"ситидрайв[а-я]*", r"citydrive")),
    MerchantEntry("belkacar", "BelkaCar", "TAXI", (r"белка\s*кар[а-я]*", r"belkacar")),
    MerchantEntry("mosmetro", "Метро / Тройка / Подорожник", "TAXI", (r"тройк[аеуи]", r"подорожник[а-я]*", r"\bметро\b")),
    MerchantEntry("whoosh", "Whoosh / МТС Юрент", "TAXI", (r"вуш[а-я]*", r"whoosh", r"(?:мтс\s+)?юрент[а-я]*", r"urent")),
    MerchantEntry("aeroexpress", "Аэроэкспресс", "TAXI", (r"аэроэкспресс[а-я]*", r"aeroexpress")),

    # Путешествия
    MerchantEntry("rzd", "РЖД", "TRAVEL", (r"ржд", r"rzd")),
    MerchantEntry("aeroflot", "Аэрофлот", "TRAVEL", (r"аэрофлот[а-я]*", r"aeroflot")),
    MerchantEntry("s7", "S7 Airlines", "TRAVEL", (r"\bs7\b", r"\bс7\b", r"с\s*семь")),
    MerchantEntry("pobeda", "Победа", "TRAVEL", (r"авиакомпани[а-я]*\s+побед[а-я]*", r"лечу\s+побед[а-я]*", r"билет[а-я]*\s+побед[а-я]*")),
    MerchantEntry("ural-airlines", "Уральские авиалинии", "TRAVEL", (r"уральск[а-я]+\s+авиалин[а-я]+",)),
    MerchantEntry("aviasales", "Авиасейлс", "TRAVEL", (r"авиасейлс[а-я]*", r"aviasales")),
    MerchantEntry("tutu", "Туту.ру", "TRAVEL", (r"туту(?:\s*[.\s]*ру)?", r"tutu")),
    MerchantEntry("ostrovok", "Островок (Ostrovok.ru)", "TRAVEL", (r"(?:на|в|через|сайт[а-я]*)\s+остров(?:ке|ок)", r"ostrovok(?:\.ru)?")),
    MerchantEntry("yandex-travel", "Яндекс Путешествия", "TRAVEL", (r"яндекс\s+путешеств[а-я]*",)),
    MerchantEntry("sutochno", "Суточно.ру", "TRAVEL", (r"суточно(?:\s*[.\s]*ру)?",)),

    # Все покупки
    MerchantEntry("lemanapro", "Лемана ПРО (Леруа Мерлен)", "ALL_PURCHASES", (r"леман[а-я]*\s+про", r"леруа(?:\s+мерлен)?", r"leroy")),
    MerchantEntry("petrovich", "Петрович", "ALL_PURCHASES", (r"петрович[а-я]*",)),
    MerchantEntry("obi", "OBI", "ALL_PURCHASES", (r"\bоби\b", r"\bobi\b")),
    MerchantEntry("hoff", "Hoff", "ALL_PURCHASES", (r"хофф[а-я]*", r"\bhoff\b")),
    MerchantEntry("gold-apple", "Золотое Яблоко", "ALL_PURCHASES", (r"золот[а-я]+\s+яблок[а-я]*", r"\bзя\b", r"gold\s*apple")),
    MerchantEntry("letoile", "Лэтуаль", "ALL_PURCHASES", (r"л['’]?этуал[а-я]*", r"letoile")),
    MerchantEntry("rive-gauche", "Рив Гош", "ALL_PURCHASES", (r"рив\s*гош[а-я]*", r"rive\s*gauche")),
    MerchantEntry("podruzhka", "Подружка", "ALL_PURCHASES", (r"(?:в|из|магазин[а-я]*)\s+подружк[а-я]*", r"podruzhka")),
    MerchantEntry("fix-price", "Fix Price", "ALL_PURCHASES", (r"фикс\s*прайс[а-я]*", r"fix\s*price")),
    MerchantEntry("detsky-mir", "Детский мир", "ALL_PURCHASES", (r"детск[а-я]+\s+мир[а-я]*", r"детмир[а-я]*")),
    MerchantEntry("chitai-gorod", "Читай-город", "ALL_PURCHASES", (r"читай[\s-]+город[а-я]*",)),
    MerchantEntry("4lapy", "Четыре Лапы", "ALL_PURCHASES", (r"(?:четыре|4)\s+лап[а-я]*",)),
    MerchantEntry("petshop", "Petshop", "ALL_PURCHASES", (r"петшоп[а-я]*", r"petshop")),
)

# Generic category keywords (weighted) when user does not mention a specific store.
CATEGORY_KEYWORDS: dict[str, tuple[tuple[str, int], ...]] = {
    "FUEL": (
        (r"заправ[а-я]*", 3),
        (r"\bазс\b", 3),
        (r"бенз[а-я]*", 3),
        (r"топлив[а-я]*", 3),
        (r"дизел[а-я]*", 3),
        (r"соляр[а-я]*", 3),
        (r"\bдт\b", 3),
        (r"зали(?:ть|л|ла|ться)", 2),
        (r"колонк[а-я]*", 2),
        (r"полн[а-я]+\s+бак[а-я]*", 3),
        (r"до\s+полного", 3),
        (r"аи[-\s]*(?:92|95|98|100)", 3),
    ),
    "SUPERMARKETS": (
        (r"супермаркет[а-я]*", 4),
        (r"продукт[а-я]*", 3),
        (r"гипермаркет[а-я]*", 4),
        (r"универсам[а-я]*", 3),
        (r"гастроном[а-я]*", 3),
        (r"минимаркет[а-я]*", 3),
        (r"продмаг[а-я]*", 3),
        (r"лар[еь]к[а-я]*", 2),
        (r"магаз[а-я]*", 1),
        (r"бакале[а-я]*", 3),
        (r"полуфабрикат[а-я]*", 3),
        (r"закупи[а-я]*", 2),
        (r"конфет[а-я]*", 3),
        (r"шоколад(?!ниц)[а-я]*", 3),
        (r"(?:сладост[а-я]*|печень[а-я]*|пряник[а-я]*|вафл[а-я]*|зефир[а-я]*|мармелад[а-я]*|пастил[а-я]*|халв[а-я]*|батончик[а-я]*|жвачк[а-я]*|леденц[а-я]*)", 3),
        (r"(?:морожен[а-я]*|пломбир[а-я]*|эскимо|торт[а-я]*|пирожн[а-я]*|выпечк[а-я]*|бул[оа]ч?к[а-я]*|лаваш[а-я]*)", 2),
        (r"(?:чипс[а-я]*|сухарик[а-я]*|орех[а-я]*|семечк[а-я]*|снек[а-я]*|попкорн[а-я]*|сухофрукт[а-я]*|изюм[а-я]*|кураг[а-я]*|финик[а-я]*)", 3),
        (r"(?:хлеб[а-я]*|батон[а-я]*|молок[а-я]*|кефир[а-я]*|ряженк[а-я]*|простокваш[а-я]*|айран[а-я]*|творо[а-я]*|сметан[а-я]*|йогурт[а-я]*|сливк[а-я]*|сгущенк[а-я]*)", 3),
        (r"(?:сыр(?:а|е|у|ы|ов|ом|ок|ка|ки|ков)?|брынз[а-я]*|моцарелл[а-я]*|масл(?:а|о|у|е|ом)|яйц[а-я]*|яиц|мук(?:а|и|у|е|ой)|сахар[а-я]*|соль|овсянк[а-я]*|геркулес[а-я]*|макарон[а-я]*|спагетти|доширак[а-я]*|круп[а-я]*|гречк[а-я]*|рис(?:а|у|е|ом)?)", 3),
        (r"(?:майонез[а-я]*|кетчуп[а-я]*|соус[а-я]*|оливк[а-я]*|маслин[а-я]*|консерв[а-я]*|тушенк[а-я]*)", 3),
        (r"(?:мяс[а-я]*|куриц[а-я]*|курин[а-я]*|филе|грудк[а-я]*|индейк[а-я]*|говядин[а-я]*|свинин[а-я]*|баранин[а-я]*|фарш[а-я]*|котлет[а-я]*|колбас[а-я]*|сосиск[а-я]*|сардельк[а-я]*|ветчин[а-я]*|бекон[а-я]*|пельмен[а-я]*|вареник[а-я]*)", 3),
        (r"(?:рыб[а-я]*|лосос[а-я]*|семг[а-я]*|форел[а-я]*|тун[ец][а-я]*|креветк[а-я]*|кальмар[а-я]*|селедк[а-я]*|сельдь|скумбри[а-я]*|икр[а-я]*)", 3),
        (r"(?:овощ[а-я]*|фрукт[а-я]*|ягод[а-я]*|яблок[а-я]*|груш[а-я]*|банан[а-я]*|апельсин[а-я]*|мандарин[а-я]*|лимон[а-я]*|лайм[аеу]?|виноград[а-я]*|манго|киви|авокадо|арбуз[а-я]*|дын[а-я]*|клубник[а-я]*|черешн[а-я]*|вишн[а-я]*)", 3),
        (r"(?:картош[а-я]*|картофел[а-я]*|помидор[а-я]*|томат[а-я]*|огур[ец][а-я]*|морков[а-я]*|лук[ау]?|чеснок[а-я]*|капуст[а-я]*|свекл[а-я]*|перец|перц[а-я]*|зелен[ьи]|укроп[а-я]*|петрушк[а-я]*)", 3),
        (r"(?:зернов[а-я]+\s+кофе|растворим[а-я]+\s+кофе|молот[а-я]+\s+кофе|кофе\s+в\s+зернах)", 4),
        (r"(?:сок[аиу]?|соков|соком|вод(?:а|у|ы|е|ой)|минералк[а-я]*|газировк[а-я]*|лимонад[а-я]*|энергетик[а-я]*|квас[а-я]*|кол(?:а|ы|у|е|ой)|пепси|спрайт|фант[ауы]|ча(?:й|ю|я|ем|и))", 2),
        (r"(?:пив[аоуе]|пивом|пивас[а-я]*|вин[аоуе]|вином|шампанск[а-я]*|коньяк[а-я]*|водк[а-я]*|виск[а-я]*|сидр[а-я]*|алкогол[а-я]*|спиртн[а-я]*|сигарет[а-я]*)", 3),
        (r"(?:бытов[а-я]+\s+хими[а-я]*|порошок|мыл[аоу]|шампун[а-я]*|гель\s+для\s+душа|зубн[а-я]+\s+паст[а-я]*|зубн[а-я]+\s+щетк[а-я]*|туалетн[а-я]+\s+бумаг[а-я]*|бумажн[а-я]+\s+полотенц[а-я]*|памперс[а-я]*|подгузник[а-я]*)", 3),
        (r"ед(?:а|ы|ой|ою)", 2),
        (r"(?:купи[а-я]*|покупа[а-я]*|взя[а-я]*|на|за)\s+еду", 2),
    ),
    "CAFE": (
        (r"кафе[а-я]*", 4),
        (r"кафешк[а-я]*", 4),
        (r"ресторан[а-я]*", 4),
        (r"рестик[а-я]*", 4),
        (r"кофейн[а-я]*", 4),
        (r"кофеточк[а-я]*", 4),
        (r"пиццери[а-я]*", 4),
        (r"кондитерск[а-я]*", 3),
        (r"пекарн[а-я]*", 3),
        (r"булочн[а-я]*", 3),
        (r"столов[а-я]*", 3),
        (r"столовк[а-я]*", 3),
        (r"фудкорт[а-я]*", 3),
        (r"фаст[\s-]*фуд[а-я]*", 4),
        (r"(?:шаурмяч[а-я]*|шаурмеч[а-я]*|шаурмен[а-я]*|блинн[а-я]*|пельменн[а-я]*|хинкальн[а-я]*|чебуречн[а-я]*|шашлычн[а-я]*|чайхан[а-я]*|бургерн[а-я]*|закусочн[а-я]*|кальянн[а-я]*)", 4),
        (r"(?:паб[аеу]?|бар[аеу]?|бистро)", 3),
        (r"(?:доставк[а-я]+|заказ[а-я]*)\s+ед[а-я]*", 4),
        (r"чаевы[а-я]*", 3),
        (r"(?:кофе|кофеек|кофейк[а-я]*|латте|капучино|американо|эспрессо|раф|фл[эе]т[\s-]*уайт|матча|айс[\s-]*кофе|бабл[\s-]*ти|какао|милкшейк[а-я]*|смузи|глинтвейн[а-я]*)", 3),
        (r"(?:поел[аи]?|поест[ьи]|покуша[а-я]+|пообеда[а-я]+|поужина[а-я]+|позавтрака[а-я]+|перекуси[а-я]+)", 3),
        (r"(?:завтрак[а-я]*|обед[а-я]*|ужин[а-я]*|бизнес[\s-]*ланч[а-я]*|ланч[а-я]*|перекус[а-я]*|комбо)", 3),
        (r"(?:пицц[а-я]*|пепперони|суши|ролл[а-я]*|филадельфи[а-я]*|онигири|бургер[а-я]*|чизбургер[а-я]*|гамбургер[а-я]*|воппер[а-я]*|наггетс[а-я]*|стрипс[а-я]*|крылышк[а-я]*)", 3),
        (r"(?:шаурм[а-я]*|шаверм[а-я]*|шавух[а-я]*|шавуш[а-я]*|шаух[а-я]*|донер[а-я]*|кебаб[а-я]*|люля|гирос[а-я]*|хот[\s-]*дог[а-я]*|корн[\s-]*дог[а-я]*|с[эе]ндвич[а-я]*|фалафел[а-я]*|тако|буррито|кесадиль[а-я]*)", 4),
        (r"(?:чебурек[а-я]*|беляш[а-я]*|самс[а-я]*|пончик[а-я]*|донат[а-я]*|пирож[ое]?к[а-я]*|картошк[а-я]*\s+фри|картофел[а-я]*\s+фри)", 3),
        (r"(?:шашлык[а-я]*|хинкал[а-я]*|хачапур[а-я]*|манты|стейк[а-я]*|рамен[а-я]*|вок|удон|фо[\s-]*бо|том[\s-]*ям[а-я]*|боул[а-я]*|поке|плов[а-я]*|лагман[а-я]*|борщ[а-я]*|суп[а-я]*|солянк[а-я]*|окрошк[а-я]*|салат[а-я]*)", 3),
        (r"(?:карбонар[а-я]*|лазань[а-я]*|круассан[а-я]*|сырник[а-я]*|чизкейк[а-я]*|тирамису|эклер[а-я]*|маффин[а-я]*|десерт[а-я]*)", 3),
    ),
    "TAXI": (
        (r"такси[а-я]*", 4),
        (r"каршеринг[а-я]*", 4),
        (r"кикшеринг[а-я]*", 4),
        (r"поездк[а-я]*", 2),
        (r"проезд[а-я]*", 3),
        (r"общественн[а-я]+\s+транспорт[а-я]*", 4),
        (r"(?:поехал[аи]?|доехал[аи]?|вызвал[аи]?)\s+(?:на\s+)?(?:такси|тачк[ауе]|машин[ауе]|метро|автобус[а-я]*)", 4),
        (r"(?:поездк[а-я]*|аренд[а-я]*|прокат[а-я]*|катал[а-я]*|ехал[а-я]*|на)\s+(?:электро)?самокат[а-я]*", 4),
        (r"(?:автобус[а-я]*|трамва[а-я]*|троллейбус[а-я]*|электричк[а-я]*|ласточк[а-я]*|маршрутк[а-я]*|мцд|мцк)", 3),
        (r"(?:парковк[а-я]*|паркинг[а-я]*|платн[а-я]+\s+дорог[а-я]*|транспондер[а-я]*|автодор[а-я]*|ин\s*драйв[а-я]*|indrive)", 3),
    ),
    "PHARMACY": (
        (r"аптек[а-я]*", 4),
        (r"лекарств[а-я]*", 3),
        (r"медикамент[а-я]*", 3),
        (r"таблетк[а-я]*", 3),
        (r"витамин[а-я]*", 3),
        (r"бад[ыаов]?", 3),
        (r"(?:маз[ьи]|сироп[а-я]*|капл[ия]|спре[йя]|пластыр[а-я]*|препарат[а-я]*|бинт[а-я]*|шприц[а-я]*|градусник[а-я]*|термометр[а-я]*|тонометр[а-я]*|ингалятор[а-я]*|антибиотик[а-я]*|обезбол[а-я]*|линз[а-я]*)", 3),
        (r"(?:парацетамол[а-я]*|ибупрофен[а-я]*|нурофен[а-я]*|аспирин[а-я]*|терафлю|кагоцел[а-я]*|ингавирин[а-я]*|мирамистин[а-я]*|хлоргексидин[а-я]*|називин[а-я]*|стрепсилс[а-я]*|лизобакт[а-я]*)", 3),
    ),
    "MARKETPLACES": (
        (r"маркетплейс[а-я]*", 4),
        (r"пункт[а-я]*\s+выдач[а-я]*", 4),
        (r"\bпвз\b", 4),
        (r"заказ[а-я]*\s+(?:на|с)\s+маркет[а-я]*", 3),
        (r"интернет[\s-]+магазин[а-я]*", 3),
    ),
    "ELECTRONICS": (
        (r"электроник[а-я]*", 4),
        (r"бытов[а-я]+\s+техник[а-я]*", 4),
        (r"кофемашин[а-я]*|кофеварк[а-я]*", 4),
        (r"техник[а-я]*", 2),
        (r"(?:iphone[a-z0-9]*|i[\s-]*phone[a-z0-9]*|айфон[а-я0-9]*|аифон[а-я0-9]*|ай[\s-]+фон[а-я0-9]*|аи[\s-]+фон[а-я0-9]*|айфун[а-я0-9]*|ифон[а-я0-9]*|ойфон[а-я0-9]*)", 4),
        (r"(?:ipad[a-z0-9]*|айпад[а-я0-9]*|аипад[а-я0-9]*|ай[\s-]+пад[а-я0-9]*|macbook[a-z0-9]*|mac[\s-]*(?:book|air|pro|mini|studio)|imac|макбук[а-я0-9]*|мак[\s-]+бук[а-я0-9]*|мак[\s-]+(?:эйр|аир|про|мини|студио)|аймак[а-я]*)", 4),
        (r"(?:airpods[a-z0-9]*|аирпод[а-я0-9]*|эйрпод[а-я0-9]*|эрпод[а-я0-9]*|подс[ыао][а-я]*|apple\s*watch|эпл\s*вотч|(?:эпл|эппл|apple)(?![\s-]*(?:сидр|сок|яблок)))", 3),
        (r"(?:смартфон[а-я]*|телефон[а-я]*|мобил[а-я]*|мобильник[а-я]*|андроид[а-я]*|android|гаджет[а-я]*|девайс[а-я]*)", 3),
        (r"(?:ноут[а-я]*|комп[а-я]*|пк|моноблок[а-я]*|системн[а-я]+\s+блок[а-я]*|планшет[а-я]*|телевизор[а-я]*|телек[а-я]*|проектор[а-я]*)", 3),
        (r"(?:samsung|самсунг[а-я]*|galaxy|гэлакси|xiaomi|сяом[а-я]*|ксиом[а-я]*|шаом[а-я]*|redmi|редм[а-я]*|poco|поко|huawei|хуаве[а-я]*|honor|хонор[а-я]*|realme|риалми|pixel|пиксел[а-я]*|oneplus|ванплас[а-я]*)", 3),
        (r"(?:sony|сони|playstation|плейстейш[а-я]*|плэйстейш[а-я]*|плойк[а-я]*|ps[45]|пс\s*[45]|xbox|икс[\s-]*бокс[а-я]*|nintendo|нинтенд[а-я]*|геймпад[а-я]*|джойстик[а-я]*|asus|асус[а-я]*|acer|эйсер[а-я]*|lenovo|леново|dyson|дайсон[а-я]*|jbl|marshall|garmin|gopro)", 3),
        (r"(?:наушник[а-я]*|гарнитур[а-я]*|колонк[а-я]*|яндекс\s+станц[а-я]*|саундбар[а-я]*|смарт[\s-]*час[а-я]*|умн[а-я]+\s+час[а-я]*|фитнес[\s-]*браслет[а-я]*)", 3),
        (r"(?:монитор[а-я]*|клавиатур[а-я]*|мышк[а-я]*|видеокарт[а-я]*|процессор[а-я]*|материнск[а-я]+\s+плат[а-я]*|оперативк[а-я]*|ссд|ssd|hdd|жестк[а-я]+\s+диск[а-я]*|флешк[а-я]*|карт[а-я]+\s+памят[а-я]*)", 3),
        (r"(?:зарядк[а-я]*|зарядн[а-я]*|адаптер[а-я]*|блок\s+питани[а-я]*|кабел[а-я]*|провод[а-я]*|пауэр\s*банк[а-я]*|повер\s*банк[а-я]*|power\s*bank|роутер[а-я]*|принтер[а-я]*|мфу|защитн[а-я]+\s+стекл[а-я]*)", 3),
        (r"(?:чех[оа]?л[а-я]*|стекл[а-я]*)\s+(?:на|для)\s+(?:телефон|смартфон|айфон|аифон|iphone|айпад|ipad|планшет)[а-я]*", 4),
        (r"(?:фотоаппарат[а-я]*|видеокамер[а-я]*|экшн[\s-]*камер[а-я]*|веб[\s-]*камер[а-я]*|квадрокоптер[а-я]*|дрон[а-я]*|электросамокат[а-я]*)", 3),
        (r"(?:холодильник[а-я]*|морозилк[а-я]*|стиралк[а-я]*|стиральн[а-я]+\s+машин[а-я]*|посудомойк[а-я]*|пылесос[а-я]*|робот[\s-]*пылесос[а-я]*|микроволновк[а-я]*|духовк[а-я]*|мультиварк[а-я]*|аэрогриль[а-я]*|блендер[а-я]*|миксер[а-я]*|тостер[а-я]*|чайник[а-я]*|утюг[а-я]*|отпаривател[а-я]*|фен[а-я]*|триммер[а-я]*|электробритв[а-я]*|кондиционер[а-я]*|обогревател[а-я]*|увлажнител[а-я]*)", 3),
    ),
    "CLOTHING": (
        (r"одежд[а-я]*", 4),
        (r"обув[а-я]*", 4),
        (r"(?:шмот[а-я]*|гардероб[а-я]*)", 3),
        (r"(?:куртк[а-я]*|ветровк[а-я]*|пуховик[а-я]*|пальт[а-я]*|плащ[а-я]*|шуб[а-я]*|кроссовк[а-я]*|кросс[аы][а-я]*|кед(?:ы|а|ов|ами|ах)|ботин[оа]?к[а-я]*|сапог[а-я]*|туфл[а-я]*|сланц[а-я]*|шлепк[а-я]*|тапк[а-я]*|тапочк[а-я]*)", 3),
        (r"(?:джинс[а-я]*|брюк[а-я]*|штан[ыо][а-я]*|шорт[а-я]*|рубашк[а-я]*|футболк[а-я]*|худи|свитшот[а-я]*|лонгслив[а-я]*|толстовк[а-я]*|кофт[а-я]*|плать[а-я]*|юбк[а-я]*|свитер[а-я]*|джемпер[а-я]*|кардиган[а-я]*|водолазк[а-я]*|пиджак[а-я]*|жилет[а-я]*|костюм[а-я]*)", 3),
        (r"(?:пижам[а-я]*|трус[а-я]*|колготк[а-я]*|купальник[а-я]*|плавк[а-я]*|шапк[а-я]*|кепк[а-я]*|бейсболк[а-я]*|шарф[а-я]*|перчатк[а-я]*|варежк[а-я]*|носк[ио][а-я]*|сумк[а-я]*|рюкзак[а-я]*)", 3),
        (r"(?:nike|найк[а-я]*|adidas|адидас[а-я]*|puma|пум[аеуы]|reebok|рибок[а-я]*|new\s*balance|zara|зара|uniqlo|юникло|h&m|bershka|бершк[а-я]*|columbia|коламби[а-я]*)", 3),
    ),
    "TRAVEL": (
        (r"путешеств[а-я]*", 4),
        (r"авиабилет[а-я]*", 4),
        (r"ж/?д\s*билет[а-я]*", 4),
        (r"билет[а-я]*\s+(?:на\s+)?(?:самол[её]т|поезд|рейс)", 4),
        (r"билет[а-я]*", 2),
        (r"(?:отел[а-я]*|гостиниц[а-я]*|хостел[а-я]*|апартамент[а-я]*|санатори[а-я]*|турбаз[а-я]*|отпуск[а-я]*|пут[её]вк[а-я]*|перел[её]т[а-я]*|самол[её]т[а-я]*|аэропорт[а-я]*|вокзал[а-я]*|сапсан[а-я]*|плацкарт[а-я]*|экскурси[а-я]*|багаж[а-я]*)", 3),
    ),
    "ALL_PURCHASES": (
        (r"(?:ремонт[а-я]*|стройк[а-я]*|стройматериал[а-я]*|инструмент[а-я]*|дрел[а-я]*|шуруповерт[а-я]*|краск[а-я]*|обо[ияй][а-я]*|ламинат[а-я]*|сантехник[а-я]*)", 3),
        (r"(?:косметик[а-я]*|парфюм[а-я]*|дух(?:и|ов|ами))", 3),
        (r"(?:зоомагазин[а-я]*|корм[а-я]*\s+для|ветеринар[а-я]*|ветклиник[а-я]*)", 3),
        (r"(?:мебел[а-я]*|диван[а-я]*|шкаф[а-я]*|кроват[а-я]*|матрас[а-я]*|посуд[а-я]*|постельн[а-я]+\s+бель[а-я]*|букет[а-я]*|цвет(?:ы|ов|ок|ами)|подар[оа]к[а-я]*|сувенир[а-я]*|книг[а-я]*|игрушк[а-я]*|конструктор[а-я]*|лего|lego)", 3),
        (r"(?:стрижк[а-я]*|парикмахер[а-я]*|барбершоп[а-я]*|салон[а-я]*\s+красот[а-я]*|маникюр[а-я]*|педикюр[а-я]*|массаж[а-я]*|фитнес[а-я]*|спортзал[а-я]*|тренажерк[а-я]*|бассейн[а-я]*|абонемент[а-я]*|кино|кинотеатр[а-я]*|театр[а-я]*|концерт[а-я]*|боулинг[а-я]*|караоке|аквапарк[а-я]*|канцтовар[а-я]*)", 3),
        (r"(?:автосервис[а-я]*|автомойк[а-я]*|мойк[а-я]+\s+(?:машин|авто)|шиномонтаж[а-я]*|запчаст[а-я]*|стоматолог[а-я]*|клиник[а-я]*|анализ[ыао][а-я]*|жкх|коммуналк[а-я]*|квартплат[а-я]*)", 3),
    ),
}

_PROTECTED_TOKEN_PATTERNS: tuple[str, ...] = (
    r"36(?:[.,]\s*|\s+и\s+)6",
    r"(?:^|\s)[xх]5\b",
    r"\b5\s*ka\b",
    r"\bs\s*7\b",
    r"\bc\s*7\b",
    r"4\s+лап[а-я]*",
    r"\b(?:айфон|аифон|iphone|ipad|айпад|pixel|пиксель|samsung|galaxy|redmi|poco|playstation|ps|пс|xbox)\s*(?:pro|про|max|макс|ultra|ультра|plus|плюс|mini|мини|air|эйр|se)?\s*(?:1[0-9]|2[0-6]|[4-9])\b",
    r"\bаи[-\s]*(?:92|95|98|100)\b",
    r"\b(?:92|95|98|100)[-\s]*(?:й|й\s+бензин|бензин|го|ого|ым)\b",
    r"\b\d+(?:[.,]\d+)?\s*(?:%|процент[а-я]*)",
    r"\b\d+(?:[.,]\d+)?\s*(?:кг|грамм[а-я]*|гр|литр[а-я]*|л|шт(?:ук[аи]?)?|пач(?:ек|к[аиу])|бутыл[а-я]*)\b",
)

_NUM_WORDS: dict[str, int] = {
    "ноль": 0,
    "один": 1, "одна": 1, "одно": 1, "одну": 1,
    "два": 2, "две": 2, "двух": 2,
    "три": 3, "трех": 3, "трёх": 3,
    "четыре": 4, "четырех": 4, "четырёх": 4,
    "пять": 5, "пяти": 5,
    "шесть": 6, "шести": 6,
    "семь": 7, "семи": 7,
    "восемь": 8, "восьми": 8,
    "девять": 9, "девяти": 9,
    "десять": 10, "десяти": 10,
    "одиннадцать": 11, "двенадцать": 12, "тринадцать": 13, "четырнадцать": 14,
    "пятнадцать": 15, "шестнадцать": 16, "семнадцать": 17, "восемнадцать": 18, "девятнадцать": 19,
    "двадцать": 20, "двадцати": 20,
    "тридцать": 30, "тридцати": 30,
    "сорок": 40, "сорока": 40,
    "пятьдесят": 50, "пятидесяти": 50,
    "шестьдесят": 60, "шестидесяти": 60,
    "семьдесят": 70, "семидесяти": 70,
    "восемьдесят": 80, "восьмидесяти": 80,
    "девяносто": 90, "девяноста": 90,
    "сто": 100, "ста": 100,
    "двести": 200, "двухсот": 200,
    "триста": 300, "трехсот": 300, "трёхсот": 300,
    "четыреста": 400, "четырехсот": 400, "четырёхсот": 400,
    "пятьсот": 500, "пятисот": 500,
    "шестьсот": 600, "шестисот": 600,
    "семьсот": 700, "семисот": 700,
    "восемьсот": 800, "восьмисот": 800,
    "девятьсот": 900, "девятисот": 900,
}

_THOUSAND_WORDS = {
    "тысяча", "тысячи", "тысяч", "тысячу", "тыс",
    "тыща", "тыщи", "тыщ", "тыщу",
    "косарь", "косаря", "косарей",
    "кусок", "куска", "кусков",
}


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower().replace("ё", "е"))


def _wrap_boundary(pattern: str) -> re.Pattern[str]:
    return re.compile(rf"(?:^|(?<![а-яa-z0-9])){pattern}(?=$|(?![а-яa-z0-9]))", re.IGNORECASE)


_COMPILED_MERCHANTS: tuple[tuple[MerchantEntry, tuple[re.Pattern[str], ...]], ...] = tuple(
    (entry, tuple(_wrap_boundary(p) for p in entry.patterns))
    for entry in MERCHANT_CATALOG
)

_COMPILED_CATEGORIES: dict[str, tuple[tuple[re.Pattern[str], int], ...]] = {
    cat: tuple((_wrap_boundary(p), weight) for p, weight in pairs)
    for cat, pairs in CATEGORY_KEYWORDS.items()
}


def _strip_protected_numbers(norm_text: str) -> str:
    cleaned = norm_text
    for pat in _PROTECTED_TOKEN_PATTERNS:
        cleaned = re.sub(pat, " ", cleaned, flags=re.IGNORECASE)
    return cleaned


def _format_amount(value: Decimal) -> str | None:
    if value <= 0 or value > Decimal("100000000"):
        return None
    if value == value.to_integral_value():
        return str(int(value))
    return f"{value.quantize(Decimal('0.01'))}".rstrip("0").rstrip(".")


def _parse_spoken_amount(cleaned_text: str) -> str | None:
    # Colloquial fractional idioms first.
    if re.search(r"(?:^|\s)полтор[ыа]\s*(?:тысяч[аиу]?|тыщ[аиу]?|тыс\.?|косар[яей]|куск[аов]*)", cleaned_text):
        rest_match = re.search(
            r"полтор[ыа]\s*(?:тысяч[аиу]?|тыщ[аиу]?|тыс\.?)\s+([а-я]+)", cleaned_text
        )
        extra = _NUM_WORDS.get(rest_match.group(1), 0) if rest_match else 0
        return str(1500 + extra)

    if re.search(r"(?:^|\s)пол\s*(?:тысяч[аиу]?|тыщ[аиу]?|тыс\.?)", cleaned_text):
        return "500"

    # Mixed digit + half + thousand ("2 с половиной тысячи", "две с половиной тыщи").
    half_match = re.search(
        r"(?:(\d+)|([а-я]+))\s+с\s+половин[оае]й\s*(?:тысяч[аиу]?|тыщ[аиу]?|тыс\.?|косар[яей]|куск[аов]*)",
        cleaned_text,
    )
    if half_match:
        if half_match.group(1):
            base = int(half_match.group(1))
        else:
            base = _NUM_WORDS.get(half_match.group(2), 0)
        if base > 0:
            return str(base * 1000 + 500)

    tokens = re.findall(r"[а-я]+|\d+(?:[.,]\d+)?", cleaned_text)
    best_total = 0
    best_has_currency = False

    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok not in _NUM_WORDS and tok not in _THOUSAND_WORDS:
            i += 1
            continue

        total = 0
        current = 0
        j = i
        saw_number = False
        while j < len(tokens):
            t = tokens[j]
            if t in _NUM_WORDS:
                current += _NUM_WORDS[t]
                saw_number = True
                j += 1
            elif t in _THOUSAND_WORDS:
                mult = current if current > 0 else 1
                total += mult * 1000
                current = 0
                saw_number = True
                j += 1
            elif t in ("рубль", "рубля", "рублей", "руб", "р", "₽"):
                break
            else:
                break

        candidate = total + current
        if saw_number and candidate > 0:
            has_currency = j < len(tokens) and tokens[j] in (
                "рубль", "рубля", "рублей", "руб", "р", "₽"
            )
            if has_currency and not best_has_currency:
                best_total = candidate
                best_has_currency = True
            elif has_currency == best_has_currency and candidate > best_total:
                best_total = candidate
        i = max(i + 1, j)

    return str(best_total) if best_total > 0 else None


def extract_amount(text: str) -> str | None:
    cleaned = _strip_protected_numbers(normalize_text(text))

    # 1) Numeric values with explicit multiplier or currency/preposition cues.
    numeric_pattern = re.compile(
        r"(?P<prefix>\b(?:на|за|чек(?:\s+на)?|сумм[ауе](?:\s+в)?|итого|потратил|вышло|выходит|оплатить|стоит)\s+)?"
        r"(?P<num>\d{1,3}(?:[\s\u00a0]\d{3})+|\d+(?:[.,]\d{1,2})?)"
        r"\s*(?P<mult>тысяч[аиу]?|тыщ[аиу]?|тыс\.?|[кk](?![а-яa-z0-9]))?"
        r"\s*(?P<curr>руб(?:л(?:я|ей|ь)?)?\.?|р\.?(?![а-яa-z0-9])|₽)?",
        re.IGNORECASE,
    )

    candidates: list[tuple[int, Decimal]] = []
    for match in numeric_pattern.finditer(cleaned):
        raw_num = match.group("num").replace(" ", "").replace("\u00a0", "").replace(",", ".")
        try:
            val = Decimal(raw_num)
        except InvalidOperation:
            continue
        if val <= 0:
            continue
        mult = match.group("mult")
        curr = match.group("curr")
        prefix = match.group("prefix")

        if mult:
            val *= Decimal("1000")

        score = 1
        if curr:
            score += 4
        if mult:
            score += 3
        if prefix:
            score += 2
        candidates.append((score, val))

    if candidates:
        candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
        if candidates[0][0] == 1:
            spoken = _parse_spoken_amount(cleaned)
            if spoken:
                return spoken
        formatted = _format_amount(candidates[0][1])
        if formatted:
            return formatted

    # 2) Spoken Russian numbers ("пятьсот рублей", "две с половиной тысячи").
    return _parse_spoken_amount(cleaned)


_FUZZY_STOPWORDS = {
    "привет", "здаров", "здоров", "подскажи", "карта", "карту", "рубль", "рубля", "рублей",
    "покупка", "заказ", "магазин", "заправка", "заправке", "бензин", "бензину", "продукты",
    "тысяча", "тысячи", "тысяч", "полторы", "деньги", "чек",
}

_FUZZY_SKIP_MERCHANT_NAMES = {"верный", "трасса", "островок", "подружка", "победа"}

_FUZZY_CANONICAL_NAMES: tuple[tuple[str, MerchantEntry], ...] = tuple(
    (normalize_text(entry.name.split("(")[0].strip()), entry)
    for entry in MERCHANT_CATALOG
    if len(entry.name.split("(")[0].strip()) >= 5
    and normalize_text(entry.name.split("(")[0].strip()) not in _FUZZY_SKIP_MERCHANT_NAMES
)

_SAMOKAT_RIDE_RE = re.compile(
    r"\b(?:поездк[а-я]*|аренд[а-я]*|прокат[а-я]*|катал[а-я]*|ехал[а-я]*|на)\s+(?:электро)?самокат[а-я]*",
    re.IGNORECASE,
)


def match_merchant(text: str) -> MerchantEntry | None:
    norm = normalize_text(text)
    best: tuple[int, MerchantEntry] | None = None
    skip_samokat = bool(_SAMOKAT_RIDE_RE.search(norm))

    for entry, patterns in _COMPILED_MERCHANTS:
        if entry.id == "samokat" and skip_samokat:
            continue
        for pat in patterns:
            m = pat.search(norm)
            if m:
                score = len(m.group(0))
                if best is None or score > best[0]:
                    best = (score, entry)
    if best:
        return best[1]

    # Gentle fuzzy fallback for slight speech-to-text phonetic shifts (min 5 chars, >= 0.84 ratio).
    words = [w for w in re.findall(r"[а-яa-z0-9]{5,}", norm) if w not in _FUZZY_STOPWORDS]
    best_fuzzy: tuple[float, MerchantEntry] | None = None
    for word in words:
        for cand_name, entry in _FUZZY_CANONICAL_NAMES:
            if entry.id == "samokat" and skip_samokat:
                continue
            if " " in cand_name or len(cand_name) < 5:
                continue
            ratio = SequenceMatcher(None, word, cand_name).ratio()
            if ratio >= 0.84 and (best_fuzzy is None or ratio > best_fuzzy[0]):
                best_fuzzy = (ratio, entry)
    return best_fuzzy[1] if best_fuzzy else None


_CATEGORY_FUZZY_LEXICON: tuple[tuple[str, str], ...] = (
    ("супермаркет", "SUPERMARKETS"),
    ("продукты", "SUPERMARKETS"),
    ("конфеты", "SUPERMARKETS"),
    ("шоколад", "SUPERMARKETS"),
    ("пельмени", "SUPERMARKETS"),
    ("колбаса", "SUPERMARKETS"),
    ("мороженое", "SUPERMARKETS"),
    ("шаурма", "CAFE"),
    ("шаверма", "CAFE"),
    ("шавуха", "CAFE"),
    ("ресторан", "CAFE"),
    ("кофейня", "CAFE"),
    ("капучино", "CAFE"),
    ("американо", "CAFE"),
    ("круассан", "CAFE"),
    ("пиццерия", "CAFE"),
    ("столовая", "CAFE"),
    ("бургер", "CAFE"),
    ("электроника", "ELECTRONICS"),
    ("смартфон", "ELECTRONICS"),
    ("телефон", "ELECTRONICS"),
    ("ноутбук", "ELECTRONICS"),
    ("наушники", "ELECTRONICS"),
    ("холодильник", "ELECTRONICS"),
    ("телевизор", "ELECTRONICS"),
    ("плейстейшен", "ELECTRONICS"),
    ("клавиатура", "ELECTRONICS"),
    ("зарядка", "ELECTRONICS"),
    ("пылесос", "ELECTRONICS"),
    ("кроссовки", "CLOTHING"),
    ("футболка", "CLOTHING"),
    ("толстовка", "CLOTHING"),
    ("куртка", "CLOTHING"),
    ("одежда", "CLOTHING"),
    ("путешествие", "TRAVEL"),
    ("авиабилет", "TRAVEL"),
    ("гостиница", "TRAVEL"),
    ("лекарство", "PHARMACY"),
    ("таблетки", "PHARMACY"),
    ("витамины", "PHARMACY"),
    ("аптека", "PHARMACY"),
    ("заправка", "FUEL"),
    ("каршеринг", "TAXI"),
    ("маркетплейс", "MARKETPLACES"),
    ("косметика", "ALL_PURCHASES"),
    ("строительные", "ALL_PURCHASES"),
)


def match_category_by_keywords(text: str) -> str | None:
    norm = normalize_text(text)
    best_cat: str | None = None
    best_score = 0

    for cat_code, rules in _COMPILED_CATEGORIES.items():
        score = 0
        for pat, weight in rules:
            if pat.search(norm):
                score += weight
        if score > best_score:
            best_score = score
            best_cat = cat_code

    if best_score > 0:
        return best_cat

    words = [w for w in re.findall(r"[а-яa-z]{6,}", norm) if w not in _FUZZY_STOPWORDS]
    best_fuzzy: tuple[float, str] | None = None
    for word in words:
        for cand_word, cat_code in _CATEGORY_FUZZY_LEXICON:
            ratio = SequenceMatcher(None, word, cand_word).ratio()
            if ratio >= 0.85 and (best_fuzzy is None or ratio > best_fuzzy[0]):
                best_fuzzy = (ratio, cat_code)
    return best_fuzzy[1] if best_fuzzy else None


def _try_local_qwen(text: str) -> dict | None:
    """Optional local Qwen/Ollama JSON extractor when VOICE_LLM_URL is configured."""
    llm_url = settings.voice_llm_url.strip()
    if not llm_url:
        return None

    system_prompt = (
        "Извлеки параметры покупки из русской фразы и верни ТОЛЬКО JSON без markdown:\n"
        '{"amount_rub": число_или_null, "category_code": один_из_кодов_или_null, "merchant_name": строка_или_null}.\n'
        f"Допустимые category_code: {', '.join(CATEGORY_NAMES.keys())}."
    )

    try:
        if "/api/chat" in llm_url:
            payload = {
                "model": settings.voice_llm_model,
                "stream": False,
                "format": "json",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": text},
                ],
                "options": {"temperature": 0},
            }
            resp = httpx.post(llm_url, json=payload, timeout=settings.voice_llm_timeout_sec)
            resp.raise_for_status()
            content = resp.json().get("message", {}).get("content", "")
        else:
            payload = {
                "model": settings.voice_llm_model,
                "temperature": 0,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": text},
                ],
            }
            resp = httpx.post(llm_url, json=payload, timeout=settings.voice_llm_timeout_sec)
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]

        match = re.search(r"\{.*\}", content, flags=re.DOTALL)
        if not match:
            return None
        parsed = json.loads(match.group(0))
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        logger.warning("voice_llm_fallback_to_rules", exc_info=True)
        return None


def _build_hint(merchant_name: str | None, category_name: str | None, amount_rub: str | None) -> str:
    parts: list[str] = []
    if merchant_name:
        parts.append(merchant_name)
    if category_name:
        parts.append(category_name)
    if amount_rub:
        parts.append(f"{amount_rub} ₽")
    return " · ".join(parts) if parts else "Не удалось выделить параметры - уточните сумму или место"


def parse_voice_command(text: str) -> dict:
    clean_transcript = re.sub(r"\s+", " ", text.strip())
    merchant = match_merchant(clean_transcript)
    category_code = merchant.category_code if merchant else match_category_by_keywords(clean_transcript)
    amount_rub = extract_amount(clean_transcript)
    parser_source = "rules"

    llm_data = _try_local_qwen(clean_transcript)
    if llm_data:
        parser_source = "hybrid"
        llm_cat = str(llm_data.get("category_code") or "").upper()
        if not category_code and llm_cat in CATEGORY_NAMES:
            category_code = llm_cat
        if not merchant and llm_data.get("merchant_name"):
            merchant = match_merchant(str(llm_data["merchant_name"]))
            if merchant and not category_code:
                category_code = merchant.category_code
        if not amount_rub and llm_data.get("amount_rub") is not None:
            try:
                formatted = _format_amount(Decimal(str(llm_data["amount_rub"]).replace(",", ".")))
                if formatted:
                    amount_rub = formatted
            except InvalidOperation:
                pass
        if (category_code == llm_cat or not merchant) and llm_cat in CATEGORY_NAMES and amount_rub:
            parser_source = "qwen" if not match_merchant(clean_transcript) else "hybrid"

    category_name = CATEGORY_NAMES.get(category_code) if category_code else None
    merchant_id = merchant.id if merchant else None
    merchant_name = merchant.name if merchant else None

    if amount_rub and category_code:
        confidence = "high"
    elif amount_rub or category_code:
        confidence = "medium"
    else:
        confidence = "low"

    return {
        "transcript": clean_transcript,
        "amount_rub": amount_rub,
        "category_code": category_code,
        "category_name": category_name,
        "merchant_id": merchant_id,
        "merchant_name": merchant_name,
        "parser_source": parser_source,
        "confidence": confidence,
        "matched_hint": _build_hint(merchant_name, category_name, amount_rub),
    }
