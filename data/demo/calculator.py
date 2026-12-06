"""Example of ordinary application code."""


def total(prices):
    return sum(prices)


class Cart:
    def __init__(self):
        self.prices = []

    def add(self, price):
        if price < 0:
            raise ValueError('Negative price')
        self.prices.append(price)
