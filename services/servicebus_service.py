import json
from typing import Any

from azure.servicebus import ServiceBusClient, ServiceBusMessage, ServiceBusReceiveMode
from azure.servicebus.exceptions import ServiceBusError
from fastapi import HTTPException, status
from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from config.settings import settings

RECEIVE_WAIT_SECONDS = 5


def _get_client() -> ServiceBusClient:
    """Create a new Azure Service Bus client from the configured connection string.

    Returns:
        A new Service Bus client that the caller is responsible for closing.
    """
    return ServiceBusClient.from_connection_string(settings.SERVICEBUS_CONNECTION_STRING)


def _service_bus_error(action: str, exc: Exception) -> HTTPException:
    """Create an HTTP exception for a failed Service Bus operation.

    Arguments:
        action: A description of the Service Bus operation that failed.
        exc: The original Service Bus exception.

    Returns:
        An HTTP exception containing meaningful Service Bus error information.
    """
    return HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"Service Bus error while {action}: {exc}",
    )


def _message_to_dict(message: Any) -> dict[str, Any]:
    """Convert a received or peeked Service Bus message into a JSON-friendly dict.

    Arguments:
        message: The Service Bus message returned by the SDK.

    Returns:
        A dictionary containing the message identifiers, timestamp, and decoded body.
    """
    raw_body = b"".join(message.body) if hasattr(message.body, "__iter__") else message.body
    if isinstance(raw_body, bytes):
        raw_body = raw_body.decode("utf-8", errors="replace")
    try:
        body: Any = json.loads(raw_body)
    except (TypeError, ValueError):
        body = raw_body
    return {
        "message_id": message.message_id,
        "sequence_number": message.sequence_number,
        "enqueued_time_utc": message.enqueued_time_utc.isoformat() if message.enqueued_time_utc else None,
        "body": body,
    }


def send_to_queue(queue_name: str, body: dict[str, Any]) -> None:
    """Send a JSON message to a Service Bus queue.

    Arguments:
        queue_name: The name of the target queue.
        body: The JSON-serializable message payload.

    Raises:
        HTTPException: When the message cannot be sent.
    """
    try:
        with _get_client() as client, client.get_queue_sender(queue_name) as sender:
            sender.send_messages(ServiceBusMessage(json.dumps(body), content_type="application/json"))
    except ServiceBusError as exc:
        raise _service_bus_error(f"sending a message to queue '{queue_name}'", exc) from exc


def receive_from_queue(queue_name: str, max_count: int) -> list[dict[str, Any]]:
    """Receive and complete (remove) up to max_count messages from a queue.

    Arguments:
        queue_name: The name of the target queue.
        max_count: The maximum number of messages to receive.

    Returns:
        A list of decoded messages that were removed from the queue.

    Raises:
        HTTPException: When the receive operation fails.
    """
    try:
        with _get_client() as client, client.get_queue_receiver(
            queue_name, receive_mode=ServiceBusReceiveMode.PEEK_LOCK
        ) as receiver:
            messages = receiver.receive_messages(max_message_count=max_count, max_wait_time=RECEIVE_WAIT_SECONDS)
            results = [_message_to_dict(message) for message in messages]
            for message in messages:
                receiver.complete_message(message)
            return results
    except ServiceBusError as exc:
        raise _service_bus_error(f"receiving messages from queue '{queue_name}'", exc) from exc


def peek_from_queue(queue_name: str, max_count: int) -> list[dict[str, Any]]:
    """Peek at up to max_count messages on a queue without removing them.

    Arguments:
        queue_name: The name of the target queue.
        max_count: The maximum number of messages to peek.

    Returns:
        A list of decoded messages currently sitting on the queue.

    Raises:
        HTTPException: When the peek operation fails.
    """
    try:
        with _get_client() as client, client.get_queue_receiver(queue_name) as receiver:
            messages = receiver.peek_messages(max_message_count=max_count)
            return [_message_to_dict(message) for message in messages]
    except ServiceBusError as exc:
        raise _service_bus_error(f"peeking messages on queue '{queue_name}'", exc) from exc


def send_to_topic(topic_name: str, body: dict[str, Any]) -> None:
    """Send a JSON message to a Service Bus topic.

    Arguments:
        topic_name: The name of the target topic.
        body: The JSON-serializable message payload.

    Raises:
        HTTPException: When the message cannot be sent.
    """
    try:
        with _get_client() as client, client.get_topic_sender(topic_name) as sender:
            sender.send_messages(ServiceBusMessage(json.dumps(body), content_type="application/json"))
    except ServiceBusError as exc:
        raise _service_bus_error(f"sending a message to topic '{topic_name}'", exc) from exc


def receive_from_subscription(topic_name: str, subscription_name: str, max_count: int) -> list[dict[str, Any]]:
    """Receive and complete (remove) up to max_count messages from a subscription.

    Arguments:
        topic_name: The name of the parent topic.
        subscription_name: The name of the target subscription.
        max_count: The maximum number of messages to receive.

    Returns:
        A list of decoded messages that were removed from the subscription.

    Raises:
        HTTPException: When the receive operation fails.
    """
    try:
        with _get_client() as client, client.get_subscription_receiver(
            topic_name=topic_name,
            subscription_name=subscription_name,
            receive_mode=ServiceBusReceiveMode.PEEK_LOCK,
        ) as receiver:
            messages = receiver.receive_messages(max_message_count=max_count, max_wait_time=RECEIVE_WAIT_SECONDS)
            results = [_message_to_dict(message) for message in messages]
            for message in messages:
                receiver.complete_message(message)
            return results
    except ServiceBusError as exc:
        raise _service_bus_error(
            f"receiving messages from subscription '{subscription_name}' on topic '{topic_name}'", exc
        ) from exc


def peek_from_subscription(topic_name: str, subscription_name: str, max_count: int) -> list[dict[str, Any]]:
    """Peek at up to max_count messages on a subscription without removing them.

    Arguments:
        topic_name: The name of the parent topic.
        subscription_name: The name of the target subscription.
        max_count: The maximum number of messages to peek.

    Returns:
        A list of decoded messages currently sitting on the subscription.

    Raises:
        HTTPException: When the peek operation fails.
    """
    try:
        with _get_client() as client, client.get_subscription_receiver(
            topic_name=topic_name, subscription_name=subscription_name
        ) as receiver:
            messages = receiver.peek_messages(max_message_count=max_count)
            return [_message_to_dict(message) for message in messages]
    except ServiceBusError as exc:
        raise _service_bus_error(
            f"peeking messages on subscription '{subscription_name}' of topic '{topic_name}'", exc
        ) from exc
