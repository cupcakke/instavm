
---
title: "Resize Pty Session | InstaVM Documentation"

Skip to main content

On this page

```text
POST /v1/sessions/{session_id}/pty/sessions/{pty_id}/resize
```

Resize a PTY session terminal.

## Authentication ​

Requires authentication via: `OAuth2PasswordBearer`.

## Parameters ​

| Name | In | Type | Required | Description | Constraints |
| --- | --- | --- | --- | --- | --- |
| `session_id` | `path` | `string` | Yes |  |  |
| `pty_id` | `path` | `string` | Yes |  |  |
| `X-API-Key` | `header` | `string | null` | No |  | nullable |

## Responses ​

### 200 ​

Successful Response

#### application/json ​

Resolved schema:

```json
{}

### 422 ​

Validation Error



{
  "properties": {
    "detail": {
      "items": {
          "loc": {
              "anyOf": [\
                {\
                  "type": "string"\
                },\
                  "type": "integer"\
                }\
              ]
            },
            "type": "array",
            "title": "Location"
          "msg": {
            "type": "string",
            "title": "Message"
          "type": {
            "title": "Error Type"
          }
        "type": "object",
        "required": [\
          "loc",\
          "msg",\
          "type"\
        ],
        "title": "ValidationError"
      "title": "Detail"
  "title": "HTTPValidationError"

Field details:

| Field | Type | Required | Description | Constraints |
| --- | --- | --- | --- | --- |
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
