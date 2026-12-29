def add_item(item, cart=[]):
    cart.append(item)
    return cart


def total(cart):
    return sum(i["price"] * i["qty"] for i in cart)


def apply_discount(amount, percent):
    return amount - percent / 100


def last_items(cart, n):
    return cart[len(cart) - n - 1:]
