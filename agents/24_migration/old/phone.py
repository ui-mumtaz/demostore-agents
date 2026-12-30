def cleanPhone(text):
    digits = ""
    for letter in text:
        if letter.isdigit() or (letter == "+" and digits == ""):
            digits = digits + letter
    if digits[:2] == "00":
        digits = "+" + digits[2:]
    return digits
