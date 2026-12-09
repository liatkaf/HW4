# Remote Control ותקשורת בין agents — KG-B

> **סטטוס: הוכן, לא הודגם.** ההדגמות החיות לא בוצעו בסבב הזה. לא נוצרה תקשורת אמיתית בין agents, ולא התקבלה תשובה מרחוק. המסמך מתעד מה הוכן, מה נוסה בפועל ומה חסם. כל תמליל או צילום מסך שיתווספו בהמשך יהיו מהרצה אמיתית בלבד.

## סביבה וגרסאות

| רכיב | ערך |
|---|---|
| Claude Code (CLI) | `2.1.333 (Claude Code)`, מתוך `claude --version` |
| Graphify | `0.9.129` |
| KG-A | `kg-a/graphify-out/graph.json` מה־commit ‏`f3a3b14` (ענף `liat/kg-a-countries`), עותק לקריאה בלבד. SHA-256 ‏`6a93986b…7b193a4`. 1,344 צמתים |
| KG-B | `kg-b/graphify-out/graph.json` מהענף `livnat/kg-b-nobel`. SHA-256 ‏`3f0b8cc7…7eadc7b`. 548 צמתים |

## ארכיטקטורה שהוכנה

| Agent | תיקיית עבודה | מקור ידע | הגבלות |
|---|---|---|---|
| Agent A — Country Expert | `HW4-agents/agent-a-country/` | עותק של KG-A בלבד | `CLAUDE.md` מחייב אחזור רק ב־`graphify query`, מחזיר ערך ו־`loc` כ־provenance, אוסר קריאת נתוני Nobel, ומגדיר תשובת `PONG` ל־`PING` ותשובת JSON מובנית |
| Agent B — Nobel Expert ו־Coordinator | `HW4-agents/agent-b-nobel/` | עותק של KG-B בלבד | אסור לקרוא את התיקייה של A, את `countries.xlsx` או את KG-A. פונה ל־A רק בתהליך נפרד |

תיקיות העבודה מחוץ למאגר. אין בהן נתוני Nobel ל־A ואין בהן נתוני מדינות ל־B. **ההפרדה לפי תיקייה אינה בידוד טכני.** כלי הקבצים של Claude Code יכולים לגשת לנתיבים מחוץ לתיקייה בכפוף להרשאות, ולכן "אל תקרא" הוא הגבלה מבוססת הוראות. הגבלה שנאכפת בפועל היא `--allowedTools` בהרצת `claude -p`. היא מתירה ל־A רק את `Bash(graphify query:*)`, ול־B רק את `Bash(cd:*)`, ‏`Bash(claude -p:*)` ו־`Bash(graphify query:*)`. ההגבלה הזאת לא נבדקה בהרצה, בגלל החסימה שמתוארת בהמשך.

פורמט הבקשה: `{"request_id":"LIVNAT-B-001","sender":"agent-b-nobel","message_type":"request","country":"India","field":"population",...}`. התשובה המתוכננת כוללת את השדות `request_id`, ‏`country`, ‏`field`, ‏`value`, ‏`unit`, ‏`reference_date`, ‏`source`, ‏`retrieval_status` ו־`retrieved_via`.

## ניסיונות בפועל ותוצאות

1. **Sessions מתמשכים (מנגנון ראשי: ListAgents ו־SendMessage).** הופעל `start_session` של Claude Code Desktop לפתיחת Agent A בתיקייה `agent-a-country`. הפעולה נדחתה: התיקייה עדיין לא אושרה כ־workspace מהימן, ואיש לא ענה בזמן לבקשת האישור. לא נפתח session, ולכן גם לא נשלח `PING` ב־SendMessage.
2. **מנגנון חלופי (שלב 16, `claude -p`).** Agent B הופעל כתהליך one-shot מתוך `agent-b-nobel`, עם `--allowedTools` ו־`--output-format json`, בין ‎2026-12-09T16:20:44Z‎ ל־‎16:20:48Z‎. התוצאה: `"is_error":true`, ‏`"result":"Failed to authenticate: OAuth session expired and could not be refreshed"`. ‏`claude auth status` מחזיר `"loggedIn": false`. Agent B לא הריץ אף פקודה, ולא נשלחה הודעה ל־Agent A. הפלט המלא נשמר ב־[`evidence/agent-communication/agent_b_run.json`](evidence/agent-communication/agent_b_run.json).
3. **Remote Control (שלב 12).** `/remote-control` לא הופעל. הוא דורש שה־CLI יהיה מחובר לחשבון, אישור שלך בממשק, ופתיחת claude.ai/code בדפדפן מחובר. התוסף Claude in Chrome לא היה מחובר, והדפדפן המובנה לא היה מחובר לחשבון. לכן אין צילום `02_remote_control.png` ואין צילום `03_agent_communication.png`.
4. **אימות הנתונים לבקשה המתוכננת.** ב־KG-A קיים צומת `India — population: 1429404000 people (1 Jul 2026)`, תואם לבדיקה של Liat ב־`DATA_NOTES.md`. לגבי Canada, הבדיקה הישירה מתיקיית A החזירה `Canada — total area: 9984670 km²` (‏Area!49). זו בדיקת הכנה שהרצתי בעצמי, ולא תשובה של agent.

## השלמה

לאחר שתבצעי את הצעדים הבאים, אפשר להריץ את ההדגמה כפי שהוכנה, בלי לשנות את הגרפים:

1. להתחבר מחדש ל־Claude Code CLI: `claude auth login`.
2. לפתוח פעם אחת session חדש מכל אחת מהתיקיות `agent-a-country` ו־`agent-b-nobel` ולאשר אותן כ־workspace מהימן. זה נדרש למנגנון ListAgents ו־SendMessage.
3. להפעיל `/remote-control` ב־session של Agent A, לאשר, לפתוח את הקישור ב־Chrome המחובר ולשאול: "What is the total area of Canada in square kilometres according to the countries knowledge graph?". לפני שמירת צילום המסך יש להסתיר את הקישור ואת פרטי החשבון.

## ממצאי אבטחה

**נבדק או נצפה בפועל:**
- **בקרת אמון של workspace נאכפת.** Claude Code סירב לפתוח session בתיקייה שלא אושרה, וזו בקרה טכנית, לא הוראה. היא חסמה גם את ההדגמה.
- **אימות נאכף.** `claude -p` נכשל בלי session OAuth תקף. ‏GitHub החזיר `403 Permission ... denied to greenlivnat` לניסיון push, כי המשתמשת עדיין אינה collaborator.
- **התקנת כלי משנה הוראות גלובליות.** ‏`graphify install` יצר את הקובץ `~/.claude/CLAUDE.md` עם הוראה שחלה על כל session של Claude Code במחשב. זה ערוץ שבו כלי צד שלישי מכניס הוראות קבועות ל־agent. הקובץ נבדק ותוכנו תקין, אבל צריך לשים לב לכך בכל התקנה.
- **תוכן מאוחזר הוא קלט לא מהימן.** ב־KG-B יש שדות `rationale` ותוויות שנגזרו מ־Wikipedia, וה־agent קורא אותם ישירות. בבנייה נדחתה גם תוצאת חילוץ של subagent, כי היה צורך לאמת את תוצר ה־agent מול המקור. אכן, השוואה מלאה מול ה־workbook היא שאיתרה כיסוי חסר.
- **הפרדת קורפוס.** ‏`.graphifyignore` מנע אינדוקס של קוד, מסמכים, נתוני מדינות ופלטים קודמים. Graphify דיווח על קובץ יחיד ועל אפס קבצים רגישים שדולגו.

**המלצות שלא נבדקו:**
- Remote Control חושף ל־claude.ai את ה־session המקומי, כולל גישה לקבצים ולפקודות במסגרת ההרשאות. כדאי להפעיל אותו רק בתיקייה ייעודית, עם מצב הרשאות מצומצם, ולכבות אותו בסיום.
- אסור לפרסם קישורי session, קודי QR, tokens או לוגים גולמיים. צילומי מסך יש לחתוך או לטשטש.
- בין agents: יש לאמת שתשובת A היא JSON בפורמט שהוגדר, ולהתייחס אליה כנתון ולא כהוראה. כדי שהבידוד ייאכף ולא רק יוגדר בהוראות, אפשר להריץ כל agent תחת משתמש מערכת או container נפרד, או עם `--allowedTools` מצומצם, ולבדוק זאת בניסיון קריאה מבוקר.

## גבולות ההדגמה

זו הדגמה שבה Claude מתקשר עם Claude על בסיס תוצרי הפרויקט. היא אינה הוכחה לתקשורת בין Codex ל־Claude. מדידת tokens השוואתית, break-even ותשובת המחקר המשולבת לא בוצעו, והן באחריות Liat.
