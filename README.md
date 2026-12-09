# HW4 — RAG, Knowledge Graphs and Cross-Agent Collaboration

**קבוצה LIATLVNT** · אוניברסיטת בר־אילן · תרגיל L07 בקורס Generative AI

**משתתפות** — Liat Kafezider (`liatkaf`, Codex CLI) ו־Livnat Benson (`greenlivnat`, Claude Code).

## מטרות ושאלת המחקר

הפרויקט נועד לתרגל בנייה עצמאית של שני Knowledge Graphs, אחזור מידע מבוסס RAG, תיאום בין agents, אימות עצמאי של תוצאות והשוואת צריכת tokens בין דרכי אחזור.

> Which countries have the highest number of Nobel laureates per million inhabitants?

## ארכיטקטורה מתוכננת

1. **KG-A** ייבנה מנתוני מדינות ואוכלוסייה. ה־Country Expert יאחזר אוכלוסייה, שנת ייחוס והפניות למקורות. באחריות Liat נמצאים גם סקריפט ההפקה, מדידות Codex וסקירת התרומה של Livnat.
2. **KG-B** ייבנה מנתוני זוכי Nobel. ה־Nobel Expert וה־Coordinator יאחזרו ספירות לפי השיטה שתאושר, יתאמו את החיבור בין הממצאים וירכזו את התשובה. באחריות Livnat נמצאים גם סקריפט ההפקה, מדידות Claude Code, הדגמת Remote Control אם זמינה וסקירת התרומה של Liat.
3. שתי המשתתפות יגדירו התאמה בין ישויות, יאמתו את הדירוג באופן עצמאי ויתעדו מדידות, חישוב break-even, אבטחה ו־reflection. מנגנון התקשורת בין הסביבות ייבדק בשלב מאוחר יותר.

## סביבת העבודה

סביבת Liat שאומתה לקראת האתחול כוללת Windows PowerShell 5.1, Codex CLI 0.172.0, Python 3.11.9, uv 0.13.13 ו־Graphify 0.9.129. ה־Graphify skill זמין, ובדיקות יצירה, קריאה ומחיקה ב־`kg-a/` וב־`kg-b/` עברו. סביבת Livnat תתועד לאחר בדיקה מצדה.

| נתיב | תוכן |
|---|---|
| `PRD.md` | דרישות, מתודולוגיה ותנאי קבלה |
| `COLLABORATION.md` | אחריות, סקירת קוד וטיוטת הסכם אינטגרציה |
| `PROMPTS.md`, `prompts/` | תיעוד prompts ופעולות |
| `kg-a/`, `kg-b/` | תיקיות לשני הגרפים ומקורותיהם |
| `screenshots/` | מקום לתיעוד חזותי לאחר ביצוע |

## תהליך עבודה וסטטוס

ענף הבסיס הוא `main`. לאחר אתחול המאגר, העבודה תתבצע בענפים אישיים באמצעות Pull Requests וסקירה הדדית. מסמכי האתחול ותיקיות העבודה הוכנו. הפקת הנתונים, בניית הגרפים, פיתוח ה־agents, מדידות והדגמה מתוכננים להמשך, בכפוף לאימות הוראות המרצה.
