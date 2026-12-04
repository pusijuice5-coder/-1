"""Google Pay course test for iSpring QuizMaker (Excel import), Russian and Uzbek (Latin script).

Format of the iSpring template: one row per question, the correct answer is marked with a leading «*».
Answer options are written to similar lengths on purpose, so the correct one cannot be guessed
as "the longest"; distractors are typical mistakes from the course, not jokes.

Usage: python3 build_test.py  ->  GooglePay/GooglePay_test.xlsx and GooglePay/GooglePay_test_UZ.xlsx
"""
import os
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.abspath(os.path.join(HERE, "..", "..", "GooglePay"))
HEADER = ["Question Type", "Question Text", "Image", "Video", "Audio"] + [f"Answer {i}" for i in range(1, 11)] + \
         ["Correct Feedback", "Incorrect Feedback", "Points"]
WIDTHS = {"A": 14, "B": 46, "C": 8, "D": 8, "E": 8, "F": 34, "G": 34, "H": 34, "I": 34, "P": 40, "Q": 40, "R": 8}

# (question, [answers, correct one starts with *], explanation shown after the answer)
RU = [
    ("Клиент: «Хочу платить телефоном, а моя Humo не добавляется в Google Pay». Что делать?",
     ["Переустановить Кошелёк и добавить Humo заново — обычно это помогает",
      "*Показать оплату по NFC в Ipak Yuli Mobile: Google Pay Humo пока не принимает",
      "Объяснить, что Humo телефоном не платит, и предложить расплачиваться пластиком",
      "Добавить Humo вручную через «Новая кредитная или дебетовая карта»"],
     "Google Pay пока не принимает Humo, но Humo платит телефоном через Ipak Yuli Mobile: «Платежи» → «Оплата NFC»."),
    ("У клиента новый Huawei, Кошелёк не скачивается. Что делать?",
     ["Скачать Кошелёк с сайта или из другого магазина приложений",
      "Добавить карту из Ipak Yuli Mobile — тогда Кошелёк вообще не понадобится",
      "Включить NFC и перезагрузить телефон, затем скачать Кошелёк снова",
      "*Проверить, есть ли Google Play; нет — Google Pay здесь не заработает"],
     "Без сервисов Google Кошелёк не установить — и Google Pay не подключить."),
    ("Клиентка: «Подношу телефон к терминалу — ничего не происходит». С чего начать?",
     ["*С телефона: разблокирован ли, включён ли NFC, Кошелёк ли по умолчанию",
      "С карты: проверить баланс, лимиты и статус карты по процедуре банка",
      "Перевыпустить карту и сразу же заново добавить её в Кошелёк на телефоне",
      "Удалить карту из Кошелька и предложить клиентке платить пластиком"],
     "Терминал молчит — дело в телефоне."),
    ("Клиент: «Терминал написал „Отказ“». Что делать?",
     ["Проверить телефон: разблокирован ли он, включён ли NFC и Кошелёк",
      "Удалить карту из Кошелька, добавить её заново и повторить оплату",
      "*Проверить карту, как при отказе по пластику: баланс, лимиты, статус",
      "Посоветовать другой телефон: этот, видимо, не поддерживает такую оплату"],
     "Терминал отказал — дело в карте."),
    ("Клиент: «В чеке не те последние цифры карты. Это мошенники?»",
     ["Срочно заблокировать карту и сразу оформить перевыпуск пластиковой карты",
      "*Объяснить: у карты в телефоне свой виртуальный номер — так и должно быть",
      "Удалить карту из Кошелька, чтобы подобные операции больше не проходили",
      "Сказать, что это сбой терминала, и попросить клиента не волноваться"],
     "У карты в телефоне свой виртуальный номер — последние цифры в чеке не совпадают с пластиком."),
    ("Клиентка потеряла телефон, в котором была карта в Google Pay. Что подсказать?",
     ["Ничего не делать: без пластика карта в телефоне всё равно не работает",
      "Срочно перевыпустить пластиковую карту, иначе с неё могут списать деньги",
      "Подождать: без пароля и отпечатка телефон всё равно никто не разблокирует",
      "*Через Find Hub заблокировать телефон или стереть данные; пластик работает"],
     "Find Hub (раньше «Найти устройство») блокирует телефон или стирает данные вместе с картами. Пластик при этом работает."),
]

UZ = [
    ("Mijoz: «Telefonda to‘lamoqchiman, lekin Humo kartam Google Pay’ga qo‘shilmayapti». Nima qilasiz?",
     ["Wallet’ni qayta o‘rnatib, Humo’ni yana qo‘shib ko‘rish — odatda yordam beradi",
      "*Ipak Yuli Mobile’da NFC orqali to‘lovni ko‘rsatish: Google Pay Humo’ni hozircha qabul qilmaydi",
      "Humo bilan telefonda umuman to‘lab bo‘lmasligini aytib, plastik karta bilan to‘lashni taklif qilish",
      "Humo’ni «Новая кредитная или дебетовая карта» orqali qo‘lda qo‘shish"],
     "Google Pay hozircha Humo’ni qabul qilmaydi, lekin Humo bilan Ipak Yuli Mobile orqali telefonda to‘lash mumkin: «Платежи» → «Оплата NFC»."),
    ("Mijozda yangi Huawei, Wallet yuklanmayapti. Nima qilasiz?",
     ["Wallet’ni saytdan yoki boshqa ilovalar do‘konidan yuklab olish",
      "Kartani Ipak Yuli Mobile orqali qo‘shish — shunda Wallet’ning umuman keragi bo‘lmaydi",
      "NFC’ni yoqib, telefonni qayta ishga tushirish va Wallet’ni yana yuklab olish",
      "*Google Play bor-yo‘qligini tekshirish; yo‘q bo‘lsa — bu yerda Google Pay ishlamaydi"],
     "Google xizmatlarisiz Wallet o‘rnatilmaydi — demak, Google Pay ham ulanmaydi."),
    ("Mijoz: «Telefonni terminalga tutaman — hech narsa bo‘lmayapti». Nimadan boshlaysiz?",
     ["*Telefondan: qulfdan chiqarilganmi, NFC yoqilganmi, Wallet asosiy ilovami",
      "Kartadan: balans, limitlar va karta holatini bank tartibida tekshirish",
      "Kartani qayta chiqarib, uni telefondagi Wallet’ga darhol qaytadan qo‘shish",
      "Kartani Wallet’dan o‘chirib, mijozga plastik karta bilan to‘lashni taklif qilish"],
     "Terminal jim — muammo telefonda."),
    ("Mijoz: terminalda «Rad etildi» yozuvi chiqdi. Nima qilasiz?",
     ["Telefonni tekshirish: qulfdan chiqarilganmi, NFC va Wallet yoqilganmi",
      "Kartani Wallet’dan o‘chirib, qaytadan qo‘shish va to‘lovni takrorlash",
      "*Kartani plastik karta rad etilgandagidek tekshirish: balans, limitlar, holati",
      "Boshqa telefon tavsiya qilish: bunisi, ehtimol, to‘lovni qo‘llab-quvvatlamaydi"],
     "Terminal rad etdi — muammo kartada."),
    ("Mijoz: «Chekdagi karta raqamining oxirgi raqamlari boshqa. Bu firibgarlarmi?»",
     ["Kartani zudlik bilan bloklash va plastik kartani qayta chiqarishni rasmiylashtirish",
      "*Tushuntirish: telefondagi kartaning o‘z virtual raqami bor — shunday bo‘lishi kerak",
      "Shunday operatsiyalar boshqa o‘tmasligi uchun kartani Wallet’dan o‘chirish",
      "Bu terminalning nosozligi ekanini aytib, mijozni xotirjam qilish"],
     "Telefondagi kartaning o‘z virtual raqami bor — chekdagi oxirgi raqamlar plastik bilan mos kelmaydi."),
    ("Mijoz Google Pay’dagi kartasi bor telefonini yo‘qotdi. Nima maslahat berasiz?",
     ["Hech narsa qilmaslik: plastiksiz telefondagi karta baribir ishlamaydi",
      "Plastik kartani zudlik bilan qayta chiqarish, aks holda undan pul yechilishi mumkin",
      "Kutish: parol va barmoq izisiz telefonni baribir hech kim ocha olmaydi",
      "*Find Hub orqali telefonni bloklash yoki ma’lumotlarni o‘chirish; plastik ishlaydi"],
     "Find Hub telefonni bloklaydi yoki ma’lumotlarni kartalar bilan birga o‘chiradi. Plastik karta esa ishlayveradi."),
]


def build(questions, right, wrong, path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Questions"
    ws.append(HEADER)
    for c in ws[1]:
        c.font = Font(bold=True)
    for q, answers, why in questions:
        assert sum(a.startswith("*") for a in answers) == 1, q
        ws.append(["MC", q, None, None, None] + answers + [None] * (10 - len(answers)) +
                  [f"{right} {why}", f"{wrong} {why}", 10])
    for col, w in WIDTHS.items():
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(path)
    return path


def length_report(questions):
    """The correct answer must not stand out as the longest option."""
    for n, (q, answers, _) in enumerate(questions, 1):
        lens = [len(a.lstrip("*")) for a in answers]
        k = next(i for i, a in enumerate(answers) if a.startswith("*"))
        others = lens[:k] + lens[k + 1:]
        yield n, k + 1, lens, lens[k] > max(others)


if __name__ == "__main__":
    for qs, r, w, name in ((RU, "Верно.", "Неверно.", "GooglePay_test.xlsx"),
                           (UZ, "To‘g‘ri.", "Noto‘g‘ri.", "GooglePay_test_UZ.xlsx")):
        print(build(qs, r, w, os.path.join(OUT_DIR, name)))
        for n, pos, lens, longest in length_report(qs):
            print(f"  Q{n}: correct #{pos}, lengths {lens}{'  <- correct is the longest' if longest else ''}")
