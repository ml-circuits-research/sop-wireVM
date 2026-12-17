"""Direct access to the browser's SVG renderer and verifier for tests."""
from dataclasses import asdict
from ..vm import Refused
from .runtime import request


def render(scene):
    return request('render',scene=asdict(scene))


def check(svg,scene):
    try:
        request('verify',scene=asdict(scene),svg=svg)
    except Refused as exc:
        return (str(exc),)
    return ()
