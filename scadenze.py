"""Command-line tool to keep track of food expiration dates.

The tool stores the food inventory on disk (``inventory.json``) so that
information entered in one session is still available in the next run.

Features
--------
* Add an item either by providing a known barcode or by entering the
  product name manually.
* List all saved items sorted by expiration date.
* Suggest recipes that use the items that are about to expire.

Example usage
-------------

.. code-block:: bash

   # Add an item using a known barcode.
   python scadenze.py add --barcode 8000500310427 --expires 2024-05-01

   # Add an item by typing the product name.
   python scadenze.py add --name "Yogurt greco" --expires 2024-04-26

   # List the current inventory.
   python scadenze.py list

   # See recipe ideas for soon-to-expire products.
   python scadenze.py recipes

The script is intentionally dependency-free so it can run in most Python
environments.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, asdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, Iterable, List, Optional


# ---------------------------------------------------------------------------
# Storage utilities
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
INVENTORY_PATH = BASE_DIR / "inventory.json"


def _ensure_inventory_file() -> None:
    """Create the inventory file if it does not already exist."""

    if not INVENTORY_PATH.exists():
        INVENTORY_PATH.write_text("[]", encoding="utf-8")


def load_inventory() -> List["InventoryItem"]:
    """Return the current inventory from disk."""

    _ensure_inventory_file()
    data = json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))
    return [InventoryItem(**item) for item in data]


def save_inventory(items: Iterable["InventoryItem"]) -> None:
    """Persist the provided items to disk."""

    payload = [asdict(item) for item in items]
    INVENTORY_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Domain model
# ---------------------------------------------------------------------------


@dataclass
class InventoryItem:
    """Represents a single entry in the inventory."""

    name: str
    barcode: Optional[str]
    expires: str  # stored as ISO string (YYYY-MM-DD)

    @property
    def expiration_date(self) -> date:
        return datetime.strptime(self.expires, "%Y-%m-%d").date()


class BarcodeCatalog:
    """Simple in-memory catalogue of known barcodes."""

    def __init__(self) -> None:
        self._map: Dict[str, str] = {
            # The catalogue can be extended easily; these examples cover common Italian products.
            "8000500310427": "Latte intero",
            "8008698010020": "Passata di pomodoro",
            "8000500313381": "Mozzarella",
            "8002295001610": "Pasta di semola",
            "8005415001230": "Tonno sott'olio",
        }

    def lookup(self, barcode: str) -> Optional[str]:
        return self._map.get(barcode)


# ---------------------------------------------------------------------------
# Recipe engine
# ---------------------------------------------------------------------------


class RecipeSuggester:
    """Provide recipe ideas for ingredients that are about to expire."""

    def __init__(self) -> None:
        self._recipes: List[Dict[str, object]] = [
            {
                "name": "Pasta al tonno",
                "ingredients": {"Pasta di semola", "Tonno sott'olio", "Passata di pomodoro"},
                "idea": "Saltare tonno e passata in padella e condire la pasta per un piatto veloce.",
            },
            {
                "name": "Insalata caprese",
                "ingredients": {"Mozzarella", "Pomodoro", "Basilico"},
                "idea": "Affettare mozzarella e pomodori, condire con olio, sale e basilico fresco.",
            },
            {
                "name": "Yogurt con frutta",
                "ingredients": {"Yogurt", "Frutta fresca"},
                "idea": "Servire lo yogurt con frutta di stagione e un filo di miele.",
            },
            {
                "name": "Zuppa di pomodoro",
                "ingredients": {"Passata di pomodoro", "Brodo vegetale"},
                "idea": "Cuocere la passata con brodo e crostini per una zuppa leggera.",
            },
        ]

    def suggest(self, available: Iterable[str]) -> List[Dict[str, str]]:
        """Return recipes that can be prepared with the available ingredients."""

        available_set = set(available)
        suggestions = []
        for recipe in self._recipes:
            if recipe["ingredients"].issubset(available_set):
                suggestions.append({"name": recipe["name"], "idea": recipe["idea"]})
        return suggestions


# ---------------------------------------------------------------------------
# CLI commands
# ---------------------------------------------------------------------------


def add_item(args: argparse.Namespace, catalog: BarcodeCatalog) -> None:
    inventory = load_inventory()

    product_name: Optional[str] = None
    if args.barcode:
        product_name = catalog.lookup(args.barcode)
        if product_name is None:
            print("Codice a barre non riconosciuto. Inserire il nome del prodotto:")
            product_name = input("> ").strip()
    elif args.name:
        product_name = args.name

    if not product_name:
        raise SystemExit("È necessario specificare un nome prodotto o un codice a barre valido.")

    try:
        expires = datetime.strptime(args.expires, "%Y-%m-%d").date()
    except ValueError as exc:  # pragma: no cover - simple validation
        raise SystemExit("La data di scadenza deve essere nel formato YYYY-MM-DD.") from exc

    item = InventoryItem(name=product_name, barcode=args.barcode, expires=expires.isoformat())
    inventory.append(item)
    save_inventory(inventory)
    print(f"Aggiunto {item.name} con scadenza {item.expires}.")


def list_items(_: argparse.Namespace) -> None:
    inventory = sorted(load_inventory(), key=lambda item: item.expiration_date)
    if not inventory:
        print("Nessun elemento in dispensa. Aggiungi il primo prodotto con il comando 'add'.")
        return

    print("Inventario attuale:\n")
    for item in inventory:
        barcode = item.barcode or "-"
        print(f"• {item.name:20s} | Scadenza: {item.expires} | Barcode: {barcode}")


def suggest_recipes(args: argparse.Namespace, suggester: RecipeSuggester) -> None:
    inventory = load_inventory()
    if not inventory:
        print("Nessun ingrediente salvato. Aggiungi prodotti per ottenere suggerimenti.")
        return

    threshold_days = args.days
    today = date.today()
    expiring = [item for item in inventory if item.expiration_date <= today + timedelta(days=threshold_days)]

    if not expiring:
        print("Nessun prodotto in scadenza nell'intervallo selezionato.")
        return

    expiring_names = {item.name for item in expiring}
    suggestions = suggester.suggest(expiring_names)

    print("Prodotti in scadenza:")
    for item in sorted(expiring, key=lambda i: i.expiration_date):
        print(f"- {item.name} (scade il {item.expires})")

    if suggestions:
        print("\nRicette consigliate:")
        for recipe in suggestions:
            print(f"• {recipe['name']}: {recipe['idea']}")
    else:
        print("\nNessuna ricetta corrisponde esattamente agli ingredienti in scadenza.")
        print("Puoi comunque cercare idee combinando più ingredienti o aggiungendo nuovi prodotti.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Gestisci le scadenze del cibo in frigo o dispensa.")
    subparsers = parser.add_subparsers(dest="command")

    add_parser = subparsers.add_parser("add", help="Aggiungi un nuovo prodotto")
    add_parser.add_argument("--barcode", help="Codice a barre del prodotto", default=None)
    add_parser.add_argument("--name", help="Nome del prodotto (se il barcode non è disponibile)", default=None)
    add_parser.add_argument("--expires", required=True, help="Data di scadenza in formato YYYY-MM-DD")
    add_parser.set_defaults(func="add")

    list_parser = subparsers.add_parser("list", help="Mostra l'inventario ordinato per scadenza")
    list_parser.set_defaults(func="list")

    recipes_parser = subparsers.add_parser("recipes", help="Suggerisci ricette basate sugli alimenti in scadenza")
    recipes_parser.add_argument(
        "--days",
        type=int,
        default=3,
        help="Considera prodotti che scadono entro questo numero di giorni (default: 3)",
    )
    recipes_parser.set_defaults(func="recipes")

    return parser


def main(argv: Optional[List[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return

    catalog = BarcodeCatalog()
    suggester = RecipeSuggester()

    if args.func == "add":
        add_item(args, catalog)
    elif args.func == "list":
        list_items(args)
    elif args.func == "recipes":
        suggest_recipes(args, suggester)
    else:  # pragma: no cover - argparse guarantee
        parser.print_help()


if __name__ == "__main__":  # pragma: no cover - script entry point
    main()

