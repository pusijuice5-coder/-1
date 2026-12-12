# Видеосцены презентации «Стресс-менеджмент»

Три сцены от первого лица сделаны в Higgsfield: модель по умолчанию (`seedance_2_5`), 8 секунд, 16:9, 720p, со звуком,
по одной попытке на сцену, 56 кредитов каждая. Люди смоделированы, названия банка в запросах нет.
Файлы лежат в `media/`: `scenaN.mp4` и кадр-обложка `scenaN_poster.jpg`; сборщик `build_deck.py` ставит их на слайды 9, 27 и 38.

Что проверено. Кадры — по два на секунду, глазами. Реплики — автоматической расшифровкой сервиса (разбор видео в Higgsfield):
текст совпал дословно во всех трёх сценах. Человек на слух сцены не проверял.

| № | Слайд | Реплика | Когда звучит | Заметки |
|---|---|---|---|---|
| 1 | 9 | «Я стою уже сорок минут!» | 2,0–3,5 с | Расшифровка отметила региональный акцент |
| 2 | 27 | «Вы тут все некомпетентны!» | 1,0–3,0 с | На рамке монитора проступила марка производителя — закрашена покадрово, `cover_mark.py` |
| 3 | 38 | «Я всё записываю. Будет жалоба в Центральный банк!» | 2,0–5,5 с | Расшифровка упомянула слабый фоновый тон; по спектру в паузах — ровный шум зала, около −41 дБ |

## Сцена 1 — мягкая: клиент у окна

```
First-person point-of-view shot from behind a bank service counter, as seen through the eyes of the teller. A Central Asian man in his fifties with short grey hair, wearing a dark jacket over a light shirt, stands close to the counter in a bright modern bank branch. For the first two seconds he stands silent, visibly irritated: brows drawn together, jaw tight, breathing fast, tapping a small blank paper queue ticket on the counter. Then he lifts the ticket, looks straight into the camera and says loudly in Russian, with clear natural articulation: «Я стою уже сорок минут!» After the line he stays silent, glaring at the camera and breathing heavily for the remaining seconds. Behind him, softly blurred, several people wait in line. Static eye-level camera, natural daylight from large windows, realistic documentary look, shallow depth of field. Audio: only his voice and quiet room ambience, no music. No logos, no readable signs, no on-screen text, no subtitles.
```

## Сцена 2 — средняя: звонок

```
First-person point-of-view shot of a call-centre workplace, as seen through the eyes of an operator sitting at a desk. In frame: a computer monitor showing an abstract customer-card interface with soft blurred unreadable blocks, a keyboard, the operator's two hands resting on it, and the tip of a headset microphone boom at the lower edge of the frame. No other person is in the picture. For the first two seconds only quiet open-office ambience is heard and the hands type calmly. Then an angry middle-aged male voice comes through the headset, slightly compressed like a phone line, and says loudly in Russian, with clear natural articulation: «Вы тут все некомпетентны!» The operator's hands freeze above the keyboard. After the line the voice is silent: only faint line noise and office ambience until the end. Almost static camera with a very slight natural head movement, soft neutral office light, realistic documentary look, shallow depth of field. Audio: the phone voice and quiet ambience only, no music. No logos, no readable text on the screen, no on-screen captions, no subtitles.
```

После генерации: `ffmpeg -i raw.mp4 fr/%04d.png`, затем `python3 -I cover_mark.py fr fo`, затем
`ffmpeg -framerate 24 -i fo/%04d.png -i raw.mp4 -map 0:v -map 1:a -c:v libx264 -pix_fmt yuv420p -crf 16 -c:a copy scena2.mp4`.
Координаты в `cover_mark.py` подобраны под этот ролик; после пересъёмки их нужно подобрать заново — или добавить в запрос
«a plain monitor with no brand mark on its frame».

## Сцена 3 — жёсткая: клиент снимает на телефон

```
First-person point-of-view shot from behind a bank service counter, as seen through the eyes of the teller. A Central Asian woman in her forties with dark hair tied back, wearing a beige coat, stands at the counter in a bright modern bank branch. For the first two seconds she silently raises a smartphone in one hand and points its camera straight at the viewer, filming. Her face is tense and cold; her voice is firm and pressing, without shouting. Then she says in Russian, with clear natural articulation: «Я всё записываю. Будет жалоба в Центральный банк!» After the line she keeps the phone steady on the viewer and stares in silence for the remaining seconds. Behind her, softly blurred, a waiting area with a few people. Static eye-level camera, natural daylight from large windows, realistic documentary look, shallow depth of field. Audio: only her voice and quiet room ambience, no music. No logos, no readable signs, no on-screen text, no subtitles.
```
