# Lesson 8 — RAG, Knowledge Graphs and Remote Control

**קבוצה LIATLVNT** · אוניברסיטת בר־אילן · תרגול Lesson 8 בקורס Generative AI (מצגת המקור מסומנת L07)

**משתתפות** — Liat Kafezider (`liatkaf`, Codex CLI) ו־Livnat Benson (`greenlivnat`, Claude Code).

## שאלת המחקר והמערכת

> Which countries have the highest number of Nobel laureates per million inhabitants?

שני גרפי Graphify נבנו בנפרד ממקורות Wikipedia מתועדים: KG-A מנתוני אוכלוסייה, שטח ומידע על מדינות, ו־KG-B מספירות Nobel, שיוכי זוכים, קטגוריות ומקורות. מתאם מקומי מחבר ספירות לאוכלוסייה באמצעות מיפוי שמות והיקפים ומדרג את היחס למיליון תושבים. [סכמות ומקורות](PRD.md) · [מערך האינטגרציה](integration/README.md) · [תרומות וביקורת עמיתות](COLLABORATION.md).

ב־25 המועמדות לפי ספירת זוכים, Sweden מובילה עם 3.2006 למיליון. בדירוג המורחב של 77 מדינות Saint Lucia מובילה עם 10.8637. תוצאות Excel והגרפים תואמות. [תשובה ושחזור](kg-b/combined-answer.md).

## הגשה ומצב הדרישות

[רשימת הגשה](SUBMISSION_CHECKLIST.md) · [כל 18 השלבים](integration/FINAL_REQUIREMENTS_MATRIX.md) · [שלוש שאלות בטיחות](integration/SAFETY_PREPARATION.md) · [רפלקציה](reflection.md) · [סקירת איכות סופית](integration/FINAL_QUALITY_REVIEW.md) · [בדיקת פרטיות](integration/PRIVACY_REVIEW.md).

בזוג המדידה המשולבת התקין נצפה חיסכון של 0.21% בצריכת תור Codex. בזוג תפוסה נפרד לשאלת המצגת, העלייה הייתה 1,115 ישירות ו־1,129 דרך הגרפים לפי מונה Codex. מדד Claude /context ועלות בנייה תואמת אינם זמינים; אין נקודת איזון מספרית מבוססת. הרפלקציה המשותפת נוסחה ואושרה על ידי Liat; אישור נפרד של Livnat טרם אומת. הדגמות התקשורת וה־Remote Control הקיימות מתועדות עם הבדלי ההיקף מול המצגת. [מדידות](measure.md) · [ניתוח](tokens.md).

## Step 2 — מערך נתוני המדינות

Liat הפיקה את `kg-a/countries.xlsx` באמצעות `kg-a/build_countries.py`. ארבעת מקורות Wikipedia אוחזרו ב־2026-12-09 (UTC): רשימות אוכלוסייה, שטח כולל, מדינות וטריטוריות לפי יבשת, ובירות. בדיקה עם `openpyxl` אישרה את שמות הגיליונות והטבלאות, העמודות, סוגי הנתונים ושמות הייחוס. בקובץ 239 שורות אוכלוסייה, 275 שורות שטח, 296 שורות מידע ו־4 שורות מקורות. ראו [תיעוד המקורות, הבדיקות והמסירה](kg-a/DATA_NOTES.md).


## KG-A — בדיקת איכות וגרף המדינות

Liat הקדימה את חלק המדינות בשלבים 4 ו־7 כדי לאפשר עבודה מקבילה. קובץ המדינות שכבר נמסר נשמר ללא שינוי. בדיקת האיכות אישרה שכל השמות בגיליונות הכמויות מופיעים ב־Info, ללא כפילויות, ותיעדה חוסרים והיקפים גאוגרפיים חופפים. Graphify 0.9.129 בנה 1,344 צמתים ו־2,364 קשתות. שלוש בדיקות אחזור מספרי תאמו לתאים בקובץ. [אימות הנתונים](kg-a/DATA_VALIDATION.md) · [אימות הגרף](kg-a/GRAPH_VALIDATION.md).

**גרף הידע KG-A – מאגר המדינות**

גרף הידע שנוצר באמצעות Graphify מתוך countries.xlsx כולל 1,344 צמתים, 2,364 קשרים ו־276 קהילות. צילום המסך מציג את הגרף האינטראקטיבי כפי שהוצג בפועל בדפדפן.

![גרף הידע KG-A במצב כהה עם סרגל הצד ונתוני הגרף](screenshots/liat/01_kg_a_graph.png)

## ניסוי מקדים למדידת tokens ב־KG-A

שלוש ריצות ישירות ושלוש ריצות דרך Graphify החזירו אותן שלוש עובדות מדויקות ואת מיקומן בקובץ. בממוצע, הגרף צרך 53,743 tokens לעומת 52,718.67 באחזור ממוקד מ־Excel, עלייה של 1.94% בתנאי הניסוי. תועדו טלמטריית Codex לבנייה ודרישות Agent A. [מדידה והכנה ל־Agent A](kg-a/TOKEN_MEASUREMENT_READINESS.md).

## תשתית Agent A ואינטגרציה

[Country Expert Agent A](kg-a/agent-a/README.md) משתמש ב־KG-A דרך Graphify. בקשות ותשובות מתועדות ב־[פרוטוקול JSON גרסה 1.0](kg-a/agent-a/PROTOCOL.md). [תשתית האינטגרציה](integration/README.md) מחברת בין ספירות Nobel לאוכלוסייה. [תשתית הניסויים](experiments/README.md) מתעדת שחזור של שתי שיטות האחזור.

בסביבת הבדיקה הנוכחית אומתו Codex CLI 0.175.0 ו־Graphify 0.9.129 תחת PowerShell 5.1. ‏Claude Code לא הופיע ב־PATH בסביבה זו. [בדיקות Agent A](kg-a/agent-a/TEST_REPORT.md) · [הכנת אבטחה](integration/SAFETY_PREPARATION.md) · [סקירת איכות עצמאית](integration/QUALITY_REVIEW.md).

## חלק 2 — שילוב KG-A ו־KG-B

העבודה המשולבת נעשתה בענף `liat/final-integration`, על בסיס התרומה ש־Livnat פרסמה ב־PR #2, עם שימור היסטוריית שתי המשתתפות. דירוג המחקר מדווח על ספירת Nobel מצטברת מול אוכלוסייה בתאריך הייחוס של כל מדינה. הדירוג, ההחרגות ובדיקת השחזור מתועדים בתוצר המשולב. [תשובת המחקר](kg-b/combined-answer.md) · [התאמת ישויות](integration/COUNTRY_RECONCILIATION.md).

בקשת India ו־PING/PONG נצפו בין שני תהליכי Claude. הדגמת Remote Control שנבדקה הייתה שאילתת השטח של Canada. אלה שתי פעולות נפרדות. הראיות וההסתייגויות מתוארות בדוח התרומה. [ביקורת התרומה](integration/LIVNAT_CONTRIBUTION_AUDIT.md) · [מדידות](measure.md) · [ניתוח tokens](tokens.md).

## KG-B — נתוני Nobel

Livnat בנתה את הגרף מנתוני Nobel. בגרף 548 צמתים, 1,552 קשתות ו־49 קהילות. בדיקת האינטגרציה אימתה 83 ספירות ומסלולי מקור. [בדיקת KG-B](kg-b/GRAPH_VALIDATION.md) · [מתודולוגיית נתונים](kg-b/DATA_VALIDATION.md).

צילום המסך מציג את KG-B כפי שתועד בתרומתה של Livnat.

![גרף הידע KG-B](screenshots/livnat/01_kg_b_graph.png)

## ראיות הדגמה מושחרות

Chrome שימש לשליחת שאלת Canada לסשן Claude Desktop. בדרישה המקורית הטרמינל והתוכן שונים. בהדגמה נפרדת, תהליכי Claude החליפו PING/PONG ובקשת India באמצעות `claude -p` ומתווך מקומי. בסגירה נפרדת נבדק ממסר חי Codex-to-Codex לרשימת 25 המועמדות, עם 24 תשובות אוכלוסייה והחרגה אחת. [תיעוד הממסר](integration/LIVE_RELAY_VALIDATION.md). [תמצית חילופי הודעות](integration/evidence/claude-relay-sanitized.txt).

![Chrome מציג את שאלת Canada ותשובתה](screenshots/livnat/02_remote_control_sanitized.png)

![תיעוד חילופי PING/PONG ובקשת India](screenshots/livnat/03_agent_communication_sanitized.png)

## אימות לקראת הגשה

Excel 16.0 פתח את שתי חוברות המקור לקריאה בלבד ושמות, טווחי וכותרות הטבלאות אומתו מתוך Excel. [אימות החוברות](integration/EXCEL_FINAL_VALIDATION.md). בדיקת Remote Control מצאה תמיכה בחיבור Windows עם לקוח ChatGPT מזווג. לא בוצעה הדגמת Codex מרחוק. [מעקב](integration/FINAL_GAP_CLOSURE_PROGRESS.md) · [רשימת הגשה](SUBMISSION_CHECKLIST.md).

## ראיות נוספות והשלמת ההגשה

- [מדידת תפוסת ההקשר לפני ואחרי](experiments/results/context-window-pair-refined.json): 1,115 טוקנים במסלול Excel ו־1,129 במסלול Graphify.
- [ממסר חי של 25 מועמדות](integration/LIVE_RELAY_VALIDATION.md): 24 תשובות אוכלוסייה והחרגת ישות היסטורית.
- [אימות שמונה טבלאות ב־Excel](integration/EXCEL_FINAL_VALIDATION.md): פתיחה לקריאה בלבד ובדיקת מאפייני הטבלאות דרך COM.

ב־11 בדצמבר 2026 נוספו 16 צילומי מסך אותנטיים שסיפקה Liat, בנוסף לארבע התמונות המקוריות. צילום Chrome של סשן A לפי השאלה המדויקת בשקף 35 עדיין חסר. לא נערכו ניסויים או מדידות חדשות לצורך סגירת התיעוד.

[הרפלקציה המשותפת](reflection.md) · [הנחיות שחזור](integration/README.md) · [רשימת בדיקה להגשה](SUBMISSION_CHECKLIST.md).

## צילומי מסך לפי נקודות הבקרה של המרצה

### נקודת בקרה 1 — אימות Excel (שלב 4, שקף 26)

Liat פתחה את שתי החוברות ב־Excel ותיעדה את שמונת שמות הטבלאות בלשונית עיצוב טבלה. התמונות משלימות את בדיקות COM והבדיקות המספריות הקודמות; הן אינן בדיקה חזותית של חלון Resize Table או של כל שורות הנתונים. [אימות החוברות](integration/EXCEL_FINAL_VALIDATION.md) · [התאמת ישויות](integration/COUNTRY_RECONCILIATION.md).

**countries.xlsx — tblPopulation: מדינה, אוכלוסייה ותאריך ייחוס**

![countries.xlsx — tblPopulation: מדינה, אוכלוסייה ותאריך ייחוס](screenshots/checkpoint_01_countries_population.png)

**countries.xlsx — tblArea: מדינה ושטח בקמ״ר**

![countries.xlsx — tblArea: מדינה ושטח בקמ״ר](screenshots/checkpoint_01_countries_area.png)

**countries.xlsx — tblInfo: מדינה, יבשת ובירה**

![countries.xlsx — tblInfo: מדינה, יבשת ובירה](screenshots/checkpoint_01_countries_info.png)

**countries.xlsx — tblSources: ארבעה מקורות ותאריכי אחזור**

![countries.xlsx — tblSources: ארבעה מקורות ותאריכי אחזור](screenshots/checkpoint_01_countries_sources.png)

**nobel.xlsx — tblByCountry: ספירת זוכים לפי מדינה; כותרת Laureates חתוכה מעט בתצוגה**

![nobel.xlsx — tblByCountry: ספירת זוכים לפי מדינה; כותרת Laureates חתוכה מעט בתצוגה](screenshots/checkpoint_01_nobel_by_country.png)

**nobel.xlsx — tblLaureates: שמות הזוכים, שנים, קטגוריות ומדינות**

![nobel.xlsx — tblLaureates: שמות הזוכים, שנים, קטגוריות ומדינות](screenshots/checkpoint_01_nobel_laureates.png)

**nobel.xlsx — tblByCategory: שש קטגוריות וספירות המקור**

![nobel.xlsx — tblByCategory: שש קטגוריות וספירות המקור](screenshots/checkpoint_01_nobel_by_category.png)

**nobel.xlsx — tblSources: מקורות, גרסאות Wikipedia והערות שיטת הספירה**

![nobel.xlsx — tblSources: מקורות, גרסאות Wikipedia והערות שיטת הספירה](screenshots/checkpoint_01_nobel_sources.png)

### נקודת בקרה 2 — גרפי ידע (שלב 7, שקף 29)

נפתחה מחדש התצוגה האינטראקטיבית של KG-A ובוצעה בחירה של Israel. התמונות המקוריות של שני הגרפים נשמרו גם בסעיפים הקודמים. אין בתצלום סטטי תיעוד של כל פעולות הגרירה.

**תצוגת KG-A: 1,344 צמתים, 2,364 קשרים ו־276 קהילות**

![תצוגת KG-A: 1,344 צמתים, 2,364 קשרים ו־276 קהילות](screenshots/checkpoint_02_kg_a_overview.png)

**Israel נבחר בגרף: ארבעה שכנים — שטח, בירה, יבשת ואוכלוסייה; מקור countries.xlsx**

![Israel נבחר בגרף: ארבעה שכנים — שטח, בירה, יבשת ואוכלוסייה; מקור countries.xlsx](screenshots/checkpoint_02_kg_a_israel.png)

### נקודת בקרה 3 — מדידות ונקודת איזון (שלב 11, שקף 34)

הצילומים הבאים הם צילומי מסך של דוחות התוצאות הקיימים ב־GitHub, ולא של מסופי ההרצות המקוריות. לא הורצו מדידות חדשות. [מדידה](measure.md) · [ניתוח](tokens.md) · [ראיה גולמית למדידת ההקשר](experiments/results/context-window-pair-refined.json).

**צריכת תור Codex: 36,923 ישירות מול 36,847 דרך הגרפים; חיסכון 76 טוקנים**

![צריכת תור Codex: 36,923 ישירות מול 36,847 דרך הגרפים; חיסכון 76 טוקנים](screenshots/checkpoint_03_historical_token_usage.png)

**תוספת תפוסת הקשר: 1,115 ב־Excel מול 1,129 ב־Graphify; זוג תקין אחד**

![תוספת תפוסת הקשר: 1,115 ב־Excel מול 1,129 ב־Graphify; זוג תקין אחד](screenshots/checkpoint_03_context_window.png)

**השוואת כלל הזוגות התקינים ומצב שלמות התשובה**

![השוואת כלל הזוגות התקינים ומצב שלמות התשובה](screenshots/checkpoint_03_token_comparison.png)

**נוסחת נקודת האיזון והסבר מדוע אין עלות בנייה תואמת לחישוב מספרי**

![נוסחת נקודת האיזון והסבר מדוע אין עלות בנייה תואמת לחישוב מספרי](screenshots/checkpoint_03_break_even.png)

### נקודת בקרה 4 — ממסר סוכנים ודירוג (שלב 15, שקף 38)

אלה צילומי דוחות קיימים, לא צילומי מסופים חיים. הממסר המקורי בוצע באמצעות סשני Codex עצמאיים, עם 24 אוכלוסיות והחרגה אחת מתוך 25 המועמדות. [דוח הממסר](integration/LIVE_RELAY_VALIDATION.md) · [ראיה גולמית](integration/evidence/final-live-codex-relay.json) · [התשובה המשולבת](kg-b/combined-answer.md).

**תיעוד PING/PONG, India, רשימת 25 המועמדות ואימות הדירוג**

![תיעוד PING/PONG, India, רשימת 25 המועמדות ואימות הדירוג](screenshots/checkpoint_04_live_relay_report.png)

**עשר המדינות המובילות מתוך רשימת המועמדות, כולל תאריכי ייחוס ואסמכתאות לתאי Excel; Sweden ראשונה**

![עשר המדינות המובילות מתוך רשימת המועמדות, כולל תאריכי ייחוס ואסמכתאות לתאי Excel; Sweden ראשונה](screenshots/checkpoint_04_top10_ranking.png)

