"""Repair the client names of a list of orders with the official list of clients."""

import samebut

clients = ["Boulangerie Martin", "Café de la Gare", "Garage Lopez"]
orders = [
    {"client": "boulangerie martin ", "total": 120},
    {"client": "Cafe de la Gare", "total": 45},
    {"client": "Garage Lopes", "total": 300},
    {"client": "Fleurs du Lac", "total": 80},
]

found = samebut.match([order["client"] for order in orders], clients)
print(found)

names = found.translation()
for order in orders:
    order["client"] = names.get(order["client"], order["client"])
print()
print(*orders, sep="\n")
