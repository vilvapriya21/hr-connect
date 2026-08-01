from typing import Any

from pydantic import BaseModel, Field


class SendMessageRequest(BaseModel):
    body: dict[str, Any] = Field(default_factory=dict)


class ServiceBusMessageResponse(BaseModel):
    message_id: str | None = None
    sequence_number: int | None = None
    enqueued_time_utc: str | None = None
    body: Any = None
