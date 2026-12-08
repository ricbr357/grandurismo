# Synk från Grandurismo Collection → grandurismo.se

Körs av en schemalagd uppgift (och vid "publicera hemsidan"). Allt sker i detta repo (ricbr357/grandurismo).

Källor
- Grandurismo Collection: artefakt `JCP1cE6jz8gBnqFGZUjmss`, databas-samling `cars`, sidan `index.html`.
- Designen: artefakt `b933a086-aa3d-4232-97c4-6928a5421b43`, fil `project/Main.dc.html`.
  Den automatiska synken använder den senast publicerade designen i `data/design/Main.dc.html`
  (designändringar går ut först när användaren säger "publicera hemsidan").

Regler för vad som blir publikt (beslut 2026-12-07)
- Med: bilar som inte är sålda (`status != sold`) och inte "Ägs privat" (`private != true`).
- Per bil sparas i `data/review_src.json` endast: id, model, year, miles, color, interior, reg, vin, owners, description,
  listPrice, listCur, vat, status, private, coverFx, coverFy, cover, photos, lackRep, cond, spec.
- Aldrig med: buy, buyDate, buyer, costs, receipts, expected, notes, channel, source, planSale, sold, soldDate.
- PDF:en skapas med Collections egen buildPdf, utan avsnitten "Utförda åtgärder och kostnader" och "Kvitton";
  prisrutan visar bara "Pris i rapporten" (listPrice).

Inställningar (`data/settings.json`)
- `reviews_enabled`: false = länkarna till Grandurismo Review döljs och /review/* ger 404. Användaren säger till när de ska på.
- `gallery_enabled`: false = bildytan visar bilens status (t.ex. "Inkommande"). true = galleri per bil med omslagsbild
  och uppladdade bilder från Collection (ej skadebilder, `cat == "dmg"`). Bilderna kopieras från `data/blobs` till `assets/cars/<id>/`.

Steg
1. Läs `synced_at` i `data/review_src.json`. Fråga `cars` efter dokument med `updated > synced_at`.
   Inga träffar → klart, gör ingenting.
2. Annars: hämta alla dokument i `cars`, skriv om `data/review_src.json` enligt reglerna ovan, sätt `synced_at` till nu (UTC).
3. Filer som bilarna pekar på (cover, photos, lackRep, spec utan `data`): saknas `data/blobs/<id>.<ext>` → hämta med
   read_asset (max_bytes 4194304) från Collection och kopiera den sparade filen dit.
4. Hämta Collections `index.html` (read_file) till en temporär fil.
5. `python3 tools/render_reviews.py <collection.html> data/review_src.json data/blobs data /tmp/rev --dump`
   → nya texter i utrustning/fordonsdata som saknas i `data/translations_sv.json` översätts till svenska med BMW Sveriges
   terminologi (behåll koder, modellnamn och märken). Nya fritexter (description, `<grupp>Note` i cond, bildtexter) som saknas
   i `data/translations_en.json` översätts till brittisk engelska.
6. Kör utan `--dump` till `review/` (svenska) och `review/en/` (engelska). Ta bort PDF:er för bilar som inte längre är med.
7. `python3 tools/build_site.py data/design/Main.dc.html .`
8. Commit och push till `main` om något ändrats. Netlify publicerar automatiskt.
