#!/usr/bin/env python3

import requests
import json
import uuid
from thefuzz import fuzz
import sys

class Connector:
    def __init__(self):
        self.access_token = "2__5meAaI5NGJA4HXIzr-xJV6VQeEQSd"
        self.product_dict = self.get_products()

    def get_products(self):
        resp = requests.get(
            "https://pos.svia.nl/api/products/",
            headers={
                "Host": "pos.svia.nl",
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:146.0) Gecko/20100101 Firefox/146.0",
                "Authorization": f"Bearer {self.access_token}",
            },
        )

        product_dict = {}
        for category in json.loads(resp.text)["categories"]:
            for product in category["products"]:
                product_dict[product["name"]] = product

        return product_dict

    def make_purchases(self, products: list[tuple[str, int]]):
        # Format the products into the structure the api expects
        formatted_products = [
            {"id": self.product_dict[name]['id'], "amount": amount}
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
                "Host": "pos.svia.nl",
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:146.0) Gecko/20100101 Firefox/146.0",
                "Authorization": f"Bearer {self.access_token}",
            },
            json=j,
        )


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

def main():
    # Get everything except the program name as a whole string
    argument_str = " ".join(sys.argv[1:])

    # Split on comma's to seperate different purchases
    purchase_strings = argument_str.split(",")

    connector = Connector()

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

        if product['score'] < 50:
            print(f"Couldn't find product: {purchase_str}")
            print("Exiting...")
            exit(1)

        purchases.append((product["product"]["name"], amount))

    # Calculate the amount we are spending and make sure the user agrees if the total is more than 5 euro
    amount_spending = sum(connector.product_dict[p]['price'] * num for p, num in purchases) / 100
    if amount_spending > 5.0:
        if not make_sure(amount_spending):
            print("Not purchasing...")
            exit(1)

    connector.make_purchases(purchases)


if __name__ == "__main__":
    main()
