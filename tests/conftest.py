import os
import sys
from pathlib import Path

# Die Tests importieren gold/, suche/ und ops/ direkt aus dem Repo.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Im 15-Minuten-Lauf laufen Tests vor den Bots. Was ein Test liest, darf nie im Ordner für den Abgleich landen.
os.environ.pop("POSITIONEN_ORDNER", None)
