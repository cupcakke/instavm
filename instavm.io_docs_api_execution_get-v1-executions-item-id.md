
---
title: "Get One | InstaVM Documentation"

Skip to main content

On this page

```text
GET /v1/executions/{item_id}
```

## Authentication ​

Requires authentication via: `OAuth2PasswordBearer`.

## Parameters ​

| Name | In | Type | Required | Description | Constraints |
| --- | --- | --- | --- | --- | --- |
| `item_id` | `path` | `integer` | Yes |  |  |
| `X-API-Key` | `header` | `string | null` | No |  | nullable |

## Responses ​

### 200 ​

Successful Response

#### application/json ​

Resolved schema:

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "serialized_task": {
      "type": "string",
      "format": "binary",
      "title": "Serialized Task"
    "serialized_stdout": {
      "anyOf": [\
        {\
          "type": "string",\
          "format": "binary"\
        },\
          "type": "null"\
        }\
      ],
      "title": "Serialized Stdout"
    "serialized_stderr": {
      "title": "Serialized Stderr"
    "microvm_id": {
          "type": "string"\
      "title": "Microvm Id"
    "session_id": {
          "format": "uuid"\
      "title": "Session Id"
    "is_complete": {
          "type": "boolean"\
      "title": "Is Complete"
    "cpu_time": {
          "type": "number"\
      "title": "Cpu Time"
    "execution_time": {
      "title": "Execution Time"
    "created_at": {
          "format": "date-time"\
      "title": "Created At"
    }
  "type": "object",
  "required": [\
    "id",\
    "serialized_task",\
    "serialized_stdout",\
    "serialized_stderr",\
    "microvm_id",\
    "session_id",\
    "is_complete",\
    "cpu_time",\
    "execution_time",\
    "created_at"\
  "title": "TaskRead"

Field details:

| Field | Type | Required | Description | Constraints |
| --- | --- | --- | --- | --- |
| `id` | `integer` | Yes |  |  |
| `serialized_task` | `string` | Yes |  | format=binary |
| `serialized_stdout` | `string | null` | Yes |  | format=binary, nullable |
| `serialized_stderr` | `string | null` | Yes |  | format=binary, nullable |
| `microvm_id` | `string | null` | Yes |  | nullable |
| `session_id` | `string | null` | Yes |  | format=uuid, nullable |
| `is_complete` | `boolean | null` | Yes |  | nullable |
| `cpu_time` | `number | null` | Yes |  | nullable |
| `execution_time` | `number | null` | Yes |  | nullable |
| `created_at` | `string | null` | Yes |  | format=date-time, nullable |

### 422 ​

Validation Error



    "detail": {
      "items": {
          "loc": {
                  "type": "integer"\
              ]
            "type": "array",
            "title": "Location"
          "msg": {
            "title": "Message"
          "type": {
            "title": "Error Type"
          "loc",\
          "msg",\
          "type"\
        "title": "ValidationError"
      "title": "Detail"
  "title": "HTTPValidationError"


| `detail` | `array<object>` | No |  |  |
| `detail[]` | `object` | No |  |  |
| `detail[].loc` | `array<string | integer>` | No |  |  |
| `detail[].loc[]` | `string | integer` | No |  |  |
| `detail[].msg` | `string` | No |  |  |
| `detail[].type` | `string` | No |  |  |

- Authentication
- Parameters
- Responses
  - 200
  - 422
