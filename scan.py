"""Escaner multi-temporal de velas: Semana 4, Semana 3, Semana 2 y Ultima vela diaria.

Lee los simbolos de tickers.txt, descarga velas diarias y semanales de Yahoo Finance,
detecta patrones alcistas y bajistas (incluyendo caidas fuertes con cuerpo/volumen)
y guarda los resultados en docs/data.json.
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


def evaluar_vela(o, h, l, c, v, i, es_semanal=False):
    """Evalua una vela especifica (indice i) dentro de arrays numpy OHLCV."""
    if i < 10:
        return {"pattern": None, "dir": None, "pct": 0.0, "date": ""}

    cuerpo = abs(c[i] - o[i])
    rango = h[i] - l[i]
    mecha_sup = h[i] - max(o[i], c[i])
    mecha_inf = min(o[i], c[i]) - l[i]
    cuerpo_prev = abs(c[i - 1] - o[i - 1])
    cambio = float((c[i] / c[i - 1] - 1) * 100) if c[i - 1] != 0 else 0.0

    # --- PATRONES ALCISTAS ---
    env_alcista = bool(
        c[i] > o[i] and c[i - 1] < o[i - 1]
        and o[i] <= c[i - 1] and c[i] >= o[i - 1]
        and cuerpo > cuerpo_prev and c[i - 1] < c[i - 5]
    )
    martillo = bool(
        rango > 0 and cuerpo > 0
        and mecha_inf >= 2 * cuerpo and mecha_sup <= 0.5 * cuerpo
        and l[i] <= l[i - 6:i + 1].min() and c[i - 1] < c[i - 5]
    )

    # --- PATRONES BAJISTAS ---
    env_bajista = bool(
        c[i] < o[i] and c[i - 1] > o[i - 1]
        and o[i] >= c[i - 1] and c[i] <= o[i - 1]
        and cuerpo > cuerpo_prev and c[i - 1] > c[i - 5]
    )
    estrella_fugaz = bool(
        rango > 0 and cuerpo > 0
        and mecha_sup >= 2 * cuerpo and mecha_inf <= 0.5 * cuerpo
        and h[i] >= h[i - 6:i + 1].max() and c[i - 1] > c[i - 5]
    )

    # Caida fuerte / ruptura bajista (captura movimientos como NVDA sin patron clasico)
    umbral_caida = -4.0 if es_semanal else -2.5
    cierre_en_minimos = rango > 0 and (c[i] - l[i]) / rango <= 0.25
    rompe_min_prev = c[i] < l[i - 1] and c[i] < o[i]
    caida_fuerte = bool(
        cambio <= umbral_caida and cierre_en_minimos and rompe_min_prev
    )

    if env_alcista:
        patron, direccion = "Envolvente alcista", "up"
    elif martillo:
        patron, direccion = "Martillo", "up"
    elif env_bajista:
        patron, direccion = "Envolvente bajista", "down"
    elif estrella_fugaz:
        patron, direccion = "Estrella fugaz", "down"
    elif caida_fuerte:
        patron, direccion = "Caída fuerte", "down"
    else:
        patron, direccion = None, None

    return {
        "pattern": patron,
        "dir": direccion,
        "pct": round(cambio, 2),
    }


def analizar_activo(df_d, df_w):
    """Combina las ultimas 3 semanas cerradas/en curso (Sem 4, Sem 3, Sem 2) + Ultima vela diaria."""
    df_d = df_d.dropna(subset=["Open", "High", "Low", "Close"]).copy()
    df_w = df_w.dropna(subset=["Open", "High", "Low", "Close"]).copy()
    if len(df_d) < 25 or len(df_w) < 15:
        return None

    # Diario (ultima vela)
    od, hd, ld, cd, vd = (df_d[k].to_numpy(dtype=float) for k in ["Open", "High", "Low", "Close", "Volume"])
    id_last = len(df_d) - 1
    ult_vela = evaluar_vela(od, hd, ld, cd, vd, id_last, es_semanal=False)
    ult_vela["date"] = df_d.index[-1].strftime("%Y-%m-%d")

    prom_vol = vd[id_last - 20:id_last].mean()
    rvol = float(vd[id_last] / prom_vol) if prom_vol and prom_vol > 0 else None

    # Semanal (Semana 4 = -4, Semana 3 = -3, Semana 2 = -2; -1 es la semana en curso que se refleja en ultima vela)
    ow, hw, lw, cw, vw = (df_w[k].to_numpy(dtype=float) for k in ["Open", "High", "Low", "Close", "Volume"])
    nw = len(df_w)

    sem4 = evaluar_vela(ow, hw, lw, cw, vw, nw - 4, es_semanal=True)
    sem4["date"] = df_w.index[-4].strftime("%d/%m")

    sem3 = evaluar_vela(ow, hw, lw, cw, vw, nw - 3, es_semanal=True)
    sem3["date"] = df_w.index[-3].strftime("%d/%m")

    sem2 = evaluar_vela(ow, hw, lw, cw, vw, nw - 2, es_semanal=True)
    sem2["date"] = df_w.index[-2].strftime("%d/%m")

    tiene_alguna_senal = any(x["pattern"] is not None for x in [sem4, sem3, sem2, ult_vela])

    return {
        "date": ult_vela["date"],
        "close": round(float(cd[id_last]), 2),
        "change_pct": ult_vela["pct"],
        "rvol": round(rvol, 2) if rvol is not None else None,
        "high_volume": bool(rvol is not None and rvol >= MIN_RVOL),
        "has_signal": tiene_alguna_senal,
        "has_last_signal": ult_vela["pattern"] is not None,
        "sem4": sem4,
        "sem3": sem3,
        "sem2": sem2,
        "ultima": ult_vela,
    }


def bajar(simbolo):
    import yfinance as yf

    tk = yf.Ticker(simbolo)
    df_d = tk.history(period="6mo", interval="1d", auto_adjust=False)
    df_w = tk.history(period="1y", interval="1wk", auto_adjust=False)
    if df_d is None or df_d.empty or df_w is None or df_w.empty:
        return None
    df_d.index = pd.to_datetime(df_d.index).tz_localize(None)
    df_w.index = pd.to_datetime(df_w.index).tz_localize(None)
    return df_d, df_w


def main():
    simbolos = leer_simbolos(RAIZ / "tickers.txt")
    items, errores = [], []
    for s in simbolos:
        try:
            datos = bajar(s)
            res = analizar_activo(*datos) if datos is not None else None
        except Exception as e:
            print(f"{s}: error {e}", file=sys.stderr)
            res = None
        if res is None:
            errores.append(s)
        else:
            res["symbol"] = s
            items.append(res)
        time.sleep(0.4)

    # Ordena primero los que tienen senal en la ultima vela, luego los que tienen senal semanal, y por RVOL
    items.sort(key=lambda x: (not x["has_last_signal"], not x["has_signal"], -(x["rvol"] or 0)))

    salida = {
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "asof": max((x["date"] for x in items), default=None),
        "total": len(simbolos),
        "con_senal": sum(1 for x in items if x["has_last_signal"]),
        "con_senal_4t": sum(1 for x in items if x["has_signal"]),
        "items": items,
        "errors": errores,
    }
    (RAIZ / "docs").mkdir(exist_ok=True)
    (RAIZ / "docs" / "data.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(items)} analizados, {salida['con_senal']} en ultima vela, {salida['con_senal_4t']} en 4 tiempos, {len(errores)} con error")


if __name__ == "__main__":
    main()
