# תרומת Livnat — Nobel Dataset ו־KG-B

הפעולות בוצעו ב־9 בדצמבר 2026 באמצעות Claude Code ‏(`2.1.333`, מודל Claude Opus 5.5), לפי שתי הבקשות המאוחדות שנשמרו ב־[`prompts/livnat/`](../prompts/livnat/). מתועדות כאן רק פעולות שבוצעו בפועל.

## פעולות

| תחום | מה בוצע | תוצר |
|---|---|---|
| אתחול | clone של `liatkaf/HW4`, יצירת הענף `livnat/kg-b-nobel` מ־`main` (‏`ad9bea4`), והגדרת זהות Git מקומית `greenlivnat` עם כתובת noreply. נקראו `README.md`, ‏`PRD.md`, ‏`PROMPTS.md` ו־`COLLABORATION.md`, ונבדקו Python ‏3.13.2, ‏uv ‏0.13.10 ו־Claude Code. | — |
| מערך הנתונים | סקריפט שמוריד גרסאות קבועות (oldid) של שני דפי Wikipedia, מפענח אותם וכותב ארבעה גיליונות עם טבלאות Excel | `build_nobel.py`, ‏`nobel.xlsx` |
| אימות מקורות | השוואה מחודשת של כל 83 שורות ByCountry מול המקור, השוואה של 3 ערכים לשורת המקור, ובדיקת מבנה, טיפוסים ושנים | `validate_nobel.py`, ‏`DATA_VALIDATION.md`, ‏`evidence/data_validation_output.txt` |
| אימות בין המערכים | השוואה ל־`tblInfo` בעותק לקריאה בלבד של `countries.xlsx` מ־`9c202e8` (SHA-256 ‏`617ce14a…6f57f15`). נמצאו 4 שמות ללא התאמה מדויקת, וכל אחד סווג | `DATA_VALIDATION.md` |
| בניית הגרף | התקנת Graphify ‏0.9.129 עם office והתקנת ה־skill, הגבלת הקורפוס ב־`.graphifyignore`, והפעלת ה־skill עם חילוץ של 3 subagents. נבנו 548 צמתים, 1,552 קשתות ו־49 קהילות | `graphify-out/graph.json`, ‏`GRAPH_REPORT.md`, ‏`graph.html`, ‏`cost.json` |
| telemetry | נמדדו 227,146 tokens בסך הכול לשלושת ה־subagents, ו־85,657 tokens להרצה הראשונה שנפסלה. לא התקבל פיצול לקלט ולפלט | `cost.json`, ‏`GRAPH_VALIDATION.md` |
| אחזור מספרי | ‏`graphify query` החזיר את Israel ‏14, ‏United States ‏426, ‏Canada ‏30 ו־India ‏13, כולם תואמים ל־workbook. בנוסף, השוואה מלאה של הגרף מול ה־workbook ללא פערים | `validate_graph.py`, ‏`evidence/graphify_query_output.txt`, ‏`evidence/graph_validation_output.txt` |
| צילום מסך | `graph.html` צולם ב־Chrome במצב headless ונבדק חזותית | `screenshots/livnat/01_kg_b_graph.png` |
| פרסום | הענף הועלה ל־GitHub ונפתח [PR #2](https://github.com/liatkaf/HW4/pull/2) עם בקשת סקירה מ־liatkaf | — |
| סקירת עמיתה | נבדקו `countries.xlsx` ו־KG-A מול צורכי השאלה המשולבת, כולל ניסיון אחזור. התגובה [פורסמה על PR #1](https://github.com/liatkaf/HW4/pull/1#issuecomment-7562042307) מהחשבון `greenlivnat` | `evidence/peer_review_comment.md` |
| תקשורת בין agents | ‏Agent B ‏(KG-B) פנה ל־Agent A ‏(KG-A) דרך תהליך `claude -p` נפרד. התקבל `PONG` ל־`PING`, ולבקשת India הוחזר JSON עם 1,429,404,000 תושבים (1 Jul 2026, ‏Population!95). אחרי שני ניסיונות שנחסמו | `REMOTE_CONTROL_AND_AGENTS.md`, ‏`evidence/agent-communication/`, ‏`screenshots/livnat/03_agent_communication.png` |
| Remote Control | הופעל ל־session של Claude Code Desktop. השאלה על Canada נשלחה מ־claude.ai/code ב־Chrome, והתשובה 9,984,670 km² ‏(Area!49) התקבלה מ־`graphify query` על KG-A | `REMOTE_CONTROL_AND_AGENTS.md`, ‏`evidence/remote_control_canada_query.txt`, ‏`screenshots/livnat/02_remote_control.png` |

## החלטות טכניות

- נעשה שימוש בגרסאות Wikipedia קבועות כדי שאפשר יהיה לשחזר את הנתונים, ובפענוח redirects כדי להתאים שמות בין שני הדפים.
- ByCountry משמר את שיטת המקור לכל השנים. Laureates מכיל שורה לכל צירוף של זוכה ומדינה בשנים 2000–2026, ורישומי לידה בלבד הוחרגו ממנו. ByCategory מחושב מהטבלה הראשית ולא משורות Laureates.
- ישויות היסטוריות לא מופו למדינות עכשוויות, וטווח ערכים נשמר כתא ריק.
- ה־prompt של ה־skill הורחב בתוספת ייעודית לקורפוס, אחרי שהרצה רגילה כיסתה רק 4 מדינות. החריגה מתועדת ב־`GRAPH_VALIDATION.md`.

## מגבלות פתוחות

- Remote Control עדיין פעיל ב־session של Claude Code Desktop. מומלץ לכבות אותו בסיום.
- התקשורת בין ה־agents השתמשה במנגנון החלופי `claude -p`, ולא ב־ListAgents ו־SendMessage. שני ה־agents רצים תחת אותו משתמש מערכת.
- טרם בוצעה בדיקה חזותית של `nobel.xlsx` ב־Excel.
- ‏`graphify install` יצר את הקובץ הגלובלי `~/.claude/CLAUDE.md`, מחוץ למאגר.
