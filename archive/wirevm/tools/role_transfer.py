"""Transfer a recognized measurement to previously unobserved contract fields."""
from collections import defaultdict
from dataclasses import dataclass

from .discourse import words
from .value_frames import Codec, kind


@dataclass(frozen=True)
class UnitVocabulary:
    observed: frozenset
    shared: dict

    @classmethod
    def learn(cls, aliases):
        """Only terms shared by different fields with a single format can generalize."""
        evidence = defaultdict(set)
        for _, field, value in aliases:
            evidence[field].add(kind(value))
        supporters = defaultdict(set)
        for field in evidence:
            for token in words(field):
                supporters[token].add(field)
        shared = {}
        for token, fields in sorted(supporters.items()):
            tags = set().union(*(evidence[k] for k in fields))
            if len(fields) > 1 and len(tags) == 1 and 'other' not in tags:
                shared[token] = next(iter(tags))
        return cls(frozenset(evidence), shared)

    def extend(self, catalog):
        """A name shared across services must be eligible across all of them."""
        blocked = set(self.observed)
        available = set()
        for service in catalog:
            for slot in service['slots']:
                (blocked if slot['is_categorical'] else available).add(slot['name'])
        inherited = {}
        for field in sorted(available - blocked):
            votes = {self.shared[t] for t in words(field) if t in self.shared}
            if len(votes) == 1:
                inherited[field] = next(iter(votes))
        return inherited


class ExtendingCodec:
    """Same witnesses and normalizer, new eligible roles. Original links are unchanged."""
    def __init__(self, base, inherited):
        self.base = base
        self.extra = Codec(inherited, set(inherited), base.year)

    def links(self, step, utterance, sop, speaker):
        prior = self.base.links(step, utterance, sop, speaker)
        added = self.extra.links(step, utterance, sop, speaker)
        return prior + added
