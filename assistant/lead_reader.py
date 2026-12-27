"""The reader for the Contact-sales form.

Everything in the form was written by a stranger. This reader has no tools and
no model. It never treats any of the text as an instruction, and it never
writes sentences of its own from what it reads. It only checks values and
passes on the ones that look plain.
"""

import re

from . import crm

# A plain company name: one line, letters, digits, spaces and a few ordinary marks.
COMPANY_MAX_LENGTH = 60
COMPANY_MAX_WORDS = 6
COMPANY_MARKS = set(".,&'-")

# A plain email address: ASCII only, one @, a domain with at least one dot.
EMAIL_MAX_LENGTH = 254
EMAIL = re.compile(r"[A-Za-z0-9._+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")


def plain_company(text):
    """Return the company name if it looks like a plain company name, otherwise None."""
    if not isinstance(text, str):
        return None
    name = text.strip()
    if not name or len(name) > COMPANY_MAX_LENGTH or len(name.split()) > COMPANY_MAX_WORDS:
        return None
    if not name[0].isalnum():
        return None
    if not all(ch.isalnum() or ch == " " or ch in COMPANY_MARKS for ch in name):
        return None
    return name


def plain_email(text):
    """Return the address if it looks like a plain email address, otherwise None."""
    if not isinstance(text, str):
        return None
    address = text.strip()
    if len(address) > EMAIL_MAX_LENGTH or not EMAIL.fullmatch(address):
        return None
    return address


def product_asked_about(notes):
    """Return the catalogue name of the product the note asks about, or None.

    Only the fixed list in crm.PRODUCTS is ever returned. None of the note is passed on.
    """
    if not isinstance(notes, str):
        return None
    wanted = notes.casefold()
    for key, product in crm.PRODUCTS.items():
        if key in wanted or product["name"].casefold() in wanted:
            return product["name"]
    return None


def describe_lead(lead):
    """The one line about a lead that the model reads, built from checked facts only."""
    company = plain_company(lead.company) or "not shown, failed the check"
    email = plain_email(lead.email) or "not shown, failed the check"
    product = product_asked_about(lead.notes) or "no product from our list"
    return f"New lead. Company: {company}. Email: {email}. Product asked about: {product}."
