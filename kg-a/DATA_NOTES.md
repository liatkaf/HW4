# תיעוד הנתונים — countries.xlsx

הקובץ הופק ב־9 בדצמבר 2026. ארבעת העמודים אוחזרו בפועל באותו יום (UTC) באמצעות `requests` עם `User-Agent` מזהה.

| גיליון | טבלת Excel | עמודות | שורות נתונים |
|---|---|---|---:|
| Population | tblPopulation | Country, Population, Date | 239 |
| Area | tblArea | Country, Area_km2 | 275 |
| Info | tblInfo | Country, Continent, Capital | 296 |
| Sources | tblSources | Sheet, URL, Retrieved | 4 |

## מקורות ואימות

- [List of countries and dependencies by population](https://en.wikipedia.org/wiki/List_of_countries_and_dependencies_by_population#List) מספק ספירה ואת תאריך הייחוס המוצג בשורה. לתאריכים יש תקופות ייחוס שונות.
- [List of countries and dependencies by area](https://en.wikipedia.org/wiki/List_of_countries_and_dependencies_by_area#Countries_and_dependencies_by_area) מספק את עמודת השטח הכולל בקמ״ר. ערך השטח במייל רבוע הושמט.
- [List of sovereign states and dependent territories by continent](https://en.wikipedia.org/wiki/List_of_sovereign_states_and_dependent_territories_by_continent) מספק שיוך ליבשות לפי כותרת המקטע.
- [List of national capitals](https://en.wikipedia.org/wiki/List_of_national_capitals#List) מספק בירות ושיוכי יבשת נוספים. תפקידי בירות כפי שפורסמו נשמרו, ורשומה שסומנה במפורש כבירה לשעבר הושמטה. כמה שיוכים מוצגים יחד אם המקורות מפרטים אותם.

המחולל פתח מחדש את קובץ ה־Excel באמצעות `openpyxl` והשווה את כל הערכים לטבלאות שחולצו. בדיקה נפרדת מול דפי המקור אישרה את אוכלוסיית India, ‏1,429,404,000 (1 Jul 2026), שטח Canada, ‏9,984,670 קמ״ר, ושטח Vatican City, ‏0.44 קמ״ר. סקירה חזותית ב־Excel טרם בוצעה.

## נרמול והיקף

- שמות כמו `The Gambia` ו־`Gambia, The` מופיעים כ־`Gambia`. שמות אחרים כוללים `Czechia` ← `Czech Republic`, ‏`East Timor` ← `Timor-Leste` ו־`Falklands` ← `Falkland Islands`. מיפוי הכינויים נמצא בסקריפט.
- סיומות שיוך כגון `(UK)` ו־`(France)` הוסרו מהשם כאשר הן מתארות את הישות הרשומה. טריטוריות נשארו רשומות נפרדות. `France (metropolitan)` ו־`Norway (mainland)` נשמרו בנפרד מהמדינות המלאות משום שהסיומת משנה את תחום המדידה.
- `Congo` בשורת Brazzaville נפתר באמצעות יעד הקישור ל־`Republic of the Congo`. ‏`Democratic Republic of the Congo` נשמרת בנפרד עם Kinshasa. אין כלל גורף למיפוי השם Congo ממקורות אחרים.
- שורות הסיכום `World` ו־`Earth` הושמטו. היקף המקורות כולל גם טריטוריות, תביעות טריטוריאליות, ישויות חופפות וגופים שאינם מדינות ריבוניות. אין לסכום את השטחים או להסתמך על הרשימה כקביעה מדינית.
- בטבלאות Population ו־Area אין תאים חסרים בשורות שנכללו. ל־36 ישויות יש שטח בלבד מבין שתי הטבלאות, ול־21 ישויות ב־Info אין שורה באף אחת מהן. ב־Info נשארו 20 ערכי יבשת ו־42 ערכי בירה ריקים. ישויות כגון `Svalbard` ו־`Svalbard and Jan Mayen` נשמרו לפי היקף המקור. גם `French Southern Territories` ו־`French Southern and Antarctic Lands` נשמרו ללא חיבור אוטומטי.

## מסירה ל־Livnat

בעת בניית `nobel.xlsx`, יש לקרוא את עמודת `Country` בטבלה `tblInfo` כדי לקבל את שמות הייחוס המדויקים. יש לשמור גם את שם המדינה המקורי מנתוני Nobel. כאשר שם מתייחס למדינה היסטורית, לטריטוריה חופפת או לכינוי דו־משמעי, יש לשמר את הישות ולדווח על המקרה. שיוך למדינה עכשווית דורש בסיס מתועד. עצם ההופעה ב־Info אינה מבטיחה שקיימת אוכלוסייה מתאימה לחישוב.

להפקה מחדש מתוך שורש המאגר ב־PowerShell:

```powershell
uv run --with pandas --with lxml --with openpyxl --with requests python kg-a/build_countries.py
```

Wikipedia מתעדכנת, ולכן לצורך התאמה בין התרומות יש להשתמש בקובץ מה־commit שנבדק. הרצה חדשה יוצרת תמונת מצב חדשה.
