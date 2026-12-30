"""Voucher codes such as AB34-1: letters and digits, then a check digit."""
import random

LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def check_digit(text):
    """The places of the letters in LETTERS, multiplied by 1, 2, 3 and so on. The sum, and its last digit counts."""
    return sum(LETTERS.index(letter) * place for place, letter in enumerate(text, 1)) % 10


def new_code(length=4):
    """A random code with its check digit."""
    text = "".join(random.choice(LETTERS) for _ in range(length))
    return f"{text}-{check_digit(text)}"


def is_valid(code):
    """Small letters and spaces around the code are fine. Wrong letters or a wrong check digit are not."""
    text, line, digit = code.strip().upper().partition("-")
    if not text or not line or any(letter not in LETTERS for letter in text):
        return False
    return digit == str(check_digit(text))


def winners(customers, count):
    """Draw some different customers. If there are fewer customers than prizes, everybody wins."""
    return random.sample(customers, min(count, len(customers)))
