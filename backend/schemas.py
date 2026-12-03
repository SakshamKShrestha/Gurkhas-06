from typing import Literal

from pydantic import BaseModel, Field, AwareDatetime


class SensorReading(BaseModel):
    sensor_id: str = Field(min_length=1)
    zone_id: Literal["ZONE_A", "ZONE_B", "ZONE_C"]
    timestamp: AwareDatetime

    temperature: float = Field(ge=-50, le=100)
    humidity: float = Field(ge=0, le=100)
    soil_moisture: float = Field(ge=0, le=100)
    leaf_wetness: float = Field(ge=0, le=100)
    co2: float = Field(ge=0, allow_inf_nan=False)


class Detection(BaseModel):
    label: str = Field(min_length=1)
    confidence: float = Field(ge=0, le=1)


class InspectionResult(BaseModel):
    image_path: str = Field(min_length=1)
    detections: list[Detection]
    recommendations: list[str]