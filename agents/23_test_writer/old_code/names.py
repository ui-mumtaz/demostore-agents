"""Small helpers for the names and addresses of customers."""


def clean(name):
    """Remove double spaces. Every part starts with a capital letter, but von, van and de stay small, except at the start."""
    parts = name.lower().split()
    return " ".join(part if place and part in ("von", "van", "de") else part.capitalize()
                    for place, part in enumerate(parts))


def initials(name):
    """Mira van Adler becomes M. A. - small words do not count."""
    return " ".join(f"{part[0]}." for part in clean(name).split() if part[0].isupper())


def hide_mail(mail):
    """mira@example.com becomes m***@example.com. A text without @ becomes ***."""
    user, sign, domain = mail.partition("@")
    if not user or not sign:
        return "***"
    return f"{user[0]}***@{domain}"


def short(text, limit=20):
    """Cut a long text, so that it has at most limit letters together with the three dots at the end."""
    return text if len(text) <= limit else text[:limit - 3].rstrip() + "..."
