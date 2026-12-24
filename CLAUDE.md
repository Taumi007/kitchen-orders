# Kitchen Orders

Home-Assistant-Integration (`custom_components/kitchen_orders`): Die Küche bestellt am Tablet Zutaten aus dem Keller, dort kommt ein Bon heraus. Oberfläche ohne Build-Schritt (ES-Module).

- Antworten auf Deutsch. Oberfläche deutsch, keine Emojis, nur SVG-Icons.
- Das Repo ist öffentlich: keine Angaben zu einem konkreten Lokal (Namen, IP-Adressen, Entitäten).
- Version steht in `manifest.json` und `const.py` (müssen gleich sein). Push auf `main` = Release; Versionen mit a/b/rc werden Vorabversionen. Vorerst nur Betas.
- Alles, was von außen kommt, wird in `engine.py` geprüft (auch Steuerzeichen: sie wären Druckerbefehle) und im Frontend mit `esc()` ausgegeben.
- Eine Bestellung darf nie still verloren gehen: Jeder Fehler bei der Ausgabe steht rot beim Bon in der Küche. Bestellungen haben eine ID vom Tablet, doppeltes Senden druckt nicht doppelt.

Tests: `pytest tests` und `node --test tests/*.mjs`
