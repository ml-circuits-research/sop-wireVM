"""A second view of user evidence for assigning read-only arguments."""
from .intervention import Kind
from .message_batch import observation


def requested_scope(actions):
    """Only distinct questions from a single, still open collection of fields."""
    if len(actions)<2:
        return None
    service = actions[0].service
    roles = set()
    for action in actions:
        if action.kind!=Kind.REQUEST or action.service!=service or roles.intersection(action.fields):
            return None
        roles.update(action.fields)
    return service,frozenset(roles)


class AnswerFrame:
    def __init__(self,view):
        self.view = view

    def observe(self,messages,actions):
        scope=requested_scope(actions)
        if scope is None:
            return self.view.observe(messages,actions)
        service,roles=scope
        original=self.view.project(messages)
        eligible=set()
        for d in original.decisions:
            contract=d.projection.contract
            if (not contract.transactional and contract.service==service
                    and roles.issubset(contract.required+contract.optional)):
                eligible.add(contract.name)
        if not eligible:
            return self.view.menu(messages,actions,original)
        combined=self.view.project([messages[0],observation(messages[1:])])
        changes={d.projection.contract.name:d.values for d in combined.decisions
                 if d.projection.contract.name in eligible}
        return self.view.menu(messages,actions,original,revisions=changes)
