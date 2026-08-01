// Per-entity form field definitions used to render "dynamic input fields"
// for each queue / topic based on the Employee HR Management scenario.
const FIELD_CONFIG = {
    "employee-registration": [
        { id: "employee_id", label: "Employee ID", type: "text", required: true },
        { id: "first_name", label: "First Name", type: "text", required: true },
        { id: "last_name", label: "Last Name", type: "text", required: true },
        { id: "email", label: "Email", type: "email", required: true },
        { id: "department", label: "Department", type: "text", required: true },
        { id: "designation", label: "Designation", type: "text", required: false },
    ],
    "leave-request": [
        { id: "employee_id", label: "Employee ID", type: "text", required: true },
        { id: "employee_name", label: "Employee Name", type: "text", required: true },
        { id: "leave_type", label: "Leave Type", type: "select", options: ["Sick", "Casual", "Earned"], required: true },
        { id: "start_date", label: "Start Date", type: "date", required: true },
        { id: "end_date", label: "End Date", type: "date", required: true },
        { id: "reason", label: "Reason", type: "textarea", required: false },
    ],
    "hr-notification": [
        { id: "employee_id", label: "Employee ID", type: "text", required: true },
        { id: "notification_type", label: "Notification Type", type: "select", options: ["Info", "Alert", "Reminder"], required: true },
        { id: "message", label: "Message", type: "textarea", required: true },
    ],
    "employee-topic": [
        { id: "event_type", label: "Event Type", type: "select", options: ["Registration", "Update", "Notification"], required: true },
        { id: "employee_id", label: "Employee ID", type: "text", required: true },
        { id: "first_name", label: "First Name", type: "text", required: true },
        { id: "last_name", label: "Last Name", type: "text", required: false },
        { id: "email", label: "Email", type: "email", required: false },
        { id: "department", label: "Department", type: "text", required: false },
    ],
    "leave-topic": [
        { id: "event_type", label: "Event Type", type: "select", options: ["Request", "Approval", "Rejection"], required: true },
        { id: "employee_id", label: "Employee ID", type: "text", required: true },
        { id: "employee_name", label: "Employee Name", type: "text", required: true },
        { id: "leave_type", label: "Leave Type", type: "select", options: ["Sick", "Casual", "Earned"], required: false },
        { id: "start_date", label: "Start Date", type: "date", required: false },
        { id: "end_date", label: "End Date", type: "date", required: false },
        { id: "remarks", label: "Remarks", type: "textarea", required: false },
    ],
};

let ENTITIES = { queues: [], topics: {} };

document.addEventListener("DOMContentLoaded", async () => {
    ENTITIES = await fetchJson("/api/entities");
    populateSelect(document.querySelector("#queue-send-select"), ENTITIES.queues);
    populateSelect(document.querySelector("#queue-rp-select"), ENTITIES.queues);
    populateSelect(document.querySelector("#topic-send-select"), Object.keys(ENTITIES.topics));
    populateSelect(document.querySelector("#topic-rp-select"), Object.keys(ENTITIES.topics));

    renderDynamicFields("queue-send-fields", document.querySelector("#queue-send-select").value);
    renderDynamicFields("topic-send-fields", document.querySelector("#topic-send-select").value);
    populateSubscriptions(document.querySelector("#topic-rp-select").value);

    document.querySelector("#queue-send-select")?.addEventListener("change", (event) => {
        renderDynamicFields("queue-send-fields", event.target.value);
    });
    document.querySelector("#topic-send-select")?.addEventListener("change", (event) => {
        renderDynamicFields("topic-send-fields", event.target.value);
    });
    document.querySelector("#topic-rp-select")?.addEventListener("change", (event) => {
        populateSubscriptions(event.target.value);
    });

    document.querySelector("#queue-send-btn")?.addEventListener("click", handleQueueSend);
    document.querySelector("#queue-receive-one-btn")?.addEventListener("click", () => handleQueueReceive("receive", "one"));
    document.querySelector("#queue-receive-all-btn")?.addEventListener("click", () => handleQueueReceive("receive", "all"));
    document.querySelector("#queue-peek-one-btn")?.addEventListener("click", () => handleQueueReceive("peek", "one"));
    document.querySelector("#queue-peek-all-btn")?.addEventListener("click", () => handleQueueReceive("peek", "all"));

    document.querySelector("#topic-send-btn")?.addEventListener("click", handleTopicSend);
    document.querySelector("#topic-receive-one-btn")?.addEventListener("click", () => handleTopicReceive("receive", "one"));
    document.querySelector("#topic-receive-all-btn")?.addEventListener("click", () => handleTopicReceive("receive", "all"));
    document.querySelector("#topic-peek-one-btn")?.addEventListener("click", () => handleTopicReceive("peek", "one"));
    document.querySelector("#topic-peek-all-btn")?.addEventListener("click", () => handleTopicReceive("peek", "all"));
});

function populateSelect(select, values) {
    if (!select) return;
    select.innerHTML = "";
    values.forEach((value) => {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = value;
        select.append(option);
    });
}

function populateSubscriptions(topicName) {
    const subSelect = document.querySelector("#topic-rp-sub-select");
    populateSelect(subSelect, ENTITIES.topics[topicName] || []);
}

function renderDynamicFields(containerId, entityName) {
    const container = document.querySelector(`#${containerId}`);
    if (!container) return;
    container.innerHTML = "";
    const fields = FIELD_CONFIG[entityName] || [];
    fields.forEach((field) => {
        const wrapper = document.createElement("div");
        wrapper.className = "mb-3";

        const label = document.createElement("label");
        label.className = "form-label";
        label.setAttribute("for", `${containerId}-${field.id}`);
        label.textContent = field.label + (field.required ? " *" : "");
        wrapper.append(label);

        let input;
        if (field.type === "select") {
            input = document.createElement("select");
            input.className = "form-select";
            field.options.forEach((optionValue) => {
                const option = document.createElement("option");
                option.value = optionValue;
                option.textContent = optionValue;
                input.append(option);
            });
        } else if (field.type === "textarea") {
            input = document.createElement("textarea");
            input.className = "form-control";
            input.rows = 2;
        } else {
            input = document.createElement("input");
            input.className = "form-control";
            input.type = field.type;
        }
        input.id = `${containerId}-${field.id}`;
        input.dataset.fieldId = field.id;
        if (field.required) input.required = true;
        wrapper.append(input);
        container.append(wrapper);
    });
}

function collectFieldValues(containerId) {
    const container = document.querySelector(`#${containerId}`);
    const body = {};
    container.querySelectorAll("[data-field-id]").forEach((input) => {
        body[input.dataset.fieldId] = input.value;
    });
    return body;
}

async function fetchJson(url, options) {
    const response = await fetch(url, options);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Request failed");
    return data;
}

function setStatus(elementId, message, isError) {
    const element = document.querySelector(`#${elementId}`);
    if (!element) return;
    element.textContent = message;
    element.className = `form-text mt-2 ${isError ? "status-err" : "status-ok"}`;
}

function renderMessages(containerId, messages) {
    const container = document.querySelector(`#${containerId}`);
    if (!container) return;
    if (!messages.length) {
        container.innerHTML = '<p class="text-muted mb-0">No messages available.</p>';
        return;
    }
    container.innerHTML = "";
    messages.forEach((message, index) => {
        const card = document.createElement("div");
        card.className = "message-card";
        const enqueued = message.enqueued_time_utc || "n/a";
        card.innerHTML = `
            <div class="message-meta">#${index + 1} &middot; Sequence ${message.sequence_number} &middot; Enqueued ${enqueued}</div>
            <pre>${escapeHtml(JSON.stringify(message.body, null, 2))}</pre>`;
        container.append(card);
    });
}

function escapeHtml(value) {
    return value.replace(/[&<>]/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[char]));
}

async function handleQueueSend() {
    const queueName = document.querySelector("#queue-send-select").value;
    const body = collectFieldValues("queue-send-fields");
    try {
        const result = await fetchJson(`/api/queues/${encodeURIComponent(queueName)}/send`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ body }),
        });
        setStatus("queue-send-status", result.status, false);
    } catch (error) {
        setStatus("queue-send-status", error.message, true);
    }
}

async function handleQueueReceive(action, mode) {
    const queueName = document.querySelector("#queue-rp-select").value;
    try {
        const result = await fetchJson(`/api/queues/${encodeURIComponent(queueName)}/${action}?mode=${mode}`, {
            method: "POST",
        });
        renderMessages("queue-results", result.messages);
    } catch (error) {
        document.querySelector("#queue-results").innerHTML = `<p class="status-err mb-0">${escapeHtml(error.message)}</p>`;
    }
}

async function handleTopicSend() {
    const topicName = document.querySelector("#topic-send-select").value;
    const body = collectFieldValues("topic-send-fields");
    try {
        const result = await fetchJson(`/api/topics/${encodeURIComponent(topicName)}/send`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ body }),
        });
        setStatus("topic-send-status", result.status, false);
    } catch (error) {
        setStatus("topic-send-status", error.message, true);
    }
}

async function handleTopicReceive(action, mode) {
    const topicName = document.querySelector("#topic-rp-select").value;
    const subscriptionName = document.querySelector("#topic-rp-sub-select").value;
    const url = `/api/topics/${encodeURIComponent(topicName)}/subscriptions/${encodeURIComponent(subscriptionName)}/${action}?mode=${mode}`;
    try {
        const result = await fetchJson(url, { method: "POST" });
        renderMessages("topic-results", result.messages);
    } catch (error) {
        document.querySelector("#topic-results").innerHTML = `<p class="status-err mb-0">${escapeHtml(error.message)}</p>`;
    }
}
