"""Portable geometry probes, using the browser implementation."""
from dataclasses import asdict
from .runtime import request


def connector(edge,scene):
    return list(map(tuple,request('connector',edge=asdict(edge),scene=asdict(scene))))


def clear(p,q,boxes):
    return request('clear',p=p,q=q,boxes=boxes)


def rect(item,pad=0):
    return tuple(request('rect',item=asdict(item),pad=pad))
