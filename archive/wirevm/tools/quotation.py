"""Recover separators of an observed value while requiring the decoder's literal order."""
import unicodedata


def restore(text, ordered):
    """The only selectable additions are the source's own separators and symbols."""
    if not ordered or not any(c.isalnum() for word in ordered for c in word):
        return None
    cursor = 0
    parts = []
    for token in ordered:
        if not token:
            return None
        while not text.startswith(token, cursor):
            if cursor == len(text) or unicodedata.category(text[cursor])[0] not in 'PZS':
                return None
            parts.append(text[cursor])
            cursor += 1
        parts.append(token)
        cursor += len(token)
    if any(unicodedata.category(c)[0] not in 'PZS' for c in text[cursor:]):
        return None
    return ''.join(parts)+text[cursor:]


class QuotedValues:
    """An isolated certificate cache only for read-only ResultSession consultations."""
    def __init__(self, bot):
        self.surfaces = bot.surfaces
        self.cache = {}

    def get(self, text, default=None):
        if text not in self.cache:
            src = self.surfaces
            net = src.renderer()
            item = src._realize(text, None)
            if not item:
                sop, = src.reader.read([text])
                if sop:
                    _, tokens = net.decode(sop)
                    result = restore(text, tokens)
                    if result == text and src.reader.read([result])[0] == sop:
                        item = dict(sop=sop, output=result)
            self.cache[text] = item
        return self.cache[text] or default
