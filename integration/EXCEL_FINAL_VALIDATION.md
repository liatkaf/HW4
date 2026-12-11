# אימות סופי של חוברות Excel — שלב 4

שתי החוברות המקוריות נפתחו בפועל ב־Microsoft Excel 16.0 באמצעות COM עם `ReadOnly=True`. נבדקו אובייקטי הטבלאות המובנים של Excel (`ListObjects`), כולל `DisplayName`, טווח הטבלה, העמודות ומספר שורות הנתונים. החוברות נסגרו ללא שמירה. [פלט האימות ב־Excel](evidence/native-excel-table-verification.txt).

| חוברת | גיליון | טבלת Excel | טווח | עמודות | שורות נתונים |
|---|---|---|---|---|---:|
| countries.xlsx | Population | tblPopulation | A1:C240 | Country, Population, Date | 239 |
| countries.xlsx | Area | tblArea | A1:B276 | Country, Area_km2 | 275 |
| countries.xlsx | Info | tblInfo | A1:C297 | Country, Continent, Capital | 296 |
| countries.xlsx | Sources | tblSources | A1:C5 | Sheet, URL, Retrieved | 4 |
| nobel.xlsx | ByCountry | tblByCountry | A1:B84 | Country, Laureates | 83 |
| nobel.xlsx | Laureates | tblLaureates | A1:D378 | Name, Year, Category, Country | 377 |
| nobel.xlsx | ByCategory | tblByCategory | A1:B7 | Category, Count | 6 |
| nobel.xlsx | Sources | tblSources | A1:C9 | Sheet, URL, Retrieved | 8 |

בדיקה נפרדת עם `openpyxl` ו־`zipfile` אישרה שתכולת ה־ZIP תקינה, שהחוברות זהות ברמת הבתים לקבצים ב־`0a72673`, ושבכל גיליון הטבלה מכסה את כל הנתונים, כולל כותרות תואמות. נבדקו עמודות האוכלוסייה, השטח, השנה והספירה לפי טיפוס מספרי, 12 רשומות המקור מ־2026-12-09 ונוכחות Israel ו־United States בשני מערכי הנתונים. ספירת Taiwan נשארה ריקה בהתאם לטווח במקור. בדיקות הייחוס המספריות אישרו India ‏1,429,404,000 תושבים, Canada ‏9,984,670 קמ״ר, Vatican City ‏0.44 קמ״ר, ו־Israel ‏14, United States ‏426 ו־Germany ‏116 בספירות Nobel. בדיקות מול Wikipedia מתועדות בבדיקות המקוריות. [ראיה מכונתית](evidence/workbook-schema-validation.json) · [מקורות ובדיקות המדינות](../kg-a/DATA_NOTES.md) · [מקורות ובדיקות Nobel](../kg-b/DATA_VALIDATION.md) · [התאמת ישויות](COUNTRY_RECONCILIATION.md).

בבדיקה המקורית אומתו אובייקטי הטבלאות המובנים, אך טרם צולמה רצועת Table Design. אם נדרשת ראיה חזותית של ממשק Excel, יש לפתוח כל חוברת לקריאה בלבד ב־Excel, לבחור תא בתוך הטבלה בכל גיליון, לפתוח **Table Design** ולוודא את השם בשדה **Table Name** ואת הטווח בחלון **Resize Table**. יש לסגור את החלון ב־Cancel ולצאת ללא שמירה. לצילום, יש לכלול את לשונית הגיליון ואת שם הטבלה ולהשמיט פרטי חשבון ונתיבים מקומיים.

## השלמה חזותית — 11 בדצמבר 2026

Liat סיפקה שמונה צילומי מסך ישירים של Excel, שבהם מופיעים שמות הטבלאות ונתונים. הצילומים מוטמעים ב־[נקודת הבקרה הראשונה ב־README](../README.md). כותרת Laureates בטבלת ByCountry חתוכה מעט, אך שם הטבלה נראה. לא נבדק חזותית חלון Resize Table; הטווחים ומספרי השורות נתמכים בבדיקת COM הקודמת. אין טענה שהצילומים מוכיחים לבדם את כל האימות המספרי.
