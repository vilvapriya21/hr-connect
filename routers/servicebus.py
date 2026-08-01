from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from config.entities import QUEUE_NAMES, TOPIC_SUBSCRIPTIONS
from models.message import SendMessageRequest
from services import servicebus_service

router = APIRouter(tags=["servicebus"])
templates = Jinja2Templates(directory="templates")

ONE_MESSAGE = 1
ALL_MESSAGES = 50


def _validate_queue(queue_name: str) -> None:
    """Ensure a queue name is part of the configured entity list.

    Arguments:
        queue_name: The queue name to validate.

    Raises:
        HTTPException: When the queue is not configured.
    """
    if queue_name not in QUEUE_NAMES:
        raise HTTPException(status_code=404, detail=f"Unknown queue '{queue_name}'")


def _validate_topic(topic_name: str) -> None:
    """Ensure a topic name is part of the configured entity list.

    Arguments:
        topic_name: The topic name to validate.

    Raises:
        HTTPException: When the topic is not configured.
    """
    if topic_name not in TOPIC_SUBSCRIPTIONS:
        raise HTTPException(status_code=404, detail=f"Unknown topic '{topic_name}'")


def _validate_subscription(topic_name: str, subscription_name: str) -> None:
    """Ensure a subscription belongs to the given topic.

    Arguments:
        topic_name: The parent topic name.
        subscription_name: The subscription name to validate.

    Raises:
        HTTPException: When the topic or subscription is not configured.
    """
    _validate_topic(topic_name)
    if subscription_name not in TOPIC_SUBSCRIPTIONS[topic_name]:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown subscription '{subscription_name}' on topic '{topic_name}'",
        )


@router.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    """Render the HR Connect messaging console single-page interface.

    Arguments:
        request: The incoming HTTP request.

    Returns:
        The rendered HR Connect HTML response.
    """
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"queues": QUEUE_NAMES, "topics": TOPIC_SUBSCRIPTIONS},
    )


@router.get("/api/entities")
async def get_entities() -> dict[str, Any]:
    """Return the configured queue and topic/subscription map for the UI.

    Returns:
        A dictionary containing the configured queue and topic names.
    """
    return {"queues": QUEUE_NAMES, "topics": TOPIC_SUBSCRIPTIONS}


@router.post("/api/queues/{queue_name}/send")
async def send_queue_message(queue_name: str, payload: SendMessageRequest) -> dict[str, str]:
    """Send a message to the given queue.

    Arguments:
        queue_name: The target queue name.
        payload: The message body to send.

    Returns:
        A confirmation message.

    Raises:
        HTTPException: When the queue is unknown or the send operation fails.
    """
    _validate_queue(queue_name)
    await run_in_threadpool(servicebus_service.send_to_queue, queue_name, payload.body)
    return {"status": f"Message sent to queue '{queue_name}'"}


@router.post("/api/queues/{queue_name}/receive")
async def receive_queue_messages(queue_name: str, mode: Literal["one", "all"] = "one") -> dict[str, Any]:
    """Receive and remove one or all available messages from the given queue.

    Arguments:
        queue_name: The target queue name.
        mode: Whether to receive a single message or all available messages.

    Returns:
        A dictionary containing the received messages.

    Raises:
        HTTPException: When the queue is unknown or the receive operation fails.
    """
    _validate_queue(queue_name)
    max_count = ONE_MESSAGE if mode == "one" else ALL_MESSAGES
    messages = await run_in_threadpool(servicebus_service.receive_from_queue, queue_name, max_count)
    return {"messages": messages}


@router.post("/api/queues/{queue_name}/peek")
async def peek_queue_messages(queue_name: str, mode: Literal["one", "all"] = "one") -> dict[str, Any]:
    """Peek at one or all available messages on the given queue without removing them.

    Arguments:
        queue_name: The target queue name.
        mode: Whether to peek a single message or all available messages.

    Returns:
        A dictionary containing the peeked messages.

    Raises:
        HTTPException: When the queue is unknown or the peek operation fails.
    """
    _validate_queue(queue_name)
    max_count = ONE_MESSAGE if mode == "one" else ALL_MESSAGES
    messages = await run_in_threadpool(servicebus_service.peek_from_queue, queue_name, max_count)
    return {"messages": messages}


@router.post("/api/topics/{topic_name}/send")
async def send_topic_message(topic_name: str, payload: SendMessageRequest) -> dict[str, str]:
    """Send a message to the given topic.

    Arguments:
        topic_name: The target topic name.
        payload: The message body to send.

    Returns:
        A confirmation message.

    Raises:
        HTTPException: When the topic is unknown or the send operation fails.
    """
    _validate_topic(topic_name)
    await run_in_threadpool(servicebus_service.send_to_topic, topic_name, payload.body)
    return {"status": f"Message sent to topic '{topic_name}'"}


@router.post("/api/topics/{topic_name}/subscriptions/{subscription_name}/receive")
async def receive_subscription_messages(
    topic_name: str, subscription_name: str, mode: Literal["one", "all"] = "one"
) -> dict[str, Any]:
    """Receive and remove one or all available messages from the given subscription.

    Arguments:
        topic_name: The parent topic name.
        subscription_name: The target subscription name.
        mode: Whether to receive a single message or all available messages.

    Returns:
        A dictionary containing the received messages.

    Raises:
        HTTPException: When the subscription is unknown or the receive operation fails.
    """
    _validate_subscription(topic_name, subscription_name)
    max_count = ONE_MESSAGE if mode == "one" else ALL_MESSAGES
    messages = await run_in_threadpool(
        servicebus_service.receive_from_subscription, topic_name, subscription_name, max_count
    )
    return {"messages": messages}


@router.post("/api/topics/{topic_name}/subscriptions/{subscription_name}/peek")
async def peek_subscription_messages(
    topic_name: str, subscription_name: str, mode: Literal["one", "all"] = "one"
) -> dict[str, Any]:
    """Peek at one or all available messages on the given subscription without removing them.

    Arguments:
        topic_name: The parent topic name.
        subscription_name: The target subscription name.
        mode: Whether to peek a single message or all available messages.

    Returns:
        A dictionary containing the peeked messages.

    Raises:
        HTTPException: When the subscription is unknown or the peek operation fails.
    """
    _validate_subscription(topic_name, subscription_name)
    max_count = ONE_MESSAGE if mode == "one" else ALL_MESSAGES
    messages = await run_in_threadpool(
        servicebus_service.peek_from_subscription, topic_name, subscription_name, max_count
    )
    return {"messages": messages}
