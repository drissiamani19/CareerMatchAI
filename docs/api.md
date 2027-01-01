# 🔌 API cookbook

[← Overview](../README.md) · [OpenAPI](openapi.json) · [Azure setup](azure.md)

Start the server and open a second terminal at the project root. Send JSON using UTF-8. For PDF or Word documents, copy the relevant text and remove identifiers first.

## 🧩 Find skill mentions

Send the following body to **POST /v1/skills**.

```json
{"cv_text": "Used sklearn and k8s for projects."}
```

The response is `["Kubernetes", "scikit-learn"]`. This route reads only the built-in skill vocabulary. It does not call Azure.

## 🎯 Compare jobs

Run the catalog example from PowerShell.

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/v1/match -Method Post -ContentType application/json -InFile examples/profile.json | ConvertTo-Json -Depth 8
```

Or use curl to compare a custom role.

```bash
curl -sS http://127.0.0.1:8000/v1/match \
  -H 'Content-Type: application/json' --data-binary @examples/custom.json
```

### Example custom request

```json
{
  "cv_text": "Built Python APIs with FastAPI for document search.",
  "jobs": [
    {
      "id": "role-1",
      "title": "Search Engineer",
      "description": "Build semantic search APIs for technical documents.",
      "skills": ["Python", "FastAPI", "Azure AI Search"]
    }
  ],
  "top_k": 1
}
```

The service detects Python and FastAPI, giving 2/3 skill coverage. It flags Azure AI Search for review. The similarity component depends on the active provider.

### Input contract

| Field | Constraints |
|---|---|
| cv_text | Required plain text, 15–6,000 characters |
| jobs | Omit or set to null for the catalog. A list of 1–20 custom jobs replaces it. |
| top_k | Integer from 1 to 20, default 3. Returns at most the number of submitted jobs. |
| jobs[].id | Unique, 1–48 letters from A–Z or a–z, digits, hyphens or underscores |
| jobs[].title | 2–120 characters |
| jobs[].description | 15–2,000 characters |
| jobs[].skills | 1–20 distinct terms, each 1–60 characters. List each requirement once. |

Extra fields are rejected. Both POST endpoints accept `cv_text`. Only the match endpoint accepts `jobs` and `top_k`.

### Reading results

- **provider** identifies the text comparison method. **jobs_compared** counts all roles before truncation.
- **matches** contains the ranked roles, scores, skill lists and a suggested next step.
- **recurring_gaps** counts exact skill labels absent from the CV across at least two returned roles. Use consistent labels across custom postings.

See the [complete response](../examples/result.json). For HTTP 422, inspect each error's `loc` and `msg`. For provider errors, see [Azure troubleshooting](azure.md).
