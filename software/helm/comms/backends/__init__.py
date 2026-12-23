"""One module per season schema. Each exposes `Backend` with these five members (see ADD_A_SCHEMA.md):

  transport()             -> a helm.comms.transport object
  encode(report)          -> list of schema bodies for one neutral report; [] if this season has no such message
  wrap(body, seq, utc)    -> (channel, bytes): the outer message with team id, vehicle id, seq and timestamp
  hello(utc)              -> [(channel, bytes)] to send once when first connected (run declaration), usually []
  decode(channel, data)   -> neutral tasking dict from server bytes, or None
  key(report)             -> optional: reports with equal keys supersede each other while waiting; None = keep all
"""
from importlib import import_module


def load(name: str, cfg: dict):
    return import_module(f'{__name__}.{name}').Backend(cfg)
