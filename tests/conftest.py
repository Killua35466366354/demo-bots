import os
import sys
from pathlib import Path

# Die Tests importieren gold/, suche/ und ops/ direkt aus dem Repo.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Im 15-Minuten-Lauf laufen Tests vor den Bots. Was ein Test liest, darf nie im Ordner für den Abgleich landen.
os.environ.pop("POSITIONEN_ORDNER", None)

# Die Bots des Laufs teilen sich eine Anmeldung über diese Datei. Ein Test darf sie ihnen nie wegnehmen.
os.environ.pop("CAPITAL_SITZUNG", None)

# In den Bot-Läufen stehen beim Testen die echten Zugangsdaten in der Umgebung, im PR-Check stehen dort keine. Mit erfundenen
# tut ein Test an beiden Orten dasselbe, und keiner meldet sich je echt an.
for _name in ("CAPITAL_API_KEY", "CAPITAL_IDENTIFIER", "CAPITAL_API_PASSWORD"):
    os.environ[_name] = "erfunden"
