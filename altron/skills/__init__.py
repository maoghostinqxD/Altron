"""Локальные навыки ассистента."""

from .base import Skill
from .time_date import TimeDateSkill
from .timer import TimerSkill, TimerRegistry
from .control import ControlSkill
from .service import ServiceSkill

ALL = (TimeDateSkill, TimerSkill, ControlSkill, ServiceSkill)

__all__ = ["Skill", "TimeDateSkill", "TimerSkill", "TimerRegistry", "ControlSkill", "ServiceSkill", "ALL"]
