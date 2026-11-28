"""Hand-written English grapheme-to-phoneme rules.

A rule-ordered letter-to-sound engine plus a small exception dictionary for
the most irregular common words. This is classic knowledge-based TTS — every
rule was typed by hand; there are no statistical models or downloads.
"""

from __future__ import annotations

VOWELS = set("aeiouy")

# Highly irregular / high-frequency words, mapped straight to phonemes.
EXCEPTIONS: dict[str, tuple[str, ...]] = {
    "the": ("DH", "AH"), "a": ("AH",), "an": ("AE", "N"),
    "of": ("AH", "V"), "to": ("T", "UW"), "and": ("AE", "N", "D"),
    "is": ("IH", "Z"), "are": ("AA", "R"), "was": ("W", "AH", "Z"),
    "were": ("W", "ER"), "be": ("B", "IY"), "been": ("B", "IH", "N"),
    "am": ("AE", "M"), "do": ("D", "UW"), "does": ("D", "AH", "Z"),
    "done": ("D", "AH", "N"), "go": ("G", "OW"), "goes": ("G", "OW", "Z"),
    "you": ("Y", "UW"), "your": ("Y", "AO", "R"), "you're": ("Y", "AO", "R"),
    "i": ("AY",), "my": ("M", "AY"), "by": ("B", "AY"),
    "he": ("HH", "IY"), "she": ("SH", "IY"), "we": ("W", "IY"), "me": ("M", "IY"),
    "his": ("HH", "IH", "Z"), "her": ("HH", "ER"), "him": ("HH", "IH", "M"),
    "they": ("DH", "EY"), "them": ("DH", "EH", "M"), "their": ("DH", "EH", "R"),
    "there": ("DH", "EH", "R"), "these": ("DH", "IY", "Z"), "those": ("DH", "OW", "Z"),
    "this": ("DH", "IH", "S"), "that": ("DH", "AE", "T"),
    "have": ("HH", "AE", "V"), "has": ("HH", "AE", "Z"), "had": ("HH", "AE", "D"),
    "who": ("HH", "UW"), "whose": ("HH", "UW", "Z"), "what": ("W", "AH", "T"),
    "when": ("W", "EH", "N"), "where": ("W", "EH", "R"), "why": ("W", "AY"),
    "which": ("W", "IH", "CH"), "one": ("W", "AH", "N"), "two": ("T", "UW"),
    "four": ("F", "AO", "R"), "eight": ("EY", "T"), "once": ("W", "AH", "N", "S"),
    "some": ("S", "AH", "M"), "come": ("K", "AH", "M"), "love": ("L", "AH", "V"),
    "above": ("AH", "B", "AH", "V"), "move": ("M", "UW", "V"),
    "work": ("W", "ER", "K"), "world": ("W", "ER", "L", "D"), "word": ("W", "ER", "D"),
    "could": ("K", "UH", "D"), "would": ("W", "UH", "D"), "should": ("SH", "UH", "D"),
    "said": ("S", "EH", "D"), "says": ("S", "EH", "Z"), "again": ("AH", "G", "EH", "N"),
    "friend": ("F", "R", "EH", "N", "D"), "people": ("P", "IY", "P", "AH", "L"),
    "because": ("B", "IH", "K", "AO", "Z"), "through": ("TH", "R", "UW"),
    "though": ("DH", "OW"), "thought": ("TH", "AO", "T"), "enough": ("IH", "N", "AH", "F"),
    "laugh": ("L", "AE", "F"), "right": ("R", "AY", "T"), "night": ("N", "AY", "T"),
    "light": ("L", "AY", "T"), "high": ("HH", "AY"), "know": ("N", "OW"),
    "knew": ("N", "UW"), "new": ("N", "UW"), "eye": ("AY",), "eyes": ("AY", "Z"),
    "only": ("OW", "N", "L", "IY"), "other": ("AH", "DH", "ER"),
    "mother": ("M", "AH", "DH", "ER"), "brother": ("B", "R", "AH", "DH", "ER"),
    "another": ("AH", "N", "AH", "DH", "ER"), "over": ("OW", "V", "ER"),
    "water": ("W", "AO", "T", "ER"), "after": ("AE", "F", "T", "ER"),
    "very": ("V", "EH", "R", "IY"), "every": ("EH", "V", "R", "IY"),
    "any": ("EH", "N", "IY"), "many": ("M", "EH", "N", "IY"),
    "woman": ("W", "UH", "M", "AH", "N"), "women": ("W", "IH", "M", "IH", "N"),
    "answer": ("AE", "N", "S", "ER"), "put": ("P", "UH", "T"), "full": ("F", "UH", "L"),
    "live": ("L", "IH", "V"), "give": ("G", "IH", "V"), "want": ("W", "AA", "N", "T"),
    "hello": ("HH", "EH", "L", "OW"), "welcome": ("W", "EH", "L", "K", "AH", "M"),
    "okay": ("OW", "K", "EY"), "use": ("Y", "UW", "Z"), "used": ("Y", "UW", "Z", "D"),
    "minute": ("M", "IH", "N", "IH", "T"), "money": ("M", "AH", "N", "IY"),
    "nothing": ("N", "AH", "TH", "IH", "NG"), "something": ("S", "AH", "M", "TH", "IH", "NG"),
    "today": ("T", "AH", "D", "EY"), "about": ("AH", "B", "AW", "T"),
    "from": ("F", "R", "AH", "M"), "wasn't": ("W", "AH", "Z", "AH", "N", "T"),
    "isn't": ("IH", "Z", "AH", "N", "T"), "don't": ("D", "OW", "N", "T"),
    "can't": ("K", "AE", "N", "T"), "won't": ("W", "OW", "N", "T"),
    "voice": ("V", "OY", "S"), "video": ("V", "IH", "D", "IY", "OW"),
    "language": ("L", "AE", "NG", "G", "W", "IH", "JH"), "great": ("G", "R", "EY", "T"),
}

# Letter-to-sound rules. Each rule is (grapheme, left_context, right_context,
# phonemes). Contexts are strings of letters or classes; '' means "no
# requirement". Special classes:  V = any vowel, C = any consonant,
# S = word start, E = word end. Rules are matched longest-grapheme-first at
# each position; the first match in order wins.
RULES: list[tuple[str, str, str, tuple[str, ...]]] = [
    # ---- multi-letter vowel teams ----
    ("tion", "", "", ("SH", "AH", "N")),
    ("sion", "", "", ("ZH", "AH", "N")),
    ("cial", "", "", ("SH", "AH", "L")),
    ("tial", "", "", ("SH", "AH", "L")),
    ("ture", "", "", ("CH", "ER")),
    ("ous", "", "", ("AH", "S")),
    ("ough", "", "t", ("AO", "T")),
    ("augh", "", "", ("AO",)),
    ("eigh", "", "", ("EY",)),
    ("igh", "", "", ("AY",)),
    ("tch", "", "", ("CH",)),
    ("sch", "", "", ("S", "K")),
    ("dge", "", "", ("JH",)),
    ("ck", "", "", ("K",)),
    ("ch", "", "", ("CH",)),
    ("sh", "", "", ("SH",)),
    ("ph", "", "", ("F",)),
    ("th", "", "", ("TH",)),
    ("wh", "", "", ("W",)),
    ("gh", "S", "", ("G",)),
    ("gh", "", "", ("",)),          # silent in most positions
    ("qu", "", "", ("K", "W")),
    ("kn", "S", "", ("N",)),
    ("wr", "S", "", ("R",)),
    ("ps", "S", "", ("S",)),
    ("mb", "", "E", ("M",)),
    ("mn", "", "E", ("M",)),
    ("lk", "", "", ("K",)),         # walk, talk (approx)
    ("old", "", "", ("OW", "L", "D")),
    ("ind", "", "", ("AY", "N", "D")),
    ("ee", "", "", ("IY",)),
    ("ea", "", "", ("IY",)),
    ("oo", "", "", ("UW",)),
    ("ou", "", "", ("AW",)),
    ("oi", "", "", ("OY",)),
    ("oy", "", "", ("OY",)),
    ("ai", "", "", ("EY",)),
    ("ay", "", "", ("EY",)),
    ("oa", "", "", ("OW",)),
    ("au", "", "", ("AO",)),
    ("aw", "", "", ("AO",)),
    ("ei", "", "", ("EY",)),
    ("ie", "", "", ("IY",)),
    ("ue", "", "", ("UW",)),
    ("ui", "", "", ("UW",)),
    ("eu", "", "", ("UW",)),
    ("ar", "", "", ("AA", "R")),
    ("or", "", "", ("AO", "R")),
    ("ir", "", "", ("ER",)),
    ("ur", "", "", ("ER",)),
    ("er", "", "", ("ER",)),
    # ---- endings ----
    ("ing", "", "E", ("IH", "NG")),
    ("ing", "", "", ("IH", "NG")),
    ("ed", "", "", ("D",)),         # approximate: most are /d/ or /t/
    ("es", "", "", ("S",)),
    ("e", "", "E", ("",)),          # silent final e
    ("y", "", "E", ("IY",)),
    ("y", "S", "", ("Y",)),
    # ---- single letters ----
    ("a", "", "", ("AE",)),
    ("e", "", "", ("EH",)),
    ("i", "", "", ("IH",)),
    ("o", "", "", ("AA",)),
    ("u", "", "", ("AH",)),
    ("c", "", "ei", ("S",)),
    ("c", "", "ey", ("S",)),
    ("c", "", "i", ("S",)),
    ("c", "", "", ("K",)),
    ("g", "", "e", ("JH",)),
    ("g", "", "i", ("JH",)),
    ("g", "", "y", ("JH",)),
    ("x", "", "", ("K", "S")),
    ("j", "", "", ("JH",)),
    ("b", "", "", ("B",)),
    ("d", "", "", ("D",)),
    ("f", "", "", ("F",)),
    ("g", "", "", ("G",)),
    ("h", "", "", ("HH",)),
    ("k", "", "", ("K",)),
    ("l", "", "", ("L",)),
    ("m", "", "", ("M",)),
    ("n", "", "", ("N",)),
    ("p", "", "", ("P",)),
    ("r", "", "", ("R",)),
    ("s", "", "", ("S",)),
    ("t", "", "", ("T",)),
    ("v", "", "", ("V",)),
    ("w", "", "", ("W",)),
    ("z", "", "", ("Z",)),
]


def _magic_e(w: str) -> list[str] | None:
    """Detect CVCe 'magic e' words (make, like, note, cute) and split them so
    the stressed vowel gets its long sound."""
    if len(w) >= 3 and w[-1] == "e" and w[-2] not in VOWELS and w[-3] in VOWELS:
        long_vowel = {"a": "EY", "i": "AY", "o": "OW", "u": "UW", "e": "IY"}.get(w[-3])
        if long_vowel:
            head, cons = w[:-3], w[-2]
            return (word_to_phones(head) if head else []) + [long_vowel] + \
                (word_to_phones(cons) if cons not in VOWELS else [])
    return None


def word_to_phones(word: str) -> list[str]:
    """Convert one English word to a list of phoneme symbols."""
    w = word.lower().strip().replace("'", "")
    if not w:
        return []
    if w in EXCEPTIONS:
        return list(EXCEPTIONS[w])
    split = _magic_e(w)
    if split:
        return split

    phones: list[str] = []
    pos = 0
    while pos < len(w):
        matched = False
        for grapheme, left, right, out in RULES:
            n = len(grapheme)
            if w[pos:pos + n] != grapheme:
                continue
            if left == "S" and pos != 0:
                continue
            if left and left not in ("S",):
                # left context: letters immediately before pos
                m = len(left)
                if pos < m or w[pos - m:pos] != left:
                    continue
            if right and right not in ("E",):
                if not w[pos + n:].startswith(right):
                    continue
            if right == "E" and pos + n != len(w):
                continue
            # right-context classes like 'V', 'C', 'Ck'
            if right in ("V", "C"):
                nxt = w[pos + n:pos + n + 1]
                ok = nxt in VOWELS if right == "V" else (nxt != "" and nxt not in VOWELS)
                if not ok:
                    continue
            phones.extend(p for p in out if p)
            pos += n
            matched = True
            break
        if not matched:  # unknown letter: skip it
            pos += 1
    return phones or [("AH")]
