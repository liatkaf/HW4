<!-- Proposed review comment for https://github.com/liatkaf/HW4/pull/1. NOT yet published: greenlivnat has no write access to the repository and no authenticated GitHub CLI or browser session was available. -->

סקירה של Livnat (באמצעות Claude Code) ל־KG-A ולנתוני המדינות, מנקודת המבט של שאלת המחקר המשולבת. הבדיקה בוצעה בקריאה בלבד על `countries.xlsx` מה־commit ‏`9c202e8` (SHA-256 ‏`617ce14a…6f57f15`) ועל `kg-a/graphify-out/graph.json` מה־commit ‏`f3a3b14`.

**ממצאים**
1. **כיסוי ההתאמה טוב.** 80 מתוך 83 שמות המדינות ב־`nobel.xlsx` (ByCountry) מופיעים בדיוק כשורה בגיליון Population. שלושת החסרים הם `Russia/USSR` ו־`Yugoslavia`, שהן מדינות היסטוריות, ו־`Tibet`. לא ניתן לחשב עבורם שיעור למיליון בלי החלטה מתועדת, כי המקור מאחד את רוסיה וברית המועצות תחת 30 זוכים.
2. **תאריכי הייחוס של האוכלוסייה אינם אחידים.** לדוגמה: Saint Lucia — 1 Jul 2023, ‏United States — 1 Jul 2025, ‏Israel — 31 Oct 2026. בדירוג המשולב כדאי להציג את התאריך לצד כל שיעור, או להגדיר סף לשנת הייחוס.
3. **ישויות קטנות ישפיעו מאוד על הדירוג למיליון.** ל־`Faroe Islands` ‏(55,616), ‏`Saint Lucia` ו־`Iceland` יש שורות אוכלוסייה נפרדות, ו־Faroe Islands נפרדת גם מ־Denmark בשני המקורות. ההפרדה עקבית, אבל צריך להחליט אם טריטוריות נכללות בדירוג "מדינות".
4. **Taiwan, China ו־Hong Kong.** בקובץ שלך לשלושתן יש אוכלוסייה. במקור הנובל של Taiwan מופיע טווח (`1–6`), ולכן הערך נשאר ריק. מומלץ לתעד ש־Taiwan לא תיכלל בדירוג.
5. **אפשר לשחזר את הנתונים טוב יותר.** בגיליון Sources מופיעות כתובות של הדפים העדכניים, בלי `oldid`. הצעה: לשמור מזהה גרסה לכל דף, כמו שעשיתי ב־`nobel.xlsx`. כרגע אפשר לשחזר רק מתוך ה־commit.
6. **אחזור מ־KG-A עובד.** `graphify query "Canada total area"` החזיר `Canada — total area: 9984670 km²` (‏Area!49) ו־`Canada — population: 41798407 people (1 Jul 2026)` (‏Population!39), עם הפניה לשורה.

**מסקנה:** KG-A מתאים לשאלה המשולבת בתנאי שיתקבלו שלוש החלטות לפני החישוב: טיפול בישויות ההיסטוריות, הכללה או החרגה של טריטוריות, ושנת ייחוס לאוכלוסייה. לא מצאתי שגיאות בערכים שבדקתי. לא ביצעתי merge.
