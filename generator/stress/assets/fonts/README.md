Inter-Regular.ttf и Inter-Bold.ttf — шрифт Inter (лицензия OFL, файл OFL.txt) с контурами TrueType.
Получены из файлов Inter-Regular.otf и Inter-Bold.otf папки `Stress_menedzhment/komplekt/shrift_Inter`
пересчётом кубических кривых в квадратичные (fontTools, погрешность до 1 единицы на 2048).
Нужны только сборщику карточек: браузер встраивает в PDF шрифт TrueType как шрифт,
а шрифт с контурами CFF — как набор рисунков (Type 3).

Caveat.ttf — рукописный шрифт Caveat (лицензия OFL, файл OFL_Caveat.txt), вариативный файл из репозитория
Google Fonts. Нужен только сборщику презентации в теме `bank`: `handwrite.py` рисует им короткие пометки
и кладёт их на слайд картинкой, поэтому на компьютер показа этот шрифт ставить не надо.
