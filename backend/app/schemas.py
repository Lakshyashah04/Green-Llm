from typing import Optional,Literal
from pydantic import BaseModel,Field
class ChatRequest(BaseModel):
    prompt:str=Field(min_length=1,max_length=20000); mode:Literal["automatic","local","cloud"]="automatic"; min_quality:float=Field(.72,ge=0,le=1); max_carbon_g:Optional[float]=Field(None,gt=0); max_energy_wh:Optional[float]=Field(None,gt=0); max_latency_ms:Optional[float]=Field(None,gt=0); max_cost:Optional[float]=Field(None,ge=0); detail:Literal["concise","balanced","detailed"]="balanced"; urgent:bool=True; task_id:Optional[str]=None
class TaskStart(BaseModel): task_type:str="general"; carbon_budget:Optional[float]=Field(None,gt=0)
class Operation(BaseModel): operation_type:str; operation_energy:float=0; operation_co2e:float=0; measurement_method:str="estimated"
class ScheduleRequest(BaseModel): prompt:str; deadline:str; region:str="unknown"; carbon_budget:Optional[float]=None
class SettingsUpdate(BaseModel): values:dict
