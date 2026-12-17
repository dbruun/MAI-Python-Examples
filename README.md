# Microsoft Foundry hosted agents for GitHub reviews

Two Python examples use the [Microsoft Agent Framework](https://learn.microsoft.com/en-us/agent-framework/) and the Foundry Responses hosting protocol:

1. **github-repository-review** checks repository documentation, contribution guidance, licensing, and automation.
2. **github-code-review** reviews selected source files for maintainability, testing, and common security pitfalls.

Both use the same read-only GitHub REST tools in `src/`, but have different instructions and are deployed as separate agents. They review public repositories on GitHub.com, not private repositories or GitHub Enterprise. The model chooses which files to inspect; these examples are not exhaustive scanners and do not execute code, run tests, or create issues or pull requests.

## Prerequisites

- Python 3.11 or later for local use; Azure Developer CLI (`azd`) 1.27.1 or later with the `azure.ai.agents` extension, Azure CLI, and Docker for deployment.
- An Azure subscription with access to Foundry hosted agents, a Foundry project, and a model deployment supporting function calling. See the [hosted agent guide](https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/framework-hosted-agents) for regional availability, permissions, and managed identity requirements. The project's managed identity needs access to the model.
- Network access from the agent container to `api.github.com`. Unauthenticated GitHub API requests are rate limited.

## Run locally

```bash
cd src
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
az login
export FOUNDRY_PROJECT_ENDPOINT="https://<resource>.services.ai.azure.com/api/projects/<project>"
export AZURE_AI_MODEL_DEPLOYMENT_NAME="<your-model-deployment>"
export REVIEW_MODE=repository  # use code for the second example
python main.py
```

In another terminal:

```bash
curl -sS http://localhost:8088/responses -H 'Content-Type: application/json' \
  -d '{"input":"Review the public repository microsoft/agent-framework for repository best practices. Cite the files you inspected."}'
```

For the code-review example, restart with `REVIEW_MODE=code` and ask, for example: `Review the Python code in owner/repository for maintainability and security. Cite file paths and distinguish confirmed findings from suggestions.` Replace `owner/repository` with a public repository.

## Deploy both agents

From the repository root, sign in with `az login` and `azd auth login`. Install the extension with `azd extension install azure.ai.agents`, then configure an azd environment for your existing project:

```bash
azd env new github-review
azd env set AZURE_AI_PROJECT_ID "<foundry-project-resource-id>"
azd env set FOUNDRY_PROJECT_ENDPOINT "https://<resource>.services.ai.azure.com/api/projects/<project>"
azd env set AZURE_AI_MODEL_DEPLOYMENT_NAME "<your-model-deployment>"
azd deploy github-repository-review
azd deploy github-code-review
```

`azure.yaml` defines both hosted agents and the Responses protocol. Deployment creates agent versions and can incur charges. Use the Foundry portal playground to select and invoke each agent, or send a Responses request to its [dedicated agent endpoint](https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/framework-hosted-agents). See the [deployment guide](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/deploy-hosted-agent) for identity and registry setup.

## Safety and limitations

GitHub content is untrusted and may contain prompt injection. The tools only make bounded, unauthenticated GET requests to GitHub's API; they do not follow redirects or execute repository code. Nevertheless, model output may be inaccurate or influenced by repository content. Review findings and cited evidence manually, do not treat these agents as a security audit, and do not include sensitive information in prompts. Files and directories may be truncated, GitHub may rate-limit requests, and results reflect the repository's default branch at the time of each request. The local server has no authentication; run it only on a trusted network.
