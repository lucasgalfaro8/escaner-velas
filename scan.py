"""Escaner diario de velas: envolvente alcista y estrella fugaz.

Lee los simbolos de tickers.txt, baja las velas diarias de Yahoo Finance
y escribe el resultado en docs/data.json para que lo muestre la pagina.
Las definiciones son las mismas del indicador de TradingView.
"""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).parent
MIN_RVOL = 1.2  # RVOL a partir del cual se considera volumen alto


def leer_simbolos(ruta):
    simbolos = []
    for linea in Path(ruta).read_text(encoding="utf-8").splitlines():
        linea = linea.split("#")[0].strip()
        if linea and linea.upper() not in simbolos:
            simbolos.append(linea.upper())
    return simbolos


def analizar(df):
    """Evalua la ultima vela cerrada de un DataFrame con Open, High, Low, Close, Volume."""
    df = df.dropna(subset=["Open", "High", "Low", "Close"]).copy()
    if len(df) < 25:
        return None
    o, h, l, c, v = (df[k].to_numpy(dtype=float) for k in ["Open", "High", "Low", "Close", "Volume"])
    i = len(df) - 1

    cuerpo = abs(c[i] - o[i])
    rango = h[i] - l[i]
    mecha_sup = h[i] - max(o[i], c[i])
    mecha_inf = min(o[i], c[i]) - l[i]
    cuerpo_prev = abs(c[i - 1] - o[i - 1])

    envolvente = bool(
        c[i] > o[i] and c[i - 1] < o[i - 1] and o[i] <= c[i - 1] and c[i] >= o[i - 1]
        and cuerpo > cuerpo_prev and c[i - 1] < c[i - 6]
    )
    estrella = bool(
        rango > 0 and cuerpo > 0 and mecha_sup >= 2 * cuerpo and mecha_inf <= cuerpo
        and h[i] >= h[i - 9:i + 1].max() and c[i - 1] > c[i - 6]
    )

    prom_vol = v[i - 20:i].mean()
    rvol = float(v[i] / prom_vol) if prom_vol and prom_vol > 0 else None
    cambio = float((c[i] / c[i - 1] - 1) * 100)

    patron = "Envolvente alcista" if envolvente else "Estrella fugaz" if estrella else None
    return {
        "date": df.index[-1].strftime("%Y-%m-%d"),
        "close": round(float(c[i]), 2),
        "change_pct": round(cambio, 2),
        "pattern": patron,
        "rvol": round(rvol, 2) if rvol is not None else None,
        "high_volume": bool(rvol is not None and rvol >= MIN_RVOL),
    }


def bajar(simbolo):
    import yfinance as yf

    df = yf.Ticker(simbolo).history(period="8mo", interval="1d", auto_adjust=False)
    if df is None or df.empty:
        return None
    df.index = pd.to_datetime(df.index).tz_localize(None)
    return df


def main():
    simbolos = leer_simbolos(RAIZ / "tickers.txt")
    items, errores = [], []
    for s in simbolos:
        try:
            df = bajar(s)
            res = analizar(df) if df is not None else None
        except Exception as e:  # un simbolo con problemas no frena a los demas
            print(f"{s}: error {e}", file=sys.stderr)
            res = None
        if res is None:
            errores.append(s)
        else:
            res["symbol"] = s
            items.append(res)
        time.sleep(0.4)

    items.sort(key=lambda x: (x["pattern"] is None, -(x["rvol"] or 0)))
    salida = {
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "asof": max((x["date"] for x in items), default=None),
        "total": len(simbolos),
        "con_senal": sum(1 for x in items if x["pattern"]),
        "items": items,
        "errors": errores,
    }
    (RAIZ / "docs").mkdir(exist_ok=True)
    (RAIZ / "docs" / "data.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(items)} analizados, {salida['con_senal']} con senal, {len(errores)} con error")


if __name__ == "__main__":
    main()
