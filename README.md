# Escáner de velas (envolvente alcista y estrella fugaz)

Una página tuya que se actualiza sola cada día hábil y muestra qué símbolos de tu lista
tuvieron una **envolvente alcista** o una **estrella fugaz** en la última vela cerrada.

## Cómo ponerlo a andar (gratis, desde GitHub)

1. Creá una cuenta en github.com si no tenés una.
2. Arriba a la derecha: **+ > New repository**. Nombre: `escaner-velas`. Elegí **Public** y tocá **Create repository**.
   (Para que la página sea gratis, el repositorio tiene que ser público. Tu lista de símbolos se va a poder ver.)
3. En el repositorio: **Add file > Upload files**. Arrastrá el contenido de esta carpeta
   (`scan.py`, `tickers.txt`, la carpeta `docs` y la carpeta `.github`) y tocá **Commit changes**.
   - Si la carpeta `.github` no se sube (es oculta), usá **Add file > Create new file**, escribí como nombre
     `.github/workflows/scan.yml` y pegá el contenido de ese archivo.
4. **Settings > Pages**: en *Source* elegí **Deploy from a branch**, rama **main**, carpeta **/docs**, y **Save**.
5. Pestaña **Actions**: si te lo pide, habilitá los workflows. Entrá a **Escaneo diario** y tocá
   **Run workflow**. En uno o dos minutos termina.
6. Tu página queda en `https://TU-USUARIO.github.io/escaner-velas/`. Guardala como favorito.

## Cambiar tu lista de símbolos

Editá `tickers.txt` en GitHub (ícono del lápiz): un símbolo por línea.
Por defecto usa la acción de EE.UU. que respalda cada CEDEAR. Para el CEDEAR en pesos agregá `.BA`
(por ejemplo `AAPL.BA`), aunque los datos pueden ser incompletos y las velas en pesos también reflejan el dólar.

## Cuándo se actualiza

De lunes a viernes a las 19:00 (hora de Argentina). También podés ejecutarlo a mano desde **Actions > Run workflow**.

## Límites

- Los datos vienen de Yahoo Finance mediante la librería `yfinance`, que no es oficial y puede fallar o demorarse.
- Las señales son de dónde mirar, no una recomendación de compra o venta.
- Si el escaneo deja de correr, ejecutalo a mano desde Actions.
