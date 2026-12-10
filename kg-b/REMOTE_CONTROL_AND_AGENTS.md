# Remote Control ותקשורת בין agents — KG-B

> **סטטוס:** תקשורת בין agents **הודגמה בהרצה אמיתית** (PING/PONG ובקשת האוכלוסייה של India). ‏Remote Control **הופעל** ב־session של Claude Code Desktop, אבל השאלה שנשלחה מ־Chrome עדיין לא הגיעה ל־session, ולכן אין עדיין תשובה מרחוק ואין צילום `02_remote_control.png`. כל התמלילים והצילומים כאן נלקחו מהרצה אמיתית בלבד.

## סביבה וגרסאות

| רכיב | ערך |
|---|---|
| Claude Code (CLI) | `2.1.333 (Claude Code)`, מחובר בחשבון claude.ai (`claude auth status`) |
| מודל ה־agents | `claude-opus-5-5`, לפי אירוע ה־init של Agent B |
| Graphify | `0.9.129` |
| KG-A | `kg-a/graphify-out/graph.json` מה־commit ‏`f3a3b14` (ענף `liat/kg-a-countries`), עותק לקריאה בלבד. SHA-256 ‏`6a93986b…7b193a4`. 1,344 צמתים |
| KG-B | `kg-b/graphify-out/graph.json` מהענף `livnat/kg-b-nobel`. SHA-256 ‏`3f0b8cc7…7eadc7b`. 548 צמתים |

## ארכיטקטורה

| Agent | תיקיית עבודה | מקור ידע | הרשאות בהרצה |
|---|---|---|---|
| Agent A — Country Expert | `HW4-agents/agent-a-country/` | עותק של KG-A בלבד | `--allowedTools "Bash(graphify query:*)"` |
| Agent B — Nobel Expert ו־Coordinator | `HW4-agents/agent-b-nobel/` | עותק של KG-B בלבד | `--allowedTools "Bash(bash ./ask_agent_a.sh:*)" "Bash(graphify query:*)"` |

- כל agent מקבל את תפקידו מקובץ `CLAUDE.md` בתיקייה שלו.
- Agent A מחזיר `PONG` ל־`PING`, ועונה על בקשת JSON באובייקט JSON יחיד עם `request_id`, ‏`value`, ‏`unit`, ‏`reference_date`, ‏`source`, ‏`retrieval_status` ו־`retrieved_via`.
- Agent B פונה ל־Agent A רק דרך סקריפט התיווך [`ask_agent_a.sh`](evidence/agent-communication/ask_agent_a.sh). הסקריפט מפעיל את Agent A כתהליך `claude -p` עצמאי בתיקייה של A, ומחזיר ל־B רק את הטקסט של התשובה.
- המנגנון הוא החלופה של שלב 16 (`claude -p`). ‏ListAgents ו־SendMessage לא שימשו, כי לא נפתחו sessions מתמשכים בתיקיות ה־agents.

## הרצות

| הרצה | זמן (UTC) | תוצאה | ראיה |
|---|---|---|---|
| 1 | ‏16:20:44–16:20:48, ‏9.12.2026 | נכשלה: `OAuth session expired`. לא נשלחה הודעה | `attempt1_agent_b_run.json` |
| 2 | ‏18:46:02–18:46:44, ‏9.12.2026 | Agent B ניסה `cd` לתיקייה של A, ו־Claude Code **חסם** זאת. `graphify` לא היה ב־PATH של bash. לא נשלחה הודעה ל־A | `run2_agent_b_summary.txt` |
| 3 | ‏18:47:11–18:47:52, ‏9.12.2026 | **הצליחה.** PING, ‏PONG, בקשת India ותשובה | `run3_agent_b_summary.txt`, ‏`agent_a_session_*_extract.txt` |

בין הרצה 2 להרצה 3 שונו שני דברים בלבד: נוסף סקריפט התיווך (והשורה המתאימה ב־`CLAUDE.md` של B ובקובץ המשימה [`agent_b_task.txt`](evidence/agent-communication/agent_b_task.txt)), ו־`graphify` נוסף ל־PATH של התהליך. הגרפים לא שונו.

### תמליל הרצה 3 (מתוך הראיות, ללא עריכה)

1. **PING.** ‏Agent B הריץ `bash ./ask_agent_a.sh 'PING'`. ב־session של Agent A ‏(`e530c2f6…`, ‏cwd ‏`agent-a-country`) נרשם `INCOMING MESSAGE: PING` ב־18:47:22.067Z, ו־`REPLY: PONG` ב־18:47:23.041Z.
2. **בקשת India.** ‏Agent B שלח:
   `{"request_id":"B-2026-12-09-001","from":"Agent B (Nobel Expert)","to":"Agent A (Country Expert)","country":"India","field":"population","question":"What is the population of India and its reference date in KG-A?"}`
   ב־session של Agent A ‏(`058a90c6…`) ניסיון ראשון דרך PowerShell נדחה כי לא הותר ב־`--allowedTools`. אחר כך A הריץ ב־Bash את `graphify query ... --seed "India" --depth 1 --budget 20000` וקיבל את הצומת `India — population: 1429404000 people (1 Jul 2026)` ‏(`loc=Population!95`). התשובה:
   `{"request_id":"B-2026-12-09-001","country":"India","field":"population","value":1429404000,"unit":"people","reference_date":"1 Jul 2026","source":{"node_label":"India — population: 1429404000 people (1 Jul 2026)","file":"countries.xlsx","loc":"Population!95"},"retrieval_status":"ok","retrieved_via":"graphify query"}`
   ה־`request_id` תואם, והערך זהה לבדיקה של Liat ב־`DATA_NOTES.md`.
3. **KG-B.** ‏Agent B הריץ `graphify query` על הגרף שלו וקיבל `India: 13 Nobel laureates (ByCountry, 1901 to source update)` ‏(ByCountry שורה 19).
4. **מדידה.** הרצה 3 של Agent B: ‏4 turns, ‏36,990 ms, עלות מדווחת 0.2305$. ה־usage המלא מופיע בשורת `RESULT_META` בסיכום. העלות של שני תהליכי Agent A לא נמדדה בנפרד.

צילום מסך: [`screenshots/livnat/03_agent_communication.png`](../screenshots/livnat/03_agent_communication.png). **זו תמונה של קובצי הראיות** (סיכום Agent B ותמציות ה־sessions של A), שהוצגו כ־HTML וצולמו ב־Chrome במצב headless. זה לא צילום של חלון טרמינל.

**פרטיות:** הלוגים הגולמיים (`stream-json` של Agent B ו־transcripts של A) כוללים שם משתמש מקומי ורשימות תוספים, ולכן לא נכנסו למאגר. במאגר נשמרו רק תמציות של הודעות, קריאות כלים ותוצאות.

## Remote Control

- 9.12.2026: הניסיון הראשון נכשל, כי ה־CLI לא היה מחובר ולא היה דפדפן מחובר.
- אחרי ההתחברות, Remote Control הופעל ל־session של Claude Code Desktop (מתג Remote Control). המצב שדווח: `remoteControlState: "on"`.
- השאלה על השטח של Canada נשלחה, לדברי Livnat, מ־claude.ai/code ב־Chrome, אבל היא **לא הגיעה ל־session**. ההודעה היחידה שהתקבלה הייתה אישור טקסטואלי. לכן אין עדיין תשובה מרחוק ואין `02_remote_control.png`.
- הערך הצפוי ב־KG-A, מבדיקת הכנה שאינה תשובה מרחוק: `Canada — total area: 9984670 km²` ‏(Area!49).

## ממצאי אבטחה

**נצפה בפועל:**
- **הגבלת תיקיות נאכפת.** בהרצה 2 Claude Code חסם `cd` של Agent B לתיקייה של A: ‏"may only change directories to the allowed working directories for this session". זו בקרה טכנית, לא הוראה. הפתרון לא היה להרחיב את ההרשאה (`--add-dir`), אלא סקריפט תיווך שמפעיל תהליך נפרד, כך ש־B לא קיבל גישת קבצים לתיקייה של A.
- **‏`--allowedTools` נאכף.** ‏Agent A ניסה להשתמש בכלי PowerShell והבקשה נדחתה. רק `Bash(graphify query:*)` עבר. גם ל־Agent B נדחו פקודות שלא הותרו (`ls`, ‏`python -m graphify`).
- **הבידוד בין A ל־B חלקי.** ‏B אינו יכול לשנות תיקייה ל־A או להריץ כלים שלא הותרו. עם זאת, הוא יכול לקרוא את `ask_agent_a.sh` שבתיקייה שלו, וההפרדה בין המחשבים או המשתמשים לא קיימת: שני התהליכים רצים תחת אותו משתמש מערכת.
- **בקרות אמון ואימות נאכפות.** ‏`start_session` נדחה בתיקייה שלא אושרה. ‏`claude -p` נכשל בלי OAuth תקף. ‏GitHub החזיר ‎403‎ עד שניתנה הרשאת כתיבה.
- **התקנת כלי משנה הוראות גלובליות.** ‏`graphify install` יצר את `~/.claude/CLAUDE.md` עם הוראה שחלה על כל session. התוכן נבדק ונמצא תקין.
- **תוכן מאוחזר הוא קלט לא מהימן.** התשובה של A הגיעה ל־B כטקסט, ו־B ציטט אותה בלי לבצע אותה. אין אימות סכמה אוטומטי של ה־JSON. ‏B בדק רק את התאמת ה־`request_id`.

**המלצות שלא נבדקו:**
- להפעיל Remote Control רק בתיקייה ייעודית ובמצב הרשאות מצומצם, ולכבות אותו בסיום.
- לא לפרסם קישורי session, קודי QR, tokens או לוגים גולמיים.
- לאכיפה מלאה: משתמש מערכת או container נפרד לכל agent, ואימות סכמה של התשובות.

## גבולות ההדגמה

זו הדגמה שבה Claude מתקשר עם Claude על בסיס תוצרי הפרויקט. היא אינה הוכחה לתקשורת בין Codex ל־Claude. מדידת tokens השוואתית, break-even ותשובת המחקר המשולבת לא בוצעו, והן באחריות Liat.
