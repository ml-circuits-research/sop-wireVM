"""SOP WireVM: a small virtual machine whose instructions (TWires) are SOP Lang wires.

docs/vision/ explains the design. This package is the reference implementation used by the experiments.
"""
from .sop import Wire, parse, format_wire, serialize
from .vm import VM, Refused
from .twires import TWIRES
