"""One release configuration for the portable executor and the policy encoders."""
import json
from pathlib import Path

from typing import TypedDict

class EditorLimits(TypedDict):
    positions:int
    limit:int
    workingWires:int
    languageTokens:int
    programTokens:int

LIMITS:EditorLimits=json.loads((Path(__file__).resolve().parents[2]/'worlds/editor/limits.json').read_text())
if set(LIMITS)!=EditorLimits.__required_keys__ or any(
        type(n) is not int or n<=0 for n in LIMITS.values()):
    raise ValueError('Expected positive integer editor limits')
if LIMITS['programTokens']>=LIMITS['languageTokens']:
    raise ValueError('No room for the request')
