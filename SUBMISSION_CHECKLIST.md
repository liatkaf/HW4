# רשימת בדיקה להגשה — Lesson 8 · LIATLVNT

המקור הוא שקף 41 בתרגול L07. ההגשה ב־Moodle לפי ההנחיות שיפורסמו. המצגת אינה מפרטת פורמט אריזה או שם קובץ לנוהל Moodle. מאגר העבודה נמצא ב־[GitHub](https://github.com/liatkaf/HW4), בענף `liat/final-integration` וב־[PR #3](https://github.com/liatkaf/HW4/pull/3).

| נדרש | נתיב | מצב |
|---|---|---|
| שני קובצי Excel עם Sources | [מדינות](kg-a/countries.xlsx) · [Nobel](kg-b/nobel.xlsx) | נבדקו תוכנתית וב־Excel 16.0 בקריאה בלבד. אם נדרשת הלשונית החזותית, לפתוח כל חוברת לקריאה בלבד, ללחוץ על תא בכל אחת מארבע הטבלאות ולבדוק Table Design → Table Name. [תוצאות](integration/EXCEL_FINAL_VALIDATION.md). |
| שתי תיקיות Graphify ותצלומים | [KG-A](kg-a/graphify-out/) · [KG-B](kg-b/graphify-out/) · [תצלום A](screenshots/liat/01_kg_a_graph.png) · [תצלום B](screenshots/livnat/01_kg_b_graph.png) | קיימים. פער עלות הבנייה מפורט במדידות. |
| תמונת Chrome של סשן A | [הדגמה מושחרת](screenshots/livnat/02_remote_control_sanitized.png) | ראיית Canada ב־Desktop. השלמת שאלת השקף בטרמינל A או קבלת ההתאמה. |
| תיעוד ההשוואה והעלות | [measure.md](measure.md) · [tokens.md](tokens.md) | נמדדו צריכה ותפוסה לפני ואחרי ב־Codex. נותרו קבלת התאמת Codex ל־Claude ועלות בנייה תואמת. |
| תשובת מחקר עם מקורות | [combined-answer.md](kg-b/combined-answer.md) | אומתו שני הדירוגים וממסר Codex של 25 המועמדות עם 24 תשובות והחרגה אחת. נותר לקבל את התאמת Codex למסלול Claude. [ראיות](integration/LIVE_RELAY_VALIDATION.md). |
| בטיחות ורפלקציה | [בטיחות](integration/SAFETY_PREPARATION.md#שלב-17--שאלות-הבטיחות-מהמצגת) · [reflection.md](reflection.md) | שלוש תשובות טכניות קיימות. נוסח משותף אושר על ידי Liat ופורסם; אישור Livnat לא אומת. השקף מבקש רפלקציה זוגית. |

- לבדוק את [מטריצת הדרישות](integration/FINAL_REQUIREMENTS_MATRIX.md), ולהשלים את הפעולות החסרות או לקבל מהמרצה אישור מפורש להתאמות.
- להשתמש בהגשה בראיות מושחרות. לסגור את הסשנים בסיום ההדגמה באמצעות `/exit`. להשמיט קישורי Remote Control.
- לעיין יחד ב־PR #3. לאחר אישור מפורש למיזוג לבחור **Create a merge commit** ל־`main`, לוודא ששני ראשי ענפי המקור נשמרו באבות המיזוג, ואז לסגור PRs #1–#2 כתרומות שכבר נכללו. אין למזג אותם בנפרד.
- לברר ב־Moodle את הוראות הפרסום ולמסור את התוצרים לפי הנוהל שפורסם.

## אחריות להשלמה

Liat מרכזת את השלמת הדרישות ואת בקשת הקבלה של התאמות Codex. מומלץ להשוות מול המטריצה המעודכנת לפני כל הדגמה חוזרת. אם נדרש תיעוד מרחוק, Liat יכולה לחבר Windows ולקוח ChatGPT נייד באותו חשבון לפי ההדרכה הרשמית, לבחור את סשן A המקומי, לשלוח את השאלה המדויקת משקף 35 ולשמור ראיות מסוננות משני הצדדים. ראיית לקוח נייד עדיין דורשת קבלת ההתאמה ל־Chrome ול־Claude שבשקף. אין משימה טכנית נוספת ל־Livnat. [הדרכת החיבור](https://developers.openai.com/training/walkthroughs/working-on-your-phone).

## ראיות חזותיות ב־README

ארבע תמונות קיימות מוטמעות ישירות: KG-A, KG-B, הדגמת Remote Control מושחרת והדגמת תקשורת מושחרת. לא נמצאו צילומי מסך נפרדים של מדידת ההקשר, הממסר החי או Table Design; ראיות הביצוע הקיימות מקושרות ב־README. צילום סשן A ב־Chrome לפי שקף 35 נותר דרישה פתוחה. אין להציג צילום חלופי כהוכחה לביצוע המקורי.
