
---
title: "List Sandboxes | InstaVM Documentation"

Skip to main content

On this page

```text
GET /v1/sessions/sandboxes
```

List VMs (sandboxes) with optional metadata filtering.

This endpoint matches E2B's Sandbox.list() functionality.

Args:
metadata: JSON string of key-value pairs to filter by.
Example: '{"userId": "123", "env": "dev"}'
Filters using @> (contains) operator for GIN-indexed queries.
limit: Maximum number of results (1-1000, default: 100)

Returns:
List of sandbox info objects with:

- sandbox\_id: Unique VM identifier
- template\_id: Snapshot/template used (from parent\_snapshot\_ref)
- name: Template name (from parent\_snapshot\_ref or "default")
- metadata: User-defined key-value pairs
- started\_at: ISO timestamp when VM was started
- end\_at: ISO timestamp when VM will expire (if active)
- status: VM status ('active', 'killed', etc.)

Example:
GET /v1/sessions/sandboxes?metadata={"userId":"123"}

Response:
\[\
{\
"sandbox\_id": "vmid-abc-15",\
"template\_id": "snap2",\
"name": "snap2",\
"metadata": {"userId": "123", "env": "dev"},\
"started\_at": "2025-01-18T10:30:00",\
"end\_at": "2025-01-18T10:35:00",\
"status": "active"\
}\
\]

## Authentication ​

Requires authentication via: `OAuth2PasswordBearer`.

## Parameters ​

| Name | In | Type | Required | Description | Constraints |
| --- | --- | --- | --- | --- | --- |
| `metadata` | `query` | `string | null` | No | JSON string of metadata filters, e.g. '{"userId":"123"}' | nullable |
| `limit` | `query` | `integer` | No | Maximum number of results | default=100, min=1, max=1000 |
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
      "sandbox_id": {
        "type": "string",
        "title": "Sandbox Id"
      },
      "template_id": {
        "anyOf": [\
            "type": "string"\
          },\
            "type": "null"\
        ],
        "title": "Template Id"
      "name": {
        "title": "Name"
      "metadata": {
        "type": "object",
        "title": "Metadata"
      "started_at": {
        "title": "Started At"
      "end_at": {
        "title": "End At"
      "status": {
        "title": "Status"
      }
    "required": [\
      "sandbox_id",\
      "name",\
      "metadata",\
      "started_at",\
      "status"\
    "title": "VMSandboxInfo",
    "description": "Response model matching E2B's SandboxInfo structure."
  "title": "Response List Sandboxes V1 Sessions Sandboxes Get"

Field details:

| Field | Type | Required | Description | Constraints |
| --- | --- | --- | --- | --- |
| `[]` | `object` | Yes | Response model matching E2B's SandboxInfo structure. |  |
| `[].sandbox_id` | `string` | Yes |  |  |
| `[].template_id` | `string | null` | No |  | nullable |
| `[].name` | `string` | Yes |  |  |
| `[].metadata` | `object` | Yes |  |  |
| `[].started_at` | `string` | Yes |  |  |
| `[].end_at` | `string | null` | No |  | nullable |
| `[].status` | `string` | Yes |  |  |

### 422 ​

Validation Error



    "detail": {
          "loc": {
                  "type": "integer"\
              ]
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
