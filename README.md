# Skulpturer i Göteborg

Sajten visar foton av skulpturer i ett galleri, en bok och på en karta. Texterna och
koordinaterna kommer från ett Google-kalkylark, "Skulpturer i Göteborg" i ägarens Google Drive.
Fotona ligger i det här repot.

## Ändra uppgifter

Ändra direkt i kalkylarket. Sajten uppdateras varje morgon, ungefär halv fem.

- Ändra inte rubrikerna på rad 1.
- Ändra inte `id`. Det är fotots filnamn utan `.jpg`.
- `koordinater` skrivs som `57.6908617, 11.9102734`. I Google Maps: högerklicka på platsen och
  klicka på siffrorna överst, så kopieras de.
- `wikipedia` är hela adressen, med `https://` först.
- Alla celler utom `id` och `visa` får vara tomma.

Alla som har länken kan läsa arket, även raderna för dolda skulpturer. Skriv inget privat där.

## Publicera direkt

1. Öppna [Actions > Deploy to GitHub Pages](https://github.com/joel-odlund/skulpturer/actions/workflows/pages.yml).
2. Klicka på **Run workflow** och sedan på den gröna knappen.
3. Vänta tills körningen har fått en grön bock. Ladda sedan om sajten.

## Dölja en skulptur

Kryssa ur rutan `visa` på skulpturens rad. Vid nästa publicering försvinner den från sajten,
och fotot går inte längre att nå där. Kryssa i rutan igen för att visa den.

Fotot finns ändå kvar i det här repot, som är publikt, och i dess historik. Att ta bort filen ur
repot räcker inte, eftersom den ligger kvar i historiken.

## Lägga till en skulptur

1. Lägg fotot i `webapp/public/photos/<id>.jpg`. Använd bara a-z, 0-9 och enkla bindestreck i
   `<id>`, till exempel `min-skulptur.jpg`.
2. Skapa miniatyrerna (kräver [uv](https://docs.astral.sh/uv/)):

   ```sh
   cd webapp
   uv run --script scripts/make_thumbnails.py
   ```

3. Checka in fotot och de två miniatyrerna i `webapp/public/thumbs/`, och pusha till `main`.
4. Lägg till en rad i kalkylarket med samma `id` och kryssa i `visa`.
5. [Publicera direkt](#publicera-direkt), eller vänta till nästa morgon.

Ta fotot före raden. En rad utan foto räknas som ett fel.

## Om något är fel i kalkylarket

Då stoppas publiceringen och den senaste versionen av sajten ligger kvar. Öppna den röda körningen
under [Actions](https://github.com/joel-odlund/skulpturer/actions/workflows/pages.yml). Där står
rad, id, vad som är fel och hur det rättas. Rätta i arket och publicera igen.

## Om de dagliga uppdateringarna slutar

GitHub stänger av schemalagda körningar i publika repon efter
[60 dagar utan aktivitet i repot](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).
Ändringar i kalkylarket sker utanför repot. Öppna workflowen under
[Actions](https://github.com/joel-odlund/skulpturer/actions/workflows/pages.yml) och klicka på
**Enable workflow** för att sätta på dem igen.

## Köra lokalt

Kalkylarkets CSV-adress ligger inte i repot. På GitHub är den hemligheten `SKULPTURER_SHEET_URL`,
och lokalt ligger den i `webapp/sheet-url.local`, som git ignorerar.

```sh
cd webapp
npm ci
npm run data   # hämtar kalkylarket till src/data/sculptures.json
npm run dev
```
