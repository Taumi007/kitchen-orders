# Kitchen Orders

Die Küche bestellt am Tablet Zutaten aus dem Keller, unten kommt ein Bon heraus. Ware und Bon fahren mit dem Lift nach oben, die Küche hakt ab, was angekommen ist.

**Beta.** Der Ausdruck ist bisher nur mit einem simulierten Drucker getestet.

![Panel in der Küche](docs/panel.png)

- **Bestellen:** Zutaten nach Kategorien antippen, mehrfach für größere Mengen. Was schon bestellt ist, wird mit „unterwegs“ markiert. Anderes lässt sich eintippen.
- **Bon:** auf einem Epson TM-T88V (ESC/POS, 80 mm, Netzwerk), als Nachricht aufs Handy oder beides. Kommt der Bon nicht heraus (kein Papier, Deckel offen, Drucker aus), sieht das die Küche sofort und kann nochmal drucken.
- **Kontrolle:** Positionen abhaken, auch Teilmengen. Fehlendes wird mit einem Tippen nachbestellt und kommt als neuer Bon.
  Wer das nicht braucht, schaltet die Kontrolle in den Einstellungen aus.
- **Erledigt:** abgeschlossene Bestellungen der letzten 7 Tage mit dem, was gefehlt hat.

## Installation

1. In HACS unter „Benutzerdefinierte Repositories“ `https://github.com/Taumi007/kitchen-orders` als Integration hinzufügen.
2. „Kitchen Orders“ herunterladen (Vorabversion auswählen) und Home Assistant neu starten.
3. Einstellungen → Geräte & Dienste → Integration hinzufügen → Kitchen Orders.
4. Im Panel unter „Einstellungen“ Handy oder Drucker auswählen und einen Testbon senden.

Bestellen kann jeder Benutzer, die Einstellungen sehen nur Administratoren.

## Drucker

Der Drucker braucht eine Netzwerkschnittstelle (Ethernet oder WLAN) und eine feste IP-Adresse. Über USB oder seriell geht es nicht. Port ist normalerweise 9100.

## Automationen

Der Sensor „Offene Bestellungen“ zeigt, auf wie viele Bestellungen die Küche noch wartet.
