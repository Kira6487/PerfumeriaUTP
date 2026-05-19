def money(value):
    if value is None:
        value = 0
    return f"S/ {float(value):,.2f}"


def quantity(value):
    if value is None:
        value = 0
    number = float(value)
    if number.is_integer():
        return f"{int(number)}"
    return f"{number:,.2f}"


def short_date(value):
    if not value:
        return "-"
    return value.strftime("%d/%m/%Y")


def register_template_filters(app):
    app.add_template_filter(money, "money")
    app.add_template_filter(quantity, "quantity")
    app.add_template_filter(short_date, "short_date")
