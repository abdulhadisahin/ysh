"""Pure canonical SI Darcy-Weisbach discharge-loss calculations."""
from __future__ import annotations
import math
from engineering.assumptions import DEFAULT_ASSUMPTIONS,LOSS_SI,CalculationAssumptions
from engineering.head_loss.friction_factor import turbulent_friction_factor
from engineering.head_loss.models import DischargeHeadLossInput,DischargeHeadLossResult
from engineering.manual_values import FRICTION_FACTOR,LOCAL_LOSS,NO_MANUAL_VALUES,PIPE_LOSS,REYNOLDS,RELATIVE_ROUGHNESS,VELOCITY,ManualValues
from engineering.validation import ValidationError, ValidationIssue
class DischargeHeadLossCalculator:
    """Calculates velocity, Darcy friction, losses, and system head."""
    def calculate(self,value:DischargeHeadLossInput,manual:ManualValues=NO_MANUAL_VALUES,assumptions:CalculationAssumptions=DEFAULT_ASSUMPTIONS)->DischargeHeadLossResult:
        """Perform SI unit conversion and canonical Darcy-Weisbach equations.

        A hand-entered value replaces its step; the steps after it continue from it and the steps before it stay
        calculated. Without hand-entered values the arithmetic is exactly the canonical one.
        The project's assumptions give g and the two head-loss coefficients.
        """
        self._validate_input(value)
        d=value.inside_diameter_mm/1000;q=value.flow_rate_m3h/3600;k=value.roughness_mm/1000;area=math.pi*d*d/4
        applied=[]
        def pick(key:str,calculated:float|None)->float:
            number,record=manual.pick(key,calculated)
            if record is not None:applied.append(record)
            return number
        velocity=pick(VELOCITY,q/area)
        reynolds=pick(REYNOLDS,velocity*d/value.kinematic_viscosity_m2s)
        relative=pick(RELATIVE_ROUGHNESS,k/d)
        warnings=[]
        regime,calculated_factor=self._friction(reynolds,relative,warnings,needed=FRICTION_FACTOR not in manual)
        factor=pick(FRICTION_FACTOR,calculated_factor)
        dynamic=velocity*velocity/(2*assumptions.gravity_m_s2);total_k=sum(item.subtotal_k for item in value.local_loss_items)
        pipe=pick(PIPE_LOSS,assumptions.pipe_loss_coefficient*factor*value.pipe_length_m*value.flow_rate_m3h**2/value.inside_diameter_mm**5)
        local=pick(LOCAL_LOSS,assumptions.local_loss_coefficient*total_k*value.flow_rate_m3h**2/value.inside_diameter_mm**4)
        total=pipe+local
        derived_local=CalculationAssumptions(assumptions.gravity_m_s2,LOSS_SI).local_loss_coefficient*total_k*value.flow_rate_m3h**2/value.inside_diameter_mm**4
        recorded_local=6400*total_k*value.flow_rate_m3h**2/value.inside_diameter_mm**5
        warnings.append(ValidationIssue("excel_local_loss_unresolved"))
        metadata={"formula":"YSH coefficient forms","gravity_m_s2":assumptions.gravity_m_s2,"loss_method":assumptions.loss_method,"local_loss_coefficient":assumptions.local_loss_coefficient,"pipe_loss_coefficient":assumptions.pipe_loss_coefficient,"audit":{"si_dynamic_pipe_m":factor*(value.pipe_length_m/d)*dynamic,"coefficient_pipe_m":pipe,"coefficient_d4_local_m":local,"derived_d4_local_m":derived_local,"recorded_d5_local_m":recorded_local}}
        if applied:metadata["manual"]=tuple(applied)
        return DischargeHeadLossResult(velocity,reynolds,relative,regime,factor,pipe,total_k,local,total,value.geodetic_head_m+total,[],warnings,metadata)

    @staticmethod
    def _friction(reynolds:float,relative:float,warnings:list[ValidationIssue],needed:bool)->tuple[str,float|None]:
        """Flow regime and the calculated friction factor; the factor may be absent only when the user supplies it."""
        if reynolds<2300:return "Laminar",64/reynolds
        try:turbulent=turbulent_friction_factor(reynolds,relative)
        except ValueError as error:
            if needed:raise ValidationError(ValidationIssue("friction_factor_unavailable")) from error
            return ("Transitional" if reynolds<4000 else "Turbulent"),None
        if reynolds<4000:
            laminar=64/reynolds
            if needed:warnings.append(ValidationIssue("transitional_flow_regime"))
            return "Transitional",laminar+(turbulent-laminar)*((reynolds-2300)/1700)
        return "Turbulent",turbulent

    @staticmethod
    def _validate_input(value:DischargeHeadLossInput)->None:
        """Raise stable field-specific issues before any hydraulic formula runs."""
        checks=((value.inside_diameter_mm,"field.pipe_inside_diameter",True),(value.flow_rate_m3h,"field.flow_rate",True),(value.kinematic_viscosity_m2s,"field.kinematic_viscosity",True),(value.pipe_length_m,"field.pipe_length",False),(value.roughness_mm,"field.roughness",False),(value.geodetic_head_m,"field.geodetic_head",None))
        for number,field_key,positive in checks:
            if isinstance(number,bool) or not isinstance(number,(int,float)) or not math.isfinite(number):raise ValidationError(ValidationIssue("valid_number",field_key))
            if positive is True and number<=0:raise ValidationError(ValidationIssue("greater_than_zero",field_key))
            if positive is False and number<0:raise ValidationError(ValidationIssue("zero_or_greater",field_key))
