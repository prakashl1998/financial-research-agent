# Financial Research Agent

A small financial research agent that searches the web with Tavily and writes a
concise, evidence-grounded Markdown report with OpenAI. The workflow is
orchestrated with LangGraph and can run either as a local CLI or as an
Amazon Bedrock AgentCore-compatible HTTP runtime.

This project is for educational research only. It does not provide personalized
financial advice and does not execute trades.

## What it does

Input:

```text
one US public-company ticker or company name
```

Output:

- a concise Markdown report;
- source URLs used as evidence;
- for CLI runs, a saved file under `outputs/<company>-report.md`.

The report is generated from Tavily search results and must stay grounded in the
provided source evidence.

## Project structure

```text
.
├── src/financial_research_agent/   # application source code
├── Dockerfile                      # AgentCore-compatible container image
├── .dockerignore                   # files excluded from Docker builds
├── .env.example                    # environment variable template
├── pyproject.toml                  # Python project and dependency config
├── uv.lock                         # locked dependency versions
└── README.md
```

## Prerequisites

- Python 3.11
- `uv`
- Tavily API key
- OpenAI API key
- Docker Desktop, only if building/running the container
- AWS access, only if deploying to ECR or AgentCore Runtime

## Environment variables

Create a local `.env` file from the example:

```bash
cp .env.example .env
```

Fill in:

```text
OPENAI_API_KEY=your_openai_key
TAVILY_API_KEY=your_tavily_key
OPENAI_MODEL=gpt-5.4-mini
LOG_LEVEL=INFO
```

Do not commit `.env`. It is intentionally ignored by Git and excluded from the
Docker build context.

## Install dependencies

```bash
uv sync
```

This creates a local virtual environment and installs the project from the
locked dependency file.

## Run locally as a CLI

```bash
uv run financial-research Microsoft
```

Expected behavior:

- Tavily performs a live web search.
- OpenAI generates the report.
- The Markdown report prints in the terminal.
- A copy is saved under `outputs/microsoft-report.md`.

This command uses paid Tavily/OpenAI API calls.

## Run locally as an AgentCore-style HTTP server

Start the server:

```bash
uv run python -m financial_research_agent.agentcore_app
```

Free health check:

```bash
curl http://127.0.0.1:8080/ping
```

Invoke the agent:

```bash
curl -X POST http://127.0.0.1:8080/invocations \
  -H "Content-Type: application/json" \
  -d '{"company_query":"Microsoft"}'
```

The `/invocations` request uses paid Tavily/OpenAI API calls.

## Build the Docker image

AgentCore Runtime expects a Linux ARM64 image.

```bash
docker buildx build \
  --platform linux/arm64 \
  --tag financial-research-agent:local \
  --load \
  .
```

## Run the Docker container locally

For a free health check, run without API keys:

```bash
docker run --rm \
  --name financial-research-agent \
  --platform linux/arm64 \
  --publish 8080:8080 \
  financial-research-agent:local
```

Then check:

```bash
curl http://127.0.0.1:8080/ping
```

For a real invocation, pass runtime environment variables:

```bash
docker run --rm \
  --name financial-research-agent \
  --platform linux/arm64 \
  --publish 8080:8080 \
  --env-file .env \
  financial-research-agent:local
```

Then call:

```bash
curl -X POST http://127.0.0.1:8080/invocations \
  -H "Content-Type: application/json" \
  -d '{"company_query":"Microsoft"}'
```

## Deploying to AgentCore Runtime

High-level flow:

1. Build the `linux/arm64` Docker image.
2. Push the image to Amazon ECR.
3. Create an AgentCore Runtime in the AWS Console.
4. Use the ECR image URI as the runtime image.
5. Configure runtime environment variables:
   - `OPENAI_API_KEY`
   - `TAVILY_API_KEY`
   - `OPENAI_MODEL`
   - `LOG_LEVEL`
6. Invoke the runtime with:

```json
{"company_query": "Microsoft"}
```

For production use, move API keys out of plaintext runtime environment
variables and load them from AWS Secrets Manager with a least-privilege
execution role.

## Important safety notes

- Never commit `.env` or real API keys.
- Do not bake secrets into the Docker image.
- `GET /ping` is a health check and does not call Tavily/OpenAI.
- `POST /invocations` with a valid `company_query` calls Tavily/OpenAI.
- Reports are educational and are not investment advice.
