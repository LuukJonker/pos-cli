#!/usr/bin/env python3

import requests
import json
import uuid
from thefuzz import fuzz
import sys
from rich.table import Table
from rich.console import Console
from rich.prompt import Prompt
from datetime import datetime
import appdirs
from pathlib import Path
from pydantic import BaseModel


storage_dir = Path(appdirs.user_data_dir("pos-cli"))
storage_dir.mkdir(parents=True, exist_ok=True)
persistent_storage_path = storage_dir / "persistent.json"


console = Console()


class PersistentStorage(BaseModel):
    access_token: str = ""
    session_key: str = ""

    @classmethod
    def load(cls):
        if persistent_storage_path.exists():
            try:
                with open(persistent_storage_path, "r") as f:
                    data = json.load(f)
                return cls(**data)
            except (json.JSONDecodeError, KeyError):
                return cls()
        return cls()

    def __setattr__(self, name, value):
        super().__setattr__(name, value)

        with open(persistent_storage_path, "w") as f:
            f.write(self.model_dump_json())


class Connector:
    def __init__(self):
        self.storage = PersistentStorage.load()

        if self.storage.session_key == "":
            self.new_access_token()

        self.product_dict = {}

    def _get(self, endpoint: str, retried: bool = False) -> str:
        resp = requests.get(
            f"https://pos.svia.nl/{endpoint}",
            headers={
                "Authorization": f"Bearer {self.storage.access_token}",
            },
        )

        if resp.status_code in [401, 403] and not retried:
            self.new_access_token()
            return self._get(endpoint, retried=True)

        resp.raise_for_status()

        return resp.text

    def new_access_token(self):
        if not self.storage.session_key:
            self.storage.session_key = Prompt.ask(
                "[bold cyan]>[/bold cyan] Please enter your session key"
            )

        with console.status("Generating new access token...", spinner="dots"):
            resp = requests.get(
                "https://svia.nl/oauth/authorize?response_type=code&client_id=pos&redirect_uri=https://pos.svia.nl/login/callback&scope=user",
                headers={"Cookie": f"session={self.storage.session_key}"},
                allow_redirects=False,
            )

            code = resp.headers["location"].split("code=")[1]

            new_cookie_str = resp.headers["Set-Cookie"]
            session_index = new_cookie_str.index("session=") + len("session=")
            self.storage.session_key = new_cookie_str[
                session_index : new_cookie_str.index(";", session_index)
            ]

            resp = requests.post(
                "https://pos.svia.nl/api/login/oauth/viaduct/", json={"code": code}
            )

            self.storage.access_token = json.loads(resp.text)["access_token"]

        console.print(
            "[bold green]✔ Successfully generated new access token![/bold green]"
        )

    def load_products(self):
        resp = self._get("api/products/")

        product_dict = {}
        for category in json.loads(resp)["categories"]:
            for product in category["products"]:
                product_dict[product["name"]] = product

        self.product_dict = product_dict

    def make_purchases(self, products: list[tuple[str, int]]):
        # Format the products into the structure the api expects
        formatted_products = [
            {"id": self.product_dict[name]["id"], "amount": amount}
            for name, amount in products
        ]

        j = {
            "account_id": None,
            "cardSecret": None,
            "nonce": str(uuid.uuid4()),  # use 4 so no data is leaked
            "pin": None,
            "products": formatted_products,
            "reason": None,
            "upgrade_account_id": None,
            "upgrade_amount": None,
        }

        requests.post(
            "https://pos.svia.nl/api/checkout/account/self/",
            headers={
                "Authorization": f"Bearer {self.storage.access_token}",
            },
            json=j,
        )

    def transactions(self, num: int = 15):
        resp = self._get(f"api/transactions/?perPage={num}&page=1")

        transactions = []

        for item in json.loads(resp).get("items", []):
            # Check if deleted
            if item.get("deletedAt", "not none") is not None:
                continue

            date_str = (
                datetime.fromisoformat(item["createdAt"])
                .astimezone()
                .strftime("%a %d/%m/%Y %H:%M")
            )

            products = []
            price = 0

            for order in item["orders"]:
                # Not a real order
                if order.get("product") is None:
                    continue

                products.append(order["product"]["name"])
                price -= order["price"]

            if len(products) != 0:
                transactions.append(
                    (date_str, ", ".join(products), f"€{price / 100:.2f}")
                )

        return transactions


def query_search(query: str, items: dict):
    results = []

    for name, data in items.items():
        score = fuzz.token_set_ratio(query, name)

        results.append({"score": score, "product": data})

    results.sort(key=lambda r: r["score"], reverse=True)
    return results


def make_sure(amount: float) -> bool:
    while True:
        ans = input(f"Are you sure you wanna purchase €{amount} of items? (y/n)")

        if ans == "y":
            return True
        elif ans == "n":
            return False


def print_transactions(transactions: list):
    table = Table()

    # Add the columns
    table.add_column("Date", justify="left", no_wrap=True, highlight=True)
    table.add_column("Producs")
    table.add_column("Price", justify="right", style="green", highlight=True)

    # Add the rows
    for transaction in transactions:
        table.add_row(*transaction)

    console.print(table)


def main(with_new_accesstoken=False):
    connector = Connector()

    if with_new_accesstoken:
        connector.new_access_token()

    if "--show" in sys.argv:
        with console.status("Loading transactions..."):
            print_transactions(connector.transactions())

        return

    # Load the products now that it isn't only showing transactions.
    connector.load_products()

    # Get everything except the program name as a whole string
    argument_str = " ".join(sys.argv[1:])

    # Split on comma's to seperate different purchases
    purchase_strings = argument_str.split(",")

    purchases: list[tuple[str, int]] = []
    for purchase_str in purchase_strings:
        # Remove whitespace around string
        purchase_str = purchase_str.strip()
        amount = 1

        # Check and parse for the multiplier
        potential_multiplier = purchase_str[: purchase_str.find(" ")]
        if potential_multiplier.isdigit():
            amount = int(potential_multiplier)
            purchase_str = purchase_str[purchase_str.find(" ") + 1 :]

        product = query_search(purchase_str, connector.product_dict)[0]

        if product["score"] < 50:
            print(f"Couldn't find product: {purchase_str}")
            print("Exiting...")
            exit(1)

        purchases.append((product["product"]["name"], amount))

    # Calculate the amount we are spending and make sure the user agrees if the total is more than 5 euro
    amount_spending = (
        sum(connector.product_dict[p]["price"] * num for p, num in purchases) / 100
    )
    if amount_spending > 5.0:
        if not make_sure(amount_spending):
            print("Not purchasing...")
            exit(1)

    connector.make_purchases(purchases)


if __name__ == "__main__":
    main()
