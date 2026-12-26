"""Translate English text to Unified English Braille (UEB).

1. Split the text into lines, and each line into words.
2. Split each word into letters, numbers and punctuation.
3. Numbers use the signs of the letters a to j, so a number sign (⠼) goes first:
   "7" is ⠼⠛ but "g" is ⠛.
4. A capital letter gets a capital sign (⠠) in front. A word all in capitals gets two.
5. Common words become one sign ("the" is ⠮). This is only allowed when the word
   stands alone: "the!" is shortened, "them" is not.
6. A single letter also reads as a word ("b" is "but"), so a real single letter gets
   a grade 1 sign (⠰) in front.

Only whole-word contractions are used. Longer words are spelled out.
"""
import re
import unicodedata

from mapAlphaToBraille import (accents, contractions, letters, lower_contractions, numbers,
                               punctuation, shortforms)

CAPITAL = '⠠'
NUMBER = '⠼'
GRADE_1 = '⠰'
UNRECOGNIZED = '?'

LIGATURES = {'ﬀ': 'ff', 'ﬁ': 'fi', 'ﬂ': 'fl', 'ﬃ': 'ffi', 'ﬄ': 'ffl', 'ﬅ': 'st', 'ﬆ': 'st'}
PARTS = re.compile(r"[0-9]+(?:[.,][0-9]+)*|[^\W\d_]+(?:['’][^\W\d_]+)*|.", re.DOTALL)
# What may come before and after a word that still stands alone.
BEFORE = re.compile(r"(?:.*[-\u00ad‐‑‒–—―])?[(\[{\"“‘']*", re.DOTALL)
AFTER = re.compile(r"[)\]}\"”’'.,;:!?…]*(?:[-\u00ad‐‑‒–—―]|$)")


def letter_to_braille(char):
    base, *marks = unicodedata.normalize('NFD', char)
    if base.lower() not in letters or any(mark not in accents for mark in marks):
        return UNRECOGNIZED
    capital = CAPITAL if base.isupper() else ''
    return ''.join(accents[mark] for mark in marks) + capital + letters[base.lower()]


def letters_to_braille(text):
    result = ''
    for run in re.split(r"(['’])", text):
        if len(run) > 1 and run.isupper() and run.isascii():
            result += CAPITAL * 2 + ''.join(letters[char] for char in run.lower())
        else:
            result += ''.join(punctuation.get(char) or letter_to_braille(char) for char in run)
    return result


def capital_sign(word):
    if len(word) > 1 and word.isupper():
        return CAPITAL * 2
    return CAPITAL if word[0].isupper() else ''


def word_to_braille(word):
    lower = word.lower()
    regular_case = word in (lower, lower.capitalize(), word.upper())
    if regular_case and lower in lower_contractions:
        return capital_sign(word) + lower_contractions[lower]

    result = ''
    for match in PARTS.finditer(word):
        part = match.group()
        before, after = word[:match.start()], word[match.end():]
        if part[0] in numbers:
            result += NUMBER + ''.join(numbers.get(char) or punctuation[char] for char in part)
        elif part[0].isalpha():
            lower = part.lower()
            regular_case = part in (lower, lower.capitalize(), part.upper())
            alone = BEFORE.fullmatch(before) and AFTER.match(after)
            if alone and regular_case and lower in contractions:
                result += capital_sign(part) + contractions[lower]
                continue
            looks_like_word = alone and (
                lower in shortforms or (lower in letters and lower not in 'aio'))
            looks_like_number = before and before[-1] in numbers and part[0] in 'abcdefghij'
            if looks_like_word or looks_like_number:
                result += GRADE_1
            result += letters_to_braille(part)
        elif part == '"':
            result += punctuation['“' if BEFORE.fullmatch(before) and after else '”']
        elif '\u2800' <= part <= '\u28ff':  # Already braille.
            result += part
        else:
            result += punctuation.get(part, UNRECOGNIZED)
    return result


def translate(text):
    for ligature, plain in LIGATURES.items():
        text = text.replace(ligature, plain)
    lines = unicodedata.normalize('NFC', text).split('\n')
    return '\n'.join(' '.join(map(word_to_braille, line.split())) for line in lines)
