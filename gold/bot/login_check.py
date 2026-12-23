"""Nur prüfen, ob Capital.com den Login am Demokonto annimmt: anmelden und sofort wieder abmelden. Keine Kurse, keine
Position, keine Order.

    python -m gold.bot.login_check demo

Bei 401 error.invalid.details passen Passwort oder E-Mail nicht zum Schlüssel, oder es gibt kein Demokonto. Das echte
Konto prüft dieses Programm nie: Repo und Logs sind öffentlich, dort stünde sonst, ob der Schlüssel auch echt passt.
"""

from __future__ import annotations

import os
import sys

from gold.bot.capital import CapitalClient, CapitalError
from gold.bot.runner import CRED_KEYS, clean_credentials


def check(client: CapitalClient) -> bool:
    try:
        client.login()
    except CapitalError as err:
        print(f"{client.environment}: Login abgelehnt ({err})")
        return False
    client.logout()
    print(f"{client.environment}: Login klappt, gleich wieder abgemeldet")
    return True


def main(argv: list[str]) -> int:
    environment = argv[0] if argv else "demo"
    if environment != "demo":
        print(f"Unbekannte Umgebung {environment}, nur demo")
        return 2
    creds = clean_credentials({k: os.environ.get(k, "") for k in CRED_KEYS})
    if not all(creds):
        print("Keine Capital.com-Zugangsdaten in der Umgebung")
        return 2
    # Nur für diesen einen Login; der Client wird nirgends weitergegeben, Order-Aufrufe gibt es hier nicht.
    client = CapitalClient(*creds, environment="demo")
    return 0 if check(client) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
