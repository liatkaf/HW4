# אימות הנתונים — nobel.xlsx

הקובץ `kg-b/nobel.xlsx` הופק ב־9 בדצמבר 2026 באמצעות `kg-b/build_nobel.py`, ונבדק מחדש באמצעות `kg-b/validate_nobel.py`. פלט הבדיקה המלא נשמר ב־[`evidence/data_validation_output.txt`](evidence/data_validation_output.txt), וכל הבדיקות עברו.

```powershell
uv run --with pandas --with lxml --with openpyxl --with requests python kg-b/build_nobel.py
uv run --with lxml --with openpyxl --with requests python kg-b/validate_nobel.py <path-to-countries.xlsx>
```

## מקורות ושחזור

| דף | גרסה (oldid) | תאריך הגרסה | שימוש |
|---|---|---|---|
| [List of Nobel laureates by country](https://en.wikipedia.org/w/index.php?title=List_of_Nobel_laureates_by_country&oldid=1387815793) | 1387815793 | 2026-11-25 | ByCountry, ושיוך המדינות בגיליון Laureates |
| [List of Nobel laureates](https://en.wikipedia.org/w/index.php?title=List_of_Nobel_laureates&oldid=1388750816) | 1388750816 | 2026-11-29 | שם, שנה וקטגוריה ב־Laureates, וגם ByCategory |

הסקריפט שולח `User-Agent` מזהה ומוריד את ה־HTML של הגרסאות הקבועות דרך `rest.php/v1/revision/<id>/html`. לכן הרצה חוזרת מפיקה את אותם ערכים. הדגל `--latest` מוריד את הגרסה העדכנית ויוצר תמונת מצב חדשה. כדי להתאים בין שמות הזוכים בשני הדפים, הסקריפט מפענח הפניות (redirects) של כותרות ערכים דרך Wikipedia API. לא נעשה שימוש במקורות נוספים.

## מבנה ותוצאות

| גיליון | טבלה | עמודות | שורות נתונים | תקופה |
|---|---|---|---:|---|
| ByCountry | tblByCountry | Country, Laureates | 83 | 1901 עד העדכון האחרון של טבלת Summary |
| Laureates | tblLaureates | Name, Year, Category, Country | 377 | 2000–2026, כל השנים קיימות |
| ByCategory | tblByCategory | Category, Count | 6 | 1901–2026 |
| Sources | tblSources | Sheet, URL, Retrieved | 8 | — |

הבדיקה אישרה ארבעה גיליונות בסדר הנדרש, שמות עמודות מדויקים, ארבע טבלאות Excel בשמות הנדרשים שמכסות את כל הנתונים, שנים וספירות מטיפוס מספר שלם, ונוכחות של Israel ו־United States ב־ByCountry. כל 83 שורות ByCountry הושוו מחדש לטבלת המקור ונמצאו זהות לה. עדיין לא נערכה בדיקה חזותית של הקובץ ב־Excel.

## שיטת הספירה

- **ByCountry** — המספר הראשון בתא של טבלת Summary הוא מספר הזוכים. מספר הפרסים שבסוגריים לא נשמר, למשל ‎`426 (429)`‎ ל־United States. הדף מדרג זוכים לפי המדינות שמציין אתר הפרס, וזוכה יכול להופיע תחת כמה מדינות. לכן אין לסכם את העמודה. ב־Taiwan המקור מציג טווח ‎`1–6`‎, ולכן התא נשאר ריק. הספירה כוללת את כל השנים ולא הוגבלה ל־2000 ואילך. הדף מסומן כטעון עדכון (October 2026), ולכן ייתכן שלא כל זוכי 2026 נכללו בספירה.
- **Laureates** — השם, השנה והקטגוריה נלקחו מהטבלה הראשית, והמדינה נלקחה מרשימות המדינות. כל צירוף של זוכה ומדינה מקבל שורה משלו. 330 זכיות בשנים 2000–2026 יצרו 377 שורות, ול־44 זכיות יש יותר ממדינה אחת. לדוגמה, ל־Omar M. Yaghi (2025) יש שורות עבור Jordan, Saudi Arabia ו־United States.
- **הבחנה בין סוגי שיוך** — המקור מסמן בכוכבית (`*`) רישום שבו המדינה היא רק ארץ הלידה. 46 רישומים כאלה מהשנים 2000 ואילך לא נכללו ב־Laureates, כי העמודה Country מייצגת שיוך לפי הדף ולא מקום לידה. הדף אינו מבחין בין אזרחות לבין שיוך מוסדי, ולכן גם הקובץ אינו מבחין ביניהם. ב־10 זכיות העמודה Country ריקה כי אין להן רישום שאינו לידה בלבד. שמונה מהן שייכות לארגונים בינלאומיים (למשל United Nations, IPCC, European Union, World Food Programme), ושתיים לאנשים: Andre Geim (2010), שהמקור מציין אצלו רק את ארץ הלידה Russia/USSR, ו־Navi Pillay (2026), שהמקור מציין אצלה ארצות לידה בלבד.
- **ByCategory** — נספרו זכיות של זוכים בטבלה הראשית, כולל ארגונים. זוכה כפול באותה קטגוריה נספר פעמיים. הספירה אינה נגזרת משורות Laureates, ולכן שורות כפולות עקב ריבוי מדינות אינן מנפחות אותה. סך כל הזכיות הוא 1,036. התוצאות: Physics ‏235, Chemistry ‏207, Physiology or Medicine ‏241, Literature ‏127, Peace ‏160, Economic Sciences ‏101. התאים `None` ו־`Cancelled due to World War II` אינם זכיות ולא נספרו.

## השוואה מספרית למקור

| ערך | שורת המקור | בקובץ |
|---|---|---:|
| ByCountry Israel | `Israel` · `14` | 14 |
| ByCountry United States | `United States` · `426 (429)[Note 1]` | 426 |
| ByCountry Germany | `Germany` · `116` | 116 |
| Laureates (Israel) | `Arieh Warshel, Chemistry, 2013` | Arieh Warshel · 2013 · Chemistry · Israel |

## התאמת שמות מול countries.xlsx

הייחוס הוא `tblInfo[Country]` בקובץ `kg-a/countries.xlsx` מה־commit ‏`9c202e8e9ec326cd5e002b91e2e8af06778f419c`. נעשה שימוש בעותק לקריאה בלבד מחוץ למאגר. ה־SHA-256 של העותק הוא `617ce14ab2a6714a7b947a50df25ec2da2125070547306b86b21cefbb6f57f15`, והוא נמדד שוב בסוף הבדיקה ולא השתנה. הקובץ לא נכלל בתרומה זו.

כינויים חד־משמעיים מופו לשם הייחוס (ראו `COUNTRY_ALIAS`): `Czechia` ← `Czech Republic`, ‏`East Timor` ← `Timor-Leste`, ‏`Myanmar (Burma)` ← `Myanmar`, ‏`Congo, Democratic Republic` ← `Democratic Republic of the Congo`, ‏`China, People's Republic of` ← `China`. רווח עודף ב־`Sweden ` הוסר. שתי תוויות של אותה ישות במקור, `Russia/ USSR` ו־`Russia and Soviet Union`, אוחדו ל־`Russia/USSR` בלי לשייך אותן ל־Russia.

| שם ללא התאמה מדויקת | נמצא ב־ | סיווג |
|---|---|---|
| Russia/USSR | ByCountry, Laureates | מדינה היסטורית: המקור מאחד את האימפריה הרוסית, ברית המועצות ורוסיה |
| Yugoslavia | ByCountry | מדינה היסטורית |
| Tibet | ByCountry | טריטוריה נפרדת שאין לה רשומה ב־tblInfo |
| China, Republic of | Laureates | שיוך דו־משמעי: הרפובליקה הסינית לפני 1949 או Taiwan. ב־ByCountry מופיע במקומו Taiwan עם טווח |

לא נמצאו פערי שמות נוספים או פערי מקור שלא הוכרעו. ישויות היסטוריות לא שויכו למדינות עכשוויות.

## מגבלות

- הנתונים משקפים את Wikipedia ולא את מסד הנתונים הרשמי של Nobel. אחד הדפים מסומן כטעון ציטוטים, ניקוי ועדכון.
- ייתכן ש־ByCountry לא כולל את כל זוכי 2026, בעוד שגיליון Laureates כן כולל אותם. לכן ספירת ByCountry אינה זהה למספר השורות של מדינה ב־Laureates, וההבדל נובע גם מהתקופה ומהחרגת רישומי לידה בלבד.
- שלושה רישומים מלפני 2000 (Pregl, Prelog, Ružička) לא פוענחו לשנה ולקטגוריה. הם אינם משפיעים על אף גיליון, כי ByCountry נלקח מטבלת Summary.
- שיטת הספירה הסופית לשאלת המחקר המשולבת עדיין לא נקבעה, והיא באחריות השלב המשותף.
