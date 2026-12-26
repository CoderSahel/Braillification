# Dictionaries that map English text to Unified English Braille (UEB).

letters = dict(zip('abcdefghijklmnopqrstuvwxyz', '⠁⠃⠉⠙⠑⠋⠛⠓⠊⠚⠅⠇⠍⠝⠕⠏⠟⠗⠎⠞⠥⠧⠺⠭⠽⠵'))

numbers = dict(zip('1234567890', '⠁⠃⠉⠙⠑⠋⠛⠓⠊⠚'))

# Whole words written as one sign.
contractions = {'but': '⠃', 'can': '⠉', 'do': '⠙', 'every': '⠑', 'from': '⠋', 'go': '⠛',
                'have': '⠓', 'just': '⠚', 'knowledge': '⠅', 'like': '⠇', 'more': '⠍',
                'not': '⠝', 'people': '⠏', 'quite': '⠟', 'rather': '⠗', 'so': '⠎',
                'that': '⠞', 'us': '⠥', 'very': '⠧', 'will': '⠺', 'it': '⠭', 'you': '⠽',
                'as': '⠵', 'and': '⠯', 'for': '⠿', 'of': '⠷', 'the': '⠮', 'with': '⠾',
                'child': '⠡', 'shall': '⠩', 'this': '⠹', 'which': '⠱', 'out': '⠳', 'still': '⠌'}

# These look like punctuation, so they are only used with a space on both sides.
lower_contractions = {'be': '⠆', 'enough': '⠢', 'were': '⠶', 'his': '⠦', 'was': '⠴', 'in': '⠔'}

# Letter groups that braille readers read as a whole word ("cd" is "could").
# The real letters need a grade 1 sign in front.
shortforms = {'ab', 'abv', 'ac', 'af', 'afn', 'afw', 'ag', 'al', 'alm', 'alr', 'alt', 'alw',
              'bl', 'brl', 'cd', 'dcl', 'dcv', 'ei', 'fr', 'gd', 'grt', 'hm', 'hmf', 'imm',
              'll', 'lr', 'mst', 'myf', 'nec', 'nei', 'pd', 'perh', 'qk', 'rcv', 'rjc', 'sd',
              'sch', 'td', 'tgr', 'tm', 'tn', 'wd', 'xs', 'xf', 'yr', 'yrf', 'yrvs', 'ch',
              'sh', 'th', 'wh', 'ou', 'st'}

punctuation = {',': '⠂', ';': '⠆', ':': '⠒', '.': '⠲', '!': '⠖', '?': '⠦', '…': '⠲⠲⠲',
               '(': '⠐⠣', ')': '⠐⠜', '[': '⠨⠣', ']': '⠨⠜', '{': '⠸⠣', '}': '⠸⠜',
               '“': '⠦', '”': '⠴', '‘': '⠠⠦', '’': '⠄', "'": '⠄',
               '-': '⠤', '\u00ad': '⠤', '‐': '⠤', '‑': '⠤', '‒': '⠠⠤', '–': '⠠⠤',
               '—': '⠠⠤', '―': '⠠⠤', '_': '⠨⠤', '/': '⠸⠌', '\\': '⠸⠡', '|': '⠸⠳',
               '#': '⠸⠹', '%': '⠨⠴', '&': '⠈⠯', '@': '⠈⠁', '*': '⠐⠔', '•': '⠸⠲',
               '+': '⠐⠖', '−': '⠐⠤', '×': '⠐⠦', '÷': '⠐⠌', '=': '⠐⠶', '<': '⠈⠣',
               '>': '⠈⠜', '~': '⠈⠔', '^': '⠈⠢', '$': '⠈⠎', '£': '⠈⠇', '€': '⠈⠑',
               '₹': '⠈⠗', '°': '⠘⠚', '§': '⠘⠎', '©': '⠘⠉', '®': '⠘⠗', '™': '⠘⠞'}

# Combining marks, for letters such as é.
accents = {'\u0300': '⠘⠡', '\u0301': '⠘⠌', '\u0302': '⠘⠩', '\u0303': '⠘⠻',
           '\u0308': '⠘⠒', '\u030a': '⠘⠫', '\u030c': '⠘⠬', '\u0327': '⠘⠯'}
