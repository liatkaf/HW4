# פרוטוקול JSON בין הסייענים

גרסה `1.0`. בקשה ותשובה הן אובייקטי JSON ב־UTF-8. בתהליך one-shot, הקלט הוא בקשה יחידה ב־stdin עד EOF, והפלט הוא תשובה אחת ב־stdout. אין תלות ב־API תקשורת קנייני. `protocol.py` מממש בדיקת schema סמנטית בשני הכיוונים. מזהה בקשה חייב לכלול 1–80 תווים מתוך אותיות ASCII, ספרות, נקודה, קו תחתי ומקף ולהתחיל באות או בספרה.

| מפתח בקשה | משמעות |
|---|---|
| `protocol_version` | המחרוזת `1.0` |
| `request_id` | מזהה שנקבע על ידי הפונה ומשמש להתאמת התשובה |
| `operation` | `lookup` כברירת מחדל או `ping` |
| `country` / `countries` | שם אחד או מערך של 1–20 שמות שונים. שמות יכולים להכיל אותיות וסימני פיסוק שמיים מצומצמים, ללא רכיבי נתיב |
| `fields` | מערך ייחודי של 1–20 מזהי שדה כגון `population`, ‏`population_reference_date`, ‏`area_km2`, ‏`continent` ו־`capital` |

דוגמה לבקשת batch:

```json
{"protocol_version":"1.0","request_id":"example-01","operation":"lookup","countries":["Canada","Vatican City"],"fields":["area_km2"]}
```

PING מכיל רק `protocol_version`, ‏`request_id` ו־`operation` בערך `ping`. התשובה מחזירה אותו מזהה עם `operation: "pong"` ו־`status: "ok"`. PING מקומי בודק את העטיפה ואת הפרוטוקול.

תשובה כוללת `protocol_version`, ‏`request_id`, ‏`agent_id` בערך `country-expert-a`, ‏`operation`, ‏`requested_country`, ‏`canonical_country`, ‏`entity_scope`, ‏`status`, ‏`facts`, ‏`provenance`, ‏`warnings` ו־`candidates`. `facts` מכיל רשומה לכל שדה שהתבקש עם המפתחות `value`, ‏`unit`, ‏`reference_date` ו־`source`. אוכלוסייה היא מספר שלם ביחידות `people`, שטח הוא מספר בקמ״ר, ותאריכים ונתונים טקסטואליים נשמרים כפי שהם בגרף. `source` כולל `graph`, ‏`workbook`, ‏`sheet`, ‏`row`, ‏`source_url`, ‏`source_row` ו־`retrieved`. ‏`row` מצביע לשורת הנתון בקובץ, ו־`source_row` לשורה בגיליון Sources. הרשימה `provenance` מאגדת את האסמכתאות הייחודיות. אסמכתת המקור החיצוני היא ברמת הגיליון. כשהנתון חסר, הערך, התאריך והמקור הם `null`.

| סטטוס | משמעות |
|---|---|
| `ok` | כל השדות נמצאו או שהתקבלה בקשת PING תקינה |
| `partial` | שדה חסר או אינו נתמך, או שתוצאות ה־batch מעורבות |
| `not_found` | אין שם קנוני או כינוי מאושר מתאים |
| `ambiguous` | יש כמה מועמדים אפשריים. `candidates` מכיל שמות קנוניים. הערכים נשארים ריקים |
| `invalid_request` | מבנה הבקשה, הגרסה, המזהה, מפתח או סוג נתון אינם תקינים |
| `error` | Graphify, סשן Codex, תקינות התשובה או ביצוע הפעולה נכשלו |

בתשובת batch, `results` שומר על סדר השמות המקורי. כל רשומת ילד מחזירה את מזהה הבקשה המשותף ואת שם הישות שקיבלה. במעטפת העליונה שדות הישות הם `null`, ‏`facts` ריק והסטטוס מחושב מהילדים. אם כל הסטטוסים זהים, המעטפת מחזירה את הסטטוס המשותף, מלבד batch שכולו עמום שמסומן `partial` ומחזיק מועמדים בילדים. שגיאת תשתית יכולה להגיע במעטפת בלבד. לשגיאת JSON ללא מזהה שאפשר לחלץ, `request_id` הוא `null`. לא משתמשים באפס לציון חוסר נתון.

`entity_scope` יכול לקבל `country`, ‏`territory`, ‏`historical`, ‏`overlapping`, ‏`geographic` או `unknown`. הסיווג `unknown` כולל אזהרה ויכול להופיע לצד עובדות זמינות. כשאין ישות קנונית, השדה הוא `null`. התאמה בין סיווגים בשני המאגרים טעונה בדיקת אינטגרציה.
