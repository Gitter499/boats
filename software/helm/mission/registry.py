"""Which behaviour implements which task and tasking."""
from __future__ import annotations
from typing import Optional

from helm.mission.delivery import Delivery, Rally
from helm.mission.marina import Marina
from helm.mission.passage import SafePassage
from helm.mission.sprint import Sprint
from helm.types import TaskId, Tasking, Tier

PLANNED = {TaskId.SAFE_PASSAGE: SafePassage, TaskId.SPRINT: Sprint, TaskId.MARINA: Marina}


def make_task(cfg: dict, skills, task, tier, brief: dict):
    return PLANNED[TaskId(task)](cfg, skills, brief, Tier(tier))


def make_urgent(cfg: dict, skills, k: Tasking, survey: dict) -> Optional[object]:
    """Behaviour for a RoboCommand tasking; None for kinds that are not a movement. survey = {TaskId: brief}"""
    at = None if k.x is None or k.y is None else (k.x, k.y)
    if k.kind in ('deliver_water', 'deliver_ball'):
        brief = survey.get(TaskId.DELIVERY, {})
        if at and 'area_hint' not in brief:
            brief = {**brief, 'area_hint': at, 'area_size': (30.0, 30.0), 'area_psi': 0.0}
        return Delivery(cfg, skills, brief, k.shapes, k.kind.split('_')[1], at=at)
    if k.kind == 'rally' and at:
        return Rally(cfg, skills, *at, k.radius)
    return None
