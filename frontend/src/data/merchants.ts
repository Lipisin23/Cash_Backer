export interface MerchantPreset {
  id: string;
  name: string;
  categoryCode:
    | 'SUPERMARKETS'
    | 'CAFE'
    | 'TAXI'
    | 'FUEL'
    | 'PHARMACY'
    | 'MARKETPLACES'
    | 'ELECTRONICS'
    | 'CLOTHING'
    | 'TRAVEL'
    | 'ALL_PURCHASES';
  aliases?: string[];
}

export const MERCHANTS: MerchantPreset[] = [
  // Супермаркеты
  { id: 'pyaterochka', name: 'Пятёрочка', categoryCode: 'SUPERMARKETS', aliases: ['5ka', 'x5', 'pyaterochka', 'пятерочка'] },
  { id: 'perekrestok', name: 'Перекрёсток', categoryCode: 'SUPERMARKETS', aliases: ['x5', 'perekrestok', 'перекресток'] },
  { id: 'magnit', name: 'Магнит', categoryCode: 'SUPERMARKETS', aliases: ['magnit', 'магнит косметик', 'гипермаркет магнит'] },
  { id: 'lenta', name: 'Лента', categoryCode: 'SUPERMARKETS', aliases: ['lenta', 'гипер лента'] },
  { id: 'dixy', name: 'Дикси', categoryCode: 'SUPERMARKETS', aliases: ['dixy'] },
  { id: 'vkusvill', name: 'ВкусВилл', categoryCode: 'SUPERMARKETS', aliases: ['vkusvill', 'избенка'] },
  { id: 'auchan', name: 'Ашан', categoryCode: 'SUPERMARKETS', aliases: ['auchan'] },
  { id: 'okey', name: 'О’КЕЙ', categoryCode: 'SUPERMARKETS', aliases: ['окей', 'okey'] },
  { id: 'metro', name: 'METRO', categoryCode: 'SUPERMARKETS', aliases: ['метро кэш'] },
  { id: 'kb', name: 'Красное&Белое', categoryCode: 'SUPERMARKETS', aliases: ['кб', 'красное и белое', 'kb'] },
  { id: 'bristol', name: 'Бристоль', categoryCode: 'SUPERMARKETS', aliases: ['bristol'] },
  { id: 'verny', name: 'Верный', categoryCode: 'SUPERMARKETS', aliases: ['verny'] },
  { id: 'azbuka', name: 'Азбука Вкуса', categoryCode: 'SUPERMARKETS', aliases: ['azbuka vkusa', 'ав'] },
  { id: 'chizhik', name: 'Чижик', categoryCode: 'SUPERMARKETS', aliases: ['x5', 'chizhik'] },
  { id: 'svetofor', name: 'Светофор', categoryCode: 'SUPERMARKETS', aliases: ['svetofor'] },
  { id: 'samokat', name: 'Самокат', categoryCode: 'SUPERMARKETS', aliases: ['samokat', 'доставка продуктов'] },
  { id: 'lavka', name: 'Яндекс Лавка', categoryCode: 'SUPERMARKETS', aliases: ['лавка', 'yandex lavka'] },
  { id: 'kuper', name: 'Купер (СберМаркет)', categoryCode: 'SUPERMARKETS', aliases: ['купер', 'сбермаркет', 'sbermarket'] },
  { id: 'globus', name: 'Глобус', categoryCode: 'SUPERMARKETS', aliases: ['globus'] },
  { id: 'spar', name: 'SPAR / Eurospar', categoryCode: 'SUPERMARKETS', aliases: ['спар', 'евроспар'] },

  // АЗС и топливо
  { id: 'lukoil', name: 'Лукойл', categoryCode: 'FUEL', aliases: ['lukoil', 'азс лукойл'] },
  { id: 'gazpromneft', name: 'Газпромнефть', categoryCode: 'FUEL', aliases: ['гпн', 'gazpromneft', 'азс газпром'] },
  { id: 'rosneft', name: 'Роснефть', categoryCode: 'FUEL', aliases: ['rosneft', 'рн'] },
  { id: 'tatneft', name: 'Татнефть', categoryCode: 'FUEL', aliases: ['tatneft', 'танеко'] },
  { id: 'bashneft', name: 'Башнефть', categoryCode: 'FUEL', aliases: ['bashneft'] },
  { id: 'teboil', name: 'Teboil (Shell)', categoryCode: 'FUEL', aliases: ['тебойл', 'shell', 'шелл'] },
  { id: 'bp', name: 'BP', categoryCode: 'FUEL', aliases: ['бп', 'азс bp'] },
  { id: 'neftmagistral', name: 'Нефтьмагистраль', categoryCode: 'FUEL', aliases: ['neftmagistral'] },
  { id: 'trassa', name: 'Трасса', categoryCode: 'FUEL', aliases: ['азс трасса'] },
  { id: 'yandex-zapravki', name: 'Яндекс Заправки', categoryCode: 'FUEL', aliases: ['заправки', 'топливо'] },

  // Кафе и рестораны
  { id: 'vkusno-i-tochka', name: 'Вкусно - и точка', categoryCode: 'CAFE', aliases: ['мак', 'макдональдс', 'mcdonalds', 'вкусно и точка'] },
  { id: 'rostics', name: 'Rostic’s (KFC)', categoryCode: 'CAFE', aliases: ['ростикс', 'kfc', 'кфс'] },
  { id: 'burger-king', name: 'Burger King', categoryCode: 'CAFE', aliases: ['бургер кинг', 'bk', 'бк'] },
  { id: 'dodo', name: 'Додо Пицца', categoryCode: 'CAFE', aliases: ['dodo', 'додо'] },
  { id: 'teremok', name: 'Теремок', categoryCode: 'CAFE', aliases: ['teremok'] },
  { id: 'kroshka-kartoshka', name: 'Крошка Картошка', categoryCode: 'CAFE', aliases: ['крошка картошка'] },
  { id: 'shokoladnitsa', name: 'Шоколадница', categoryCode: 'CAFE', aliases: ['shokoladnitsa', 'кофе'] },
  { id: 'cofix', name: 'Cofix', categoryCode: 'CAFE', aliases: ['кофикс', 'кофе'] },
  { id: 'surf-coffee', name: 'Surf Coffee', categoryCode: 'CAFE', aliases: ['серф кофе', 'кофейня'] },
  { id: 'one-price-coffee', name: 'One Price Coffee', categoryCode: 'CAFE', aliases: ['ван прайс кофе'] },
  { id: 'stars-coffee', name: 'Stars Coffee', categoryCode: 'CAFE', aliases: ['старбакс', 'starbucks', 'старс кофе'] },
  { id: 'tanuki', name: 'Тануки', categoryCode: 'CAFE', aliases: ['tanuki', 'роллы', 'суши'] },
  { id: 'yakitoriya', name: 'Якитория', categoryCode: 'CAFE', aliases: ['yakitoriya'] },
  { id: 'mu-mu', name: 'Му-Му', categoryCode: 'CAFE', aliases: ['муму', 'столовая'] },
  { id: 'grabli', name: 'Грабли', categoryCode: 'CAFE', aliases: ['grabli'] },
  { id: 'yandex-eda', name: 'Яндекс Еда', categoryCode: 'CAFE', aliases: ['eda', 'доставка еды'] },
  { id: 'delivery-club', name: 'Маркет Деливери (Delivery)', categoryCode: 'CAFE', aliases: ['деливери', 'delivery'] },

  // Маркетплейсы
  { id: 'wildberries', name: 'Wildberries', categoryCode: 'MARKETPLACES', aliases: ['вб', 'wb', 'вайлдберриз', 'вайлдберис'] },
  { id: 'ozon', name: 'Ozon', categoryCode: 'MARKETPLACES', aliases: ['озон'] },
  { id: 'yandex-market', name: 'Яндекс Маркет', categoryCode: 'MARKETPLACES', aliases: ['маркет', 'beru', 'yandex market'] },
  { id: 'megamarket', name: 'Мегамаркет', categoryCode: 'MARKETPLACES', aliases: ['сбермегамаркет', 'megamarket'] },
  { id: 'aliexpress', name: 'AliExpress', categoryCode: 'MARKETPLACES', aliases: ['алиэкспресс', 'али'] },
  { id: 'lamoda', name: 'Lamoda', categoryCode: 'CLOTHING', aliases: ['ламода'] },
  { id: 'kazanexpress', name: 'Магнит Маркет (KazanExpress)', categoryCode: 'MARKETPLACES', aliases: ['магнит маркет', 'kazanexpress'] },
  { id: 'avito', name: 'Авито Доставка', categoryCode: 'MARKETPLACES', aliases: ['avito'] },

  // Аптеки
  { id: 'rigla', name: 'Ригла', categoryCode: 'PHARMACY', aliases: ['rigla'] },
  { id: '366', name: 'Аптека 36,6', categoryCode: 'PHARMACY', aliases: ['36.6', '36,6', 'тридцать шесть и шесть'] },
  { id: 'gorzdrav', name: 'Горздрав', categoryCode: 'PHARMACY', aliases: ['gorzdrav'] },
  { id: 'stolichki', name: 'Столички', categoryCode: 'PHARMACY', aliases: ['stolichki'] },
  { id: 'planetazdorovya', name: 'Планета Здоровья', categoryCode: 'PHARMACY', aliases: ['планета здоровья'] },
  { id: 'eapteka', name: 'ЕАПТЕКА (Сбер Еаптека)', categoryCode: 'PHARMACY', aliases: ['еаптека', 'сбер еаптека'] },
  { id: 'zdravcity', name: 'Здравсити', categoryCode: 'PHARMACY', aliases: ['zdravcity'] },
  { id: 'aptekavitaplus', name: 'Вита Экспресс', categoryCode: 'PHARMACY', aliases: ['вита', 'vita'] },
  { id: 'aptekiru', name: 'Аптека.ру', categoryCode: 'PHARMACY', aliases: ['apteka.ru'] },
  { id: 'neopharm', name: 'Неофарм', categoryCode: 'PHARMACY', aliases: ['neopharm'] },
  { id: 'evalar', name: 'Эвалар', categoryCode: 'PHARMACY', aliases: ['evalar'] },

  // Электроника
  { id: 'dns', name: 'DNS', categoryCode: 'ELECTRONICS', aliases: ['днс', 'dns-shop'] },
  { id: 'mvideo', name: 'М.Видео', categoryCode: 'ELECTRONICS', aliases: ['мвидео', 'mvideo'] },
  { id: 'eldorado', name: 'Эльдорадо', categoryCode: 'ELECTRONICS', aliases: ['eldorado'] },
  { id: 'citilink', name: 'Ситилинк', categoryCode: 'ELECTRONICS', aliases: ['citilink'] },
  { id: 'restore', name: 're:Store', categoryCode: 'ELECTRONICS', aliases: ['рестор', 'restore', 'apple'] },
  { id: 'technopark', name: 'Технопарк', categoryCode: 'ELECTRONICS', aliases: ['technopark'] },
  { id: 'mts-shop', name: 'МТС (салон связи)', categoryCode: 'ELECTRONICS', aliases: ['мтс магазин'] },
  { id: 'beeline-shop', name: 'Билайн (салон)', categoryCode: 'ELECTRONICS', aliases: ['beeline'] },
  { id: 'megafon-shop', name: 'МегаФон (салон)', categoryCode: 'ELECTRONICS', aliases: ['megafon'] },

  // Одежда и обувь
  { id: 'sportmaster', name: 'Спортмастер', categoryCode: 'CLOTHING', aliases: ['sportmaster'] },
  { id: 'ostin', name: 'O’STIN', categoryCode: 'CLOTHING', aliases: ['остин', 'ostin'] },
  { id: 'gloria-jeans', name: 'Gloria Jeans', categoryCode: 'CLOTHING', aliases: ['глория джинс', 'gj'] },
  { id: 'befree', name: 'Befree', categoryCode: 'CLOTHING', aliases: ['бифри'] },
  { id: 'zarina', name: 'Zarina', categoryCode: 'CLOTHING', aliases: ['зарина'] },
  { id: 'lime', name: 'LIMÉ', categoryCode: 'CLOTHING', aliases: ['лайм', 'lime'] },
  { id: 'henderson', name: 'HENDERSON', categoryCode: 'CLOTHING', aliases: ['хендерсон'] },
  { id: 'kari', name: 'Kari', categoryCode: 'CLOTHING', aliases: ['кари', 'обувь'] },
  { id: 'rendez-vous', name: 'Rendez-Vous', categoryCode: 'CLOTHING', aliases: ['рандеву', 'обувь'] },
  { id: 'ekonika', name: 'Эконика', categoryCode: 'CLOTHING', aliases: ['ekonika'] },
  { id: 'maag', name: 'MAAG', categoryCode: 'CLOTHING', aliases: ['мааг', 'zara'] },
  { id: 'sela', name: 'SELA', categoryCode: 'CLOTHING', aliases: ['села'] },
  { id: 'tvoe', name: 'ТВОЕ', categoryCode: 'CLOTHING', aliases: ['tvoe'] },

  // Такси и транспорт
  { id: 'yandex-go', name: 'Яндекс Go (Такси)', categoryCode: 'TAXI', aliases: ['такси', 'яндекс такси', 'uber', 'убер'] },
  { id: 'citymobil', name: 'Ситимобил', categoryCode: 'TAXI', aliases: ['citymobil', 'такси'] },
  { id: 'maxim', name: 'Такси Максим', categoryCode: 'TAXI', aliases: ['maxim'] },
  { id: 'delimobil', name: 'Делимобиль', categoryCode: 'TAXI', aliases: ['каршеринг', 'delimobil'] },
  { id: 'yandex-drive', name: 'Яндекс Драйв', categoryCode: 'TAXI', aliases: ['драйв', 'каршеринг'] },
  { id: 'citydrive', name: 'Ситидрайв', categoryCode: 'TAXI', aliases: ['каршеринг', 'citydrive'] },
  { id: 'belkacar', name: 'BelkaCar', categoryCode: 'TAXI', aliases: ['белка', 'каршеринг'] },
  { id: 'mosmetro', name: 'Метро / Тройка / Подорожник', categoryCode: 'TAXI', aliases: ['тройка', 'метро', 'подорожник', 'общественный транспорт'] },
  { id: 'whoosh', name: 'Whoosh / МТС Юрент', categoryCode: 'TAXI', aliases: ['самокаты', 'вуш', 'юрент', 'urent'] },
  { id: 'aeroexpress', name: 'Аэроэкспресс', categoryCode: 'TAXI', aliases: ['aeroexpress'] },

  // Путешествия
  { id: 'rzd', name: 'РЖД', categoryCode: 'TRAVEL', aliases: ['поезда', 'ж/д билеты', 'rzd'] },
  { id: 'aeroflot', name: 'Аэрофлот', categoryCode: 'TRAVEL', aliases: ['авиабилеты', 'aeroflot'] },
  { id: 's7', name: 'S7 Airlines', categoryCode: 'TRAVEL', aliases: ['с7', 'сибирь', 'авиабилеты'] },
  { id: 'pobeda', name: 'Победа', categoryCode: 'TRAVEL', aliases: ['pobeda', 'авиабилеты'] },
  { id: 'ural-airlines', name: 'Уральские авиалинии', categoryCode: 'TRAVEL', aliases: ['авиабилеты'] },
  { id: 'aviasales', name: 'Авиасейлс', categoryCode: 'TRAVEL', aliases: ['aviasales', 'авиабилеты'] },
  { id: 'tutu', name: 'Туту.ру', categoryCode: 'TRAVEL', aliases: ['tutu', 'билеты'] },
  { id: 'ostrovok', name: 'Островок (Ostrovok.ru)', categoryCode: 'TRAVEL', aliases: ['отели', 'ostrovok'] },
  { id: 'yandex-travel', name: 'Яндекс Путешествия', categoryCode: 'TRAVEL', aliases: ['отели', 'билеты'] },
  { id: 'sutochno', name: 'Суточно.ру', categoryCode: 'TRAVEL', aliases: ['жилье', 'квартиры'] },

  // Все покупки (товары для дома, косметика, зоомагазины, прочее)
  { id: 'lemanapro', name: 'Лемана ПРО (Леруа Мерлен)', categoryCode: 'ALL_PURCHASES', aliases: ['леруа', 'leroy merlin', 'ремонт', 'стройматериалы'] },
  { id: 'petrovich', name: 'Петрович', categoryCode: 'ALL_PURCHASES', aliases: ['стройка', 'ремонт'] },
  { id: 'obi', name: 'OBI', categoryCode: 'ALL_PURCHASES', aliases: ['оби'] },
  { id: 'hoff', name: 'Hoff', categoryCode: 'ALL_PURCHASES', aliases: ['хофф', 'мебель'] },
  { id: 'gold-apple', name: 'Золотое Яблоко', categoryCode: 'ALL_PURCHASES', aliases: ['зя', 'gold apple', 'косметика'] },
  { id: 'letoile', name: 'Лэтуаль', categoryCode: 'ALL_PURCHASES', aliases: ['лэтуаль', 'косметика'] },
  { id: 'rive-gauche', name: 'Рив Гош', categoryCode: 'ALL_PURCHASES', aliases: ['rive gauche', 'косметика'] },
  { id: 'podruzhka', name: 'Подружка', categoryCode: 'ALL_PURCHASES', aliases: ['косметика'] },
  { id: 'fix-price', name: 'Fix Price', categoryCode: 'ALL_PURCHASES', aliases: ['фикс прайс'] },
  { id: 'detsky-mir', name: 'Детский мир', categoryCode: 'ALL_PURCHASES', aliases: ['детмир'] },
  { id: 'chitai-gorod', name: 'Читай-город', categoryCode: 'ALL_PURCHASES', aliases: ['книги'] },
  { id: '4lapy', name: 'Четыре Лапы', categoryCode: 'ALL_PURCHASES', aliases: ['зоомагазин', '4 лапы'] },
  { id: 'petshop', name: 'Petshop', categoryCode: 'ALL_PURCHASES', aliases: ['зоомагазин', 'петшоп'] },
];

export function normalizeSearchText(value: string): string {
  return value.trim().toLowerCase().replace(/ё/g, 'е');
}
