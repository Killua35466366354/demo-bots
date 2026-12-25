"""Die laufenden Bots mit demselben Maß wie die Ideen: Vorwissen aus allen Jahren und die echten Demo-Trades zusammen.

    python -m werkstatt.bots

Nur Auskunft. Sie sagt der KI und dem Bot-Rat, welchem Bot man wie sehr trauen kann und wo sich eine Anpassung als Zwilling lohnt. Die Urteile
über laufende Bots stehen weiter in ihren eigenen Regeldateien, und kein Bot wird hierüber geändert oder abgeschaltet.
"""
from __future__ import annotations

import json
import pathlib

import pandas as pd

from werkstatt import speicher, vertrauen

VORWISSEN = pathlib.Path(__file__).with_name("bots_vorwissen.json")


def tabelle(trades: pd.DataFrame, vorwissen: dict | None = None) -> pd.DataFrame:
    """Je Bot, wie sicher er über null liegt, vor Demo und jetzt. `ab` nennt Bots, deren Regel sich geändert hat, dann zählt erst danach."""
    v = vorwissen or json.loads(VORWISSEN.read_text(encoding="utf-8"))
    z = []
    for name, b in v["bots"].items():
        t = trades[(trades.bot == name) & trades.r.notna()]
        t = t[t.ein >= pd.Timestamp(v["ab"].get(name, "2000-01-01"))]
        vor = {"vorher": b["vorteil"], "gewicht": b["gewicht"]}
        neu = float(t.r.mean()) / b["streuung"] if len(t) else 0.0
        jetzt = vertrauen.vertrauen(**vor, trades=len(t), neu=neu)
        z.append({"bot": name, "sicher_vorher": vertrauen.vertrauen(**vor)["sicher"], "demo_trades": len(t), "demo_r": float(t.r.sum()),
                  "sicher_jetzt": jetzt["sicher"], "r_je_trade": jetzt["erwartet"] * b["streuung"], "gewicht_demo": jetzt["gewicht_neu"]})
    return pd.DataFrame(z).sort_values("sicher_jetzt", ascending=False, ignore_index=True)


def als_text(d: pd.DataFrame) -> str:
    z = ["| Bot | sicher über null, vor Demo | Demo-Trades | R auf Demo | sicher über null, jetzt | erwartet je Trade |", "|---|---|---|---|---|---|"]
    z += [f"| {a.bot} | {a.sicher_vorher:.0%} | {a.demo_trades} | {a.demo_r:+.1f} | {a.sicher_jetzt:.0%} | {a.r_je_trade:+.3f} R |" for a in d.itertuples()]
    return "\n".join(z) + "\n"


def main() -> None:
    print(als_text(tabelle(speicher.lies_trades(speicher.ROOT / "journal"))))


if __name__ == "__main__":
    main()
