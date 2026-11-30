"""Applied reference/used-value state. Project defaults never change implicitly."""
from dataclasses import dataclass,replace,asdict
from copy import deepcopy
import math

@dataclass(frozen=True)
class EngineeringValueLink:
    """Link between a library reference and the value actually used; project defaults never change implicitly."""
    reference:dict
    used_value:float|None
    pending:dict|None=None
    kept_current:bool=False
    source_missing:bool=False
    def __post_init__(self):
        if self.used_value is not None and (isinstance(self.used_value,bool) or not math.isfinite(self.used_value)):
            raise ValueError('Invalid used engineering value')
        object.__setattr__(self,'reference',deepcopy(self.reference))
        object.__setattr__(self,'pending',deepcopy(self.pending))
    @property
    def overridden(self):
        """True when the used value differs from the reference default."""
        default=self.reference.get('default_value')
        return default is not None and self.used_value is not None and self.used_value!=default
    @property
    def stale(self):
        """True when a changed reference is pending or the reference has disappeared."""
        return self.pending is not None or self.source_missing
    @property
    def status(self):
        """One of STALE, SOURCE_REQUIRED, OVERRIDE or LINKED."""
        if self.stale:return 'STALE'
        if self.reference.get('default_value') is None:return 'SOURCE_REQUIRED'
        return 'OVERRIDE' if self.overridden else 'LINKED'
    def observe(self,reference):
        """Return a link that records the latest reference as pending when it differs from the applied one."""
        return replace(self,pending=reference if reference is not None and reference!=self.reference else None,
                       source_missing=reference is None,kept_current=False)
    def edit(self,value):
        """Return a link with a user-edited used value."""
        return replace(self,used_value=value)
    def update(self):
        """Apply the pending reference, keeping an overridden value."""
        if self.pending is None:return self
        reference=self.pending
        used=self.used_value if self.overridden or reference.get('default_value') is None else reference['default_value']
        return EngineeringValueLink(reference,used)
    def keep(self):
        """Return a link that keeps the current applied reference."""
        return replace(self,kept_current=True)
    def use_reference(self):
        """Adopt the reference default as the used value; raises when the source is missing or has no value."""
        if self.source_missing:raise ValueError('Reference no longer available')
        row=self.pending or self.reference
        if row.get('default_value') is None:raise ValueError('Source required')
        return EngineeringValueLink(row,row['default_value'])
    def payload(self):
        """Return a deep-copied dictionary for persistence."""
        return deepcopy(asdict(self))
    @classmethod
    def from_payload(cls,payload):
        """Rebuild a link from a persisted payload."""
        return cls(**deepcopy(payload))

def bind(reference,existing=None):
    """Create a link for a reference, using its default value unless a value is supplied."""
    return EngineeringValueLink(reference,reference.get('default_value') if existing is None else existing)
