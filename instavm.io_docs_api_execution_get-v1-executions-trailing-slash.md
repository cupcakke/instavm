
---
title: "List All | InstaVM Documentation"

Skip to main content

On this page

```text
GET /v1/executions/
```

## Authentication ​

Requires authentication via: `OAuth2PasswordBearer`.

## Parameters ​

| Name | In | Type | Required | Description | Constraints |
| --- | --- | --- | --- | --- | --- |
| `X-API-Key` | `header` | `string | null` | No |  | nullable |

## Responses ​

### 200 ​

Successful Response

#### application/json ​

Resolved schema:

```json
{
  "type": "array",
  "items": {
    "properties": {
      "id": {
        "type": "integer",
        "title": "Id"
      },
      "microvm_id": {
        "anyOf": [\
          {\
            "type": "string"\
          },\
            "type": "null"\
          }\
        ],
        "title": "Microvm Id"
      "session_id": {
            "type": "string",\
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
      "microvm_id",\
      "session_id",\
      "is_complete",\
      "cpu_time",\
      "execution_time",\
      "created_at"\
    "title": "TaskRead"
  "title": "Response List All V1 Executions  Get"

Field details:

| Field | Type | Required | Description | Constraints |
| --- | --- | --- | --- | --- |
| `[]` | `object` | Yes |  |  |
| `[].id` | `integer` | Yes |  |  |
| `[].microvm_id` | `string | null` | Yes |  | nullable |
| `[].session_id` | `string | null` | Yes |  | format=uuid, nullable |
| `[].is_complete` | `boolean | null` | Yes |  | nullable |
| `[].cpu_time` | `number | null` | Yes |  | nullable |
| `[].execution_time` | `number | null` | Yes |  | nullable |
| `[].created_at` | `string | null` | Yes |  | format=date-time, nullable |

### 422 ​

Validation Error



    "detail": {
          "loc": {
                  "type": "integer"\
              ]
            "title": "Location"
          "msg": {
            "type": "string",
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
