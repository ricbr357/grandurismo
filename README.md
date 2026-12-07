# grandurismo.se

Statisk webbplats för Grandurismo. Byggs från designen i Claude och publiceras via Netlify.

- `index.html` – startsidan
- `tack.html` – visas efter att ett formulär skickats
- `assets/` – logotyp, toppbild och bilarna i kollektionen (`cars.json`)

Formulären hanteras av Netlify Forms (formulären "salj-din-bil" och "kontakta-oss").

## Så uppdateras sajten

1. Ändringar görs i designen "Grandurismo – hemsida (utkast)" i Claude.
2. Be Claude publicera: Claude hämtar designens `project/Main.dc.html` och kör
   `python3 tools/build_site.py Main.dc.html .` i det här repot.
3. Nya bilder från designen läggs i `assets/` och läggs till i `BLOBS` i `tools/build_site.py`.
4. Ändringen pushas till `main` – Netlify publicerar automatiskt inom någon minut.

## Bilar och Grandurismo Review

`data/cars.json` hämtas från Grandurismo Collection vid varje publicering (bilar som inte är sålda och inte "Ägs privat",
utan inköpspriser, kostnader eller reg.nr). Den styr bilarna på startsidan och skapar en Review-sida per bil i `review/`.
