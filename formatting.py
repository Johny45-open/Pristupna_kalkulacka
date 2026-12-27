def format_czech_number(number):
    if isinstance(number, float):
        return str(number).replace('.', ',')
    return str(number)
