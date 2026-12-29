"""Validation and pure logic. Everything that comes from outside goes through here."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol


def _text(limit: int, required: bool = False):
    def check(value: Any) -> str:
        if not isinstance(value, str):
            raise vol.Invalid("Text erwartet")
        # control characters would be commands for the printer
        value = " ".join(re.sub(r"[\x00-\x1f\x7f-\x9f]", " ", value).split())
        if len(value) > limit:
            raise vol.Invalid(f"höchstens {limit} Zeichen")
        if required and not value:
            raise vol.Invalid("darf nicht leer sein")
        return value
    return check


COUNT = vol.All(int, vol.Range(min=1, max=99))
NAME = _text(40, True)

LINES = vol.All([vol.Schema({vol.Required("cat"): _text(40), vol.Required("name"): NAME, vol.Required("n"): COUNT})],
                vol.Length(min=1, max=100))
ORDER_ID = vol.All(str, vol.Match(r"^[A-Za-z0-9-]{8,64}$"))


def _unique(names: list[str]) -> list[str]:
    return list(dict.fromkeys(names))


CONFIG = vol.Schema({
    vol.Required("rev", default=0): int,
    vol.Required("catalog"): vol.All([vol.Schema({
        vol.Required("name"): NAME, vol.Required("items"): vol.All([NAME], vol.Length(max=200), _unique),
    })], vol.Length(min=1, max=20)),
    vol.Required("notify", default=""): vol.Match(r"^([a-z0-9_]+)?$"),
    vol.Required("host", default=""): vol.Match(r"^[A-Za-z0-9.:-]{0,253}$"),
    vol.Required("port", default=9100): vol.All(int, vol.Range(min=1, max=65535)),
    vol.Required("check", default=True): bool,  # the kitchen ticks off what came up
})

DEFAULT_CATALOG = {
    "Pizza": "Griffiges Mehl,Pizzakäse,Spargel,Sardellen,Thunfisch,Ananas,Pizzasauce,Salami,Schinken,Champignon,"
             "Pfefferoni,Oliven,Zwiebel,Pommes",
    "Salate": "Ruccola,Mais,Parmaschinken,Salometti,Gurken,Mozzarella,Kartoffelsalat,Paprika Tricolore,Tomaten,"
              "Paprika Rot,Lolosalat,Krautsalat,Karottensalat,Tortellini,Gnocchi,Oregano,Petersilie,Basilikum,Olivenöl,"
              "Aceto Balsamico,Crema Aceto,Salatdressing,Cocktailsauce,Hamburgersauce",
    "Tiefkühl": "Shrimps,Meeresfrüchte,Kroketten,Erbsen,Grüne Muscheln,Kräuterbutter,Scampi klein mit Schale,"
                "Scampi groß mit Schale,Kalbsleber,Gulasch,Linguini,Canneloni",
    "Verpackungen": "Pizzakarton Groß,Pizzakarton Klein,Pizzakarton Calzone,Aluschale,Aluschale Deckel,Mikroschale,"
                    "Mikroschale Deckel,Papiersäcke",
}


def default_config() -> dict[str, Any]:
    return CONFIG({"catalog": [{"name": k, "items": v.split(",")} for k, v in DEFAULT_CATALOG.items()]})


def missing(order: dict[str, Any]) -> list[dict[str, Any]]:
    """Lines that did not come up (or not all of it), as lines of a new order."""
    return [{"cat": li["cat"], "name": li["name"], "n": li["n"] - li["got"]} for li in order["lines"] if li["got"] < li["n"]]


def grouped(order: dict[str, Any]) -> list[tuple[str, list[dict[str, Any]]]]:
    """Lines by category, so nobody has to walk to the freezer twice."""
    groups: dict[str, list[dict[str, Any]]] = {}
    for line in order["lines"]:
        groups.setdefault(line["cat"], []).append(line)
    return list(groups.items())
