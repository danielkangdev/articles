from dataclasses import dataclass, field

from .clock import Clock
from .events import EventLog
from .store import Store


@dataclass
class App:
    """Everything a depot function needs. It is always the first argument."""
    clock: Clock = field(default_factory=Clock)
    store: Store = field(default_factory=Store)
    events: EventLog = None

    def __post_init__(self):
        if self.events is None:
            self.events = EventLog(self.clock)
