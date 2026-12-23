"""Adapter für die Capital.com Open API (REST).

Doku: https://open-api.capital.com/
- Anmeldung: POST /session mit Header X-CAP-API-KEY, Login (`identifier`) und dem eigenen Passwort
  des API-Schlüssels. Die Antwort trägt die Tokens CST und X-SECURITY-TOKEN im Header, sie gelten
  10 Minuten nach der letzten Nutzung.
- Eine Order (POST /positions) liefert nur eine dealReference. Ob sie wirklich ausgeführt wurde,
  steht erst in GET /confirms/{dealReference}.
- Order- und Schließ-Aufrufe werden nie automatisch wiederholt, damit keine Position doppelt entsteht. Nur die
  Bestätigung (ein reines Lesen) fragt nach, wenn Capital.com die dealReference noch nicht kennt (siehe confirm),
  und die Anmeldung (POST und PUT /session) versucht es nach "Rate-Limit" noch einmal (siehe _sitzung).
- Mehrere Konten (Kirons Wunsch vom 03.11.2026: jeder Bot ein eigenes Demokonto): GET /accounts listet alle Konten
  des Logins, PUT /session {"accountId"} wechselt das aktive Konto dieser Sitzung. Orders, Positionen und
  Kontoaktivität gelten immer für das aktive Konto. Nach dem Login ist das bevorzugte Konto aktiv
  (`currentAccountId` in der Antwort).
"""

from __future__ import annotations

import contextlib
import json
import os
import random
import re
import time
from datetime import datetime
from pathlib import Path

import requests

# Nur die Adresse der Demokonten. Die des echten Kontos steht seit 22.12.2026 nicht mehr in diesem öffentlichen Repo:
# Kein Bot und kein Workflow kann sie mehr aus Versehen erreichen (Kritik zum Echtgeld-Konto, Punkte 1 und 6).
BASE_URLS = {
    "demo": "https://demo-api-capital.backend-capital.com/api/v1",
}


# Wartezeiten in Sekunden, bevor die Bestätigung nach 404 "error.not-found.dealReference" noch einmal gelesen wird
BESTAETIGUNG_WARTEN = (0.5, 1.0, 2.0, 3.0)


# Wartezeiten in Sekunden vor einem neuen Versuch, wenn POST oder PUT /session mit 429 "Rate-Limit" abgelehnt wird.
# Dazu kommt je Pause bis zu 0,5 s Zufall, damit zwei gleichzeitige Läufe nicht wieder in derselben Sekunde anfragen.
ANMELDUNG_WARTEN = (1.5, 3.0, 6.0)


# Was bei einer Ablehnung ohne Grund ins Log kommt (mit_grund)
ABLEHNUNG_FELDER = ("status", "dealStatus", "rejectReason", "errorCode", "epic", "size", "level")


class CapitalError(RuntimeError):
    pass


class CapitalRateLimit(CapitalError):
    """429 von Capital.com. Der Text bleibt "Rate-Limit erreicht für <Pfad>", Aufrufer prüfen ihn."""


def mit_grund(conf: dict) -> dict:
    """Die Bestätigung einer Order. Eine Ablehnung ohne "reason" bekommt dort als Text, was der Broker sonst sagt. Alle Bots
    schreiben "reason" ins Log: Am 21.12.2026 lehnte Capital.com zwei DAX-Orders ab (modell-indizes, scalp-de40), und im
    Log stand nur null. Repo und Logs sind öffentlich, darum nur feste Felder und keine langen Nummern."""
    if not isinstance(conf, dict) or str(conf.get("dealStatus") or "").upper() != "REJECTED" or conf.get("reason"):
        return conf
    sagt = {k: conf[k] for k in ABLEHNUNG_FELDER if conf.get(k) is not None}
    text = re.sub(r"\d{6,}", "***", json.dumps(sagt, ensure_ascii=False, default=str))
    return {**conf, "reason": f"ohne Grund: {text}"[:300]}


class CapitalClient:
    def __init__(
        self,
        api_key: str,
        identifier: str,
        password: str,
        environment: str = "demo",
        session: requests.Session | None = None,
        timeout: float = 20,
    ):
        if environment == "live":
            raise PermissionError("Live-Handel gibt es in diesem Repo nicht, nur Demokonten.")
        if environment not in BASE_URLS:
            raise ValueError(f"Unbekannte Umgebung {environment}")
        self.environment = environment
        self.base_url = BASE_URLS[environment]
        self.session = session or requests.Session()
        self.timeout = timeout
        self._login = {"identifier": identifier, "password": password, "encryptedPassword": False}
        self._api_key = api_key
        self._tokens: dict[str, str] = {}
        self.account_id: str | None = None       # aktives Konto dieser Sitzung

    def _request(self, method: str, path: str, **kwargs):
        headers = {**self._tokens, **kwargs.pop("headers", {})}
        response = self.session.request(method, self.base_url + path, headers=headers, timeout=self.timeout, **kwargs)
        if response.status_code == 429:
            raise CapitalRateLimit(f"Rate-Limit erreicht für {path}")
        if not response.ok:
            raise CapitalError(f"{method} {path} -> {response.status_code}: {response.text[:300]}")
        return response

    def _sitzung(self, method: str, **kwargs):
        """POST oder PUT /session. Capital.com nimmt je API-Schlüssel nur wenige Anmeldungen kurz hintereinander an.
        Seit dem 20.11.2026 melden sich in einem Lauf viele Bots nacheinander mit demselben Schlüssel an, und zweimal
        kam "Rate-Limit erreicht für /session" (welt-ausbruch4h mittags, Kunden-Stimmung 23:04 UTC). Eine Anmeldung
        oder ein Kontowechsel ändert beim Broker nichts, darum versucht es der Client nach einer Pause bis zu dreimal
        neu (zusammen höchstens 12 s). Andere Fehler und alle anderen Pfade werden nicht wiederholt."""
        for warten in (*ANMELDUNG_WARTEN, None):
            try:
                return self._request(method, "/session", **kwargs)
            except CapitalRateLimit:
                if warten is None:
                    raise
                time.sleep(warten + random.uniform(0, 0.5))

    def login(self) -> dict:
        response = self._sitzung("POST", json=self._login, headers={"X-CAP-API-KEY": self._api_key})
        cst, token = response.headers.get("CST"), response.headers.get("X-SECURITY-TOKEN")
        if not (cst and token):
            raise CapitalError("Anmeldung ohne CST oder X-SECURITY-TOKEN in der Antwort")
        self._tokens = {"CST": cst, "X-SECURITY-TOKEN": token}
        data = response.json()
        self.account_id = data.get("currentAccountId")
        return data

    def switch_account(self, account_id: str) -> None:
        """Macht `account_id` zum aktiven Konto dieser Sitzung (PUT /session). Tut nichts, wenn es schon aktiv ist:
        Capital.com lehnt den Wechsel auf das aktive Konto mit 400 ab. Neue Tokens in der Antwort gelten ab sofort."""
        if not account_id or account_id == self.account_id:
            return
        response = self._sitzung("PUT", json={"accountId": account_id})
        for key in ("CST", "X-SECURITY-TOKEN"):
            if response.headers.get(key):
                self._tokens[key] = response.headers[key]
        self.account_id = account_id

    def logout(self) -> None:
        self._request("DELETE", "/session")
        self._tokens = {}
        self.account_id = None

    def _get(self, path: str, **params) -> dict:
        return self._request("GET", path, params=params or None).json()

    def accounts(self) -> list[dict]:
        return self._get("/accounts").get("accounts", [])

    def positions(self) -> list[dict]:
        alle = self._get("/positions").get("positions", [])
        self._ablegen(alle)
        return alle

    def _ablegen(self, positionen: list[dict]) -> None:
        """Legt die gelesenen Positionen für den stündlichen Abgleich ab (suche/abgleich.py), eine Datei je Konto, die
        letzte Lesung zählt. Capital.com sperrt nach zu vielen Anmeldungen und Kontowechseln für Minuten ("Rate-Limit
        erreicht für /session", 22.12.2026), darum fragt der Abgleich nicht noch einmal nach, was ein Bot im selben Lauf
        schon gelesen hat. Nur mit POSITIONEN_ORDNER (setzt demo-bots.yml, ein Ordner außerhalb des Repos). Ein Fehler
        hier stört den Bot nie."""
        with contextlib.suppress(Exception):
            ordner = os.environ.get("POSITIONEN_ORDNER")
            if ordner and self.account_id and self.environment == "demo":
                Path(ordner).mkdir(parents=True, exist_ok=True)
                (Path(ordner) / f"{self.account_id}.json").write_text(
                    json.dumps({"zeit": time.time(), "positionen": positionen}), encoding="utf-8")

    def market(self, epic: str) -> dict:
        return self._get(f"/markets/{epic}")

    def prices(self, epic: str, resolution: str = "HOUR", max_bars: int = 1000) -> list[dict]:
        return self._get(f"/prices/{epic}", resolution=resolution, max=max_bars).get("prices", [])

    def activity(self, deal_id: str, since: datetime, until: datetime) -> list[dict]:
        """Kontoaktivität zu einem Deal, z. B. wenn der Stop beim Broker ausgelöst hat (nur lesen)."""
        fmt = "%Y-%m-%dT%H:%M:%S"
        params = {"dealId": deal_id, "detailed": "true", "from": since.strftime(fmt), "to": until.strftime(fmt)}
        return self._get("/history/activity", **params).get("activities", [])

    def confirm(self, deal_reference: str) -> dict:
        """GET /confirms/{dealReference}. Direkt nach der Order kennt Capital.com die Referenz manchmal noch nicht
        und antwortet 404 "error.not-found.dealReference", obwohl die Order ausgeführt ist. Vom 13. bis 18.11.2026
        geschah das fünfmal (Groß-Box, Pine K5, Pine TP3): Der Bot buchte "Order fehlgeschlagen", die Position lag
        ohne ihn beim Broker. Darum liest es bei genau diesem Fehler bis zu viermal nach (zusammen höchstens 6,5 s).
        Die Order selbst wird nie wiederholt.
        Lehnt der Broker ab und nennt keinen Grund im Feld "reason", steht dort die übrige Antwort (mit_grund)."""
        for warten in (*BESTAETIGUNG_WARTEN, None):
            try:
                return mit_grund(self._get(f"/confirms/{deal_reference}"))
            except CapitalError as err:
                if warten is None or "error.not-found.dealReference" not in str(err):
                    raise
                time.sleep(warten)

    def open_position(self, epic: str, direction: str, size: float, stop_level: float | None = None) -> dict:
        if direction not in ("BUY", "SELL"):
            raise ValueError(f"Richtung {direction} gibt es nicht")
        body = {"epic": epic, "direction": direction, "size": size, "guaranteedStop": False}
        if stop_level is not None:
            body["stopLevel"] = round(stop_level, 2)
        ref = self._request("POST", "/positions", json=body).json()["dealReference"]
        return self.confirm(ref)

    def close_position(self, deal_id: str) -> dict:
        ref = self._request("DELETE", f"/positions/{deal_id}").json()["dealReference"]
        return self.confirm(ref)
