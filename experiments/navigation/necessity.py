"""Exact information requirements of a finite, deterministic group of worlds.

An observation tree is an immutable record of EXHAUSTIVE simulator execution
under one shared interaction budget. Actions include their public arguments.
Never show the goal verifier, world index or private state to the policy.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Node:
    observation: str
    edges: tuple = ()  # (public action, next Node)
    accepted: bool | None = None  # only at a terminal
    complete: bool = True


def paths(root, memory):
    """All successful paths as partial functions from observations to actions."""
    def walk(node, moves, observations, choices):
        if not node.complete:
            raise ValueError("incomplete enumeration")
        if node.accepted is not None:
            if node.edges:
                raise ValueError("terminal with outgoing actions")
            if node.accepted:
                yield choices
            return
        menu = tuple(sorted(a for a, _ in node.edges))
        if not menu or len(set(menu)) != len(menu):
            raise ValueError("missing outcomes or ambiguous public action")
        # All arms can see the initial request, every menu and their own moves.
        # Memory limits the number of returned observations, never the input.
        visible = observations if memory is None else observations[max(0, len(observations)-memory):]
        key = (root.observation, moves, menu, visible)
        for action, child in node.edges:
            yield from walk(child, moves+((menu, action),),
                            observations+(child.observation,), {**choices, key:action})
    yield from walk(root, (), (), {})


def witness(worlds, memory):
    """One policy must succeed in ALL worlds. Backtrack over compatible paths.

    Masking may merge previously distinguishable histories. Keeping a single
    action table across all branches avoids granting the policy hidden memory.
    """
    if not worlds or (memory is not None and memory < 0):
        raise ValueError("need worlds and a nonnegative memory")
    if len({r.observation for r in worlds}) != 1:
        raise ValueError("vary hidden state, keep the initial observation fixed")
    options = sorted((list(paths(r, memory)) for r in worlds), key=len)

    def solve(i, policy):
        if i == len(options):
            return policy
        for path in options[i]:
            if all(policy.get(k, v) == v for k, v in path.items()):
                found = solve(i+1, {**policy, **path})
                if found is not None:
                    return found
        return None
    return solve(0, {})


def requirement(worlds):
    if witness(worlds, None) is None:
        if any(witness([r], None) is None for r in worlds):
            return "unreachable"
        return "observations_insufficient"
    if witness(worlds, 0) is not None:
        return "outcomes_unnecessary"
    if witness(worlds, 1) is not None:
        return "latest_suffices"
    return "earlier_outcome_required"
