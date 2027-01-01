# ☁️ Connect Azure OpenAI

[← Overview](../README.md) · [API guide](api.md) · [Architecture](design.md)

The FastAPI process runs on your machine or in Docker. In Azure mode, the embedding computation runs in your Azure resource. This project does not provision infrastructure or host the API automatically.

## 1 · Prepare the deployment

Use an existing Azure OpenAI embedding deployment or create one where your subscription has model access and quota. A deployment of `text-embedding-3-large` is suitable. A chat deployment cannot serve this endpoint.

Record the resource endpoint, the deployment name and an API key from the same resource. This adapter uses key authentication. A resource with key access disabled requires a different authentication adapter.

## 2 · Set private configuration

From the repository root, copy the template once. Skip this step if you already have a private configuration file.

```powershell
Copy-Item .env.example .env
```

On macOS or Linux use `cp .env.example .env`. Edit the copy locally.

| Setting | Value |
|---|---|
| MATCH_PROVIDER | azure |
| AZURE_OPENAI_ENDPOINT | Resource root such as `https://YOUR-RESOURCE.openai.azure.com` |
| AZURE_OPENAI_EMBEDDING_DEPLOYMENT | Name you assigned to the embedding deployment |
| AZURE_OPENAI_API_KEY | Private resource key |

The adapter accepts HTTPS resource roots ending in `.openai.azure.com` or `.services.ai.azure.com`. It appends `/openai/v1/embeddings` itself. Do not include an API path or query string.

Restart Uvicorn after changing the file. Existing shell variables take priority over the file. The repository excludes `.env` from Git and from the Docker build context. Keep the checked-in template empty of credentials.

## 3 · Verify a live request

Start the server as described in the README. Run these commands in a second PowerShell window using the fictional sample.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
$result = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/v1/match -ContentType application/json -InFile examples/profile.json
$result.provider
$result.matches | Format-Table title, score, skill_coverage, text_similarity
```

Health reports configuration only. A successful match with provider `azure` verifies that the API received usable vectors. Scores may differ from the local example. The service never switches silently to local mode.

## 4 · Understand cost and privacy

Each match sends one batch containing the full CV and every role's title, description and skills. The server recomputes embeddings on every call. Lowering `top_k` reduces returned results only. To reduce input volume, submit fewer custom jobs. Check usage and quota in your Azure resource. To stop sending data to Azure, set the provider to `local` and restart.

## 🛠️ Troubleshooting

| Response | Check |
|---|---|
| 422 | Review request fields and length limits. |
| 502 | Verify the resource, key, deployment type, input token limits and network access. |
| 503 | Read the detail field for configuration errors or a quota limit. |
| 504 | Check connectivity and retry later. The HTTP client uses a 25-second timeout per operation. |

[Microsoft Learn · Azure OpenAI embeddings REST reference](https://learn.microsoft.com/en-us/rest/api/microsoft-foundry/azureopenai/embeddings)
