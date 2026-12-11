# אימות Knowledge Graph B

## בנייה וקלט

Graphify ‏0.9.129 הותקן לפי הנחיית המרצה, באמצעות `uv tool install "graphifyy[office]"` ואחריו `graphify install`. ה־skill הותקן ב־Claude Code והופעל בשמו (`graphify`, ארגומנט `.`) מתוך `kg-b/`. השלבים בוצעו לפי `SKILL.md` המותקן: זיהוי הקורפוס, חילוץ סמנטי על ידי subagents, איחוד, בדיקת כיסוי, בנייה, אשכול, בדיקת תקינות, תיוג קהילות, יצוא HTML ושמירת manifest ו־`cost.json`.

הקובץ `.graphifyignore` מגביל את הקורפוס ל־`nobel.xlsx` בלבד. הוא מחריג את הסקריפטים, מסמכי ה־Markdown, `evidence/` ו־`graphify-out/`. Graphify זיהה קובץ אחד בהיקף של כ־5,036 מילים, המיר אותו ל־Markdown (488 שורות) ולא דילג על קבצים רגישים. לא נכללו בקורפוס credentials, תיקיית `.git`, prompts, תרגילים אחרים, `countries.xlsx` או פלטי גרף קודמים.

**חריגה מתועדת מנוסח ה־prompt:** בהרצה הראשונה, עם ה־prompt הסטנדרטי של ה־skill, ה־subagent הפיק 25 צמתים בלבד. הם כללו 4 מדינות ומושגי סיכום, ולא כיסו את שורות הטבלאות. התוצר נפסל לפני הבנייה. בהרצה השנייה הופעלו שלושה subagents במקביל. כל אחד קיבל את ה־prompt של ה־skill כפי שהוא ותוספת ייעודית לקורפוס. התוספת מגדירה שכל שורה היא רשומה, וקובעת מזהים דטרמיניסטיים לצמתי מדינה, ערך ByCountry, זכייה, שנה, קטגוריה, גיליון ומקור. שלושת ה־subagents כתבו את קובצי ה־JSON באמצעות סקריפט Python, שהעתיק את ערכי השורות. כל שאר השלבים בוצעו ב־Graphify עצמו. בדיקת הכיסוי של Graphify אישרה שכל 488 השורות נקראו.

## מבנה

| מדד | ערך |
|---|---:|
| צמתים | 548 |
| קשתות | 1,552 |
| קהילות | 49 (20 מוצגות בדוח, 29 קטנות הושמטו מהתצוגה) |
| רכיבים קשירים · צמתים מבודדים | 1 · 0 |
| בדיקת תקינות (Step 4.5) | אין קשתות תלויות, חסרות, עצמיות או מאוחדות |

| סוג צומת | מספר |
|---|---:|
| זכייה (`award`, שם, קטגוריה ושנה) | 330 |
| מדינה (`country`) | 84 |
| ערך ByCountry | 83 |
| שנה | 27 |
| קטגוריה, ערך ByCategory | 6 + 6 |
| מקור (שורות Sources) | 8 |
| גיליון (`document`) | 4 |

הקשתות כוללות 1,543 קשתות `references` ו־9 קשתות `cites`. כולן `EXTRACTED`, למעט שתיים שהן `INFERRED` עם ביטחון 0.85: הערת שמות המדינות בגיליון Sources אינה מציינת גיליון יחיד, ולכן קושרה גם ל־ByCountry וגם ל־Laureates. הצמתים המחוברים ביותר (God nodes) הם `Sheet: Laureates` ‏(334), ‏`United States` ‏(173), ‏`Sheet: ByCountry` ‏(86) והקטגוריות Physics ‏(73) ו־Chemistry ‏(71).

## השוואה מלאה ל־nobel.xlsx

ההשוואה בוצעה באמצעות `validate_graph.py`, שקורא את `graph.json` ואת ה־workbook בנפרד. הפלט נשמר ב־[`evidence/graph_validation_output.txt`](evidence/graph_validation_output.txt).

- ByCountry: 83 צומתי ערך תואמים ל־83 השורות, ללא פערים. ב־Taiwan הערך נשמר כריק.
- Laureates: 330 זכיות בגרף ו־330 ב־workbook. 377 צירופים של זוכה ומדינה בגרף ו־377 שורות ב־workbook, ללא פערים בשני הכיוונים. 44 זכיות מקושרות ליותר ממדינה אחת. 10 זכיות ללא מדינה מסומנות `"country": null`.
- כל השנים 2000–2026 קיימות בגרף, וכל שש הקטגוריות מכוסות.
- לכל 8 צומתי המקור יש `source_url` (קישור ל־oldid ב־Wikipedia) ו־`captured_at`. לכל צומת ערך יש `source_location` ברמת גיליון ושורה.

## אחזור מספרי דרך Graphify

הערכים הבאים אוחזרו בפקודה `graphify query` מתוך `kg-b/`, עם `--seed` של המדינה, `--depth 1` ו־`--budget 20000`. הפלט המקורי נשמר ב־[`evidence/graphify_query_output.txt`](evidence/graphify_query_output.txt). ההשוואה לקובץ נעשתה בנפרד, מתוך `nobel.xlsx`.

| מדינה | אחזור מהגרף (צומת ומיקום) | ערך ב־nobel.xlsx | תוצאה |
|---|---|---:|---|
| Israel | `Israel: 14 Nobel laureates` · ByCountry row 16 | 14 | תואם |
| United States | `United States: 426 Nobel laureates` · ByCountry row 1 | 426 | תואם |
| Canada | `Canada: 30 Nobel laureates` · ByCountry row 8 | 30 | תואם |
| India | `India: 13 Nobel laureates` · ByCountry row 19 | 13 | תואם |

בשאילתה בתקציב של 300 tokens, הצומת המספרי של Israel, US ו־Canada נחתך מהתוצאה. רק בתקציב רחב הוא הופיע. מכאן שגודל התקציב משפיע על אחזור ערכים ממדינות שיש להן צמתי זכייה רבים.

## עלות בנייה (telemetry)

ה־Agent tool של Claude Code מדווח לכל subagent רק על סך tokens, בלי פיצול לקלט ולפלט. לכן השדות `input_tokens` ו־`output_tokens` ב־`cost.json` נשארו 0, כפי ש־Graphify כתב אותם, ובדוח מופיע `Token cost: 0 input · 0 output`. אין לפרש זאת כעלות אפסית. ב־`cost.json` נוספו השדות שנמדדו בפועל:

| שלב | tokens (סך, subagent) |
|---|---:|
| chunk 1 (ByCountry, ByCategory, Sources) | 80,252 |
| chunk 2 (Laureates, חלק א׳) | 67,601 |
| chunk 3 (Laureates, חלק ב׳) | 79,293 |
| **סך הבנייה שהתקבלה** | **227,146** |
| הרצה ראשונה שנפסלה | 85,657 |

היקף המדידה כולל את ה־subagents של החילוץ בלבד. המודל עבר בירושה מה־session המתאם (Claude Opus 5.5). ה־tokens של ה־session המתאם, של שלבי Python של Graphify ו־cached tokens לא נמדדו.

## מגבלות

- הגרף מייצג את `nobel.xlsx` ואינו מוסיף ידע חיצוני. ההבחנות ותקופות הייחוס שתועדו ב־`DATA_VALIDATION.md` חלות עליו.
- צומת `Russia/USSR` וצומת `China, Republic of` הם ישויות מקור, ולא קושרו למדינות עכשוויות.
- תיוג הקהילות נכתב לפי הרכב הצמתים בכל קהילה, והוא תיאורי בלבד.
- `graph.html` טוען את `vis-network 9.1.6` מ־unpkg, ולכן הוא דורש חיבור לאינטרנט.
- קובצי עבודה מקומיים (`cache/`, ‏`converted/`, ‏`.graphify_python`, ‏`.graphify_root`, ‏`manifest.json`) אינם מפורסמים.

## ראיה חזותית

[צילום המסך](../screenshots/livnat/01_kg_b_graph.png) צולם באמצעות Google Chrome במצב headless (`--headless=new --window-size=1920,1080 --screenshot`) מתוך `graph.html` המקומי. הוא מציג את הגרף, את סרגל הקהילות ואת השורה `548 nodes · 1552 edges · 49 communities`. נבדק שאין בו פרטים אישיים, נתיבים מקומיים או ממשק דפדפן.
