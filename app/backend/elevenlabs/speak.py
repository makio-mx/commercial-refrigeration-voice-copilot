from __future__ import annotations

_LETTERS = {
    "a": "a",
    "b": "be",
    "c": "ce",
    "d": "de",
    "e": "e",
    "f": "efe",
    "g": "ge",
    "h": "hache",
    "i": "i",
    "j": "jota",
    "k": "ka",
    "l": "ele",
    "m": "eme",
    "n": "ene",
    "ñ": "eñe",
    "o": "o",
    "p": "pe",
    "q": "cu",
    "r": "ere",
    "s": "ese",
    "t": "te",
    "u": "u",
    "v": "uve",
    "w": "doble u",
    "x": "equis",
    "y": "i griega",
    "z": "zeta",
}

_DIGITS = {
    "0": "cero",
    "1": "uno",
    "2": "dos",
    "3": "tres",
    "4": "cuatro",
    "5": "cinco",
    "6": "seis",
    "7": "siete",
    "8": "ocho",
    "9": "nueve",
}

_PUNCTUATION = {
    "-": "guion",
    "_": "guion bajo",
    "/": "barra",
    ".": "punto",
    " ": "espacio",
}


def speak_work_order_id(work_order_id: str) -> str:
    """Spell a work-order id for TTS, character by character, in Spanish."""
    parts: list[str] = []
    for char in work_order_id.strip():
        lower = char.lower()
        if lower in _LETTERS:
            parts.append(_LETTERS[lower])
        elif char in _DIGITS:
            parts.append(_DIGITS[char])
        elif char in _PUNCTUATION:
            parts.append(_PUNCTUATION[char])
        else:
            parts.append(char)
    return ", ".join(parts)
