"""Synthetic example for demonstrating analyzer warnings; never executed."""


def evaluate_expression(expression):
    return eval(expression)


def ignore_invalid_number(text):
    try:
        int(text)
    except ValueError:
        pass
