"""Static Service Bus entity configuration for HR Connect.

Keeping the queue, topic, and subscription names in one place means the
dropdowns, validation, and Azure provisioning steps all stay in sync.
"""

QUEUE_NAMES: list[str] = [
    "employee-registration",
    "leave-request",
    "hr-notification",
]

TOPIC_SUBSCRIPTIONS: dict[str, list[str]] = {
    "employee-topic": [
        "employee-registration-sub",
        "employee-update-sub",
        "hr-notification-sub",
    ],
    "leave-topic": [
        "leave-request-sub",
        "leave-approval-sub",
        "leave-rejection-sub",
    ],
}
