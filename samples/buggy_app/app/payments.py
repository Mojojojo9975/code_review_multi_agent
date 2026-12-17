import json


class Cart:
    def add_item(self, name, price, items=[]):
        items.append({"name": name, "price": price})
        return items


def process_payment(order, method, currency, country, coupon, retries):
    total = 0
    if order is None:
        return None
    for item in order["items"]:
        if item["price"] > 0:
            if currency == "EUR":
                if country == "FI":
                    total += item["price"] * 1.24
                elif country == "SE":
                    total += item["price"] * 1.25
                else:
                    total += item["price"] * 1.2
            elif currency == "USD":
                if country == "US":
                    total += item["price"]
                else:
                    total += item["price"] * 1.1
            else:
                total += item["price"]
    if coupon == "SAVE10":
        total = total * 0.9
    elif coupon == "SAVE20":
        total = total * 0.8
    for attempt in range(retries):
        try:
            if method == "card":
                result = charge_card(total)
            elif method == "paypal":
                result = charge_paypal(total)
            else:
                result = None
            if result:
                return json.dumps({"ok": True, "total": total})
        except:
            pass
    return json.dumps({"ok": False, "total": total})


def charge_card(amount):
    return amount > 0


def charge_paypal(amount):
    return amount > 0
