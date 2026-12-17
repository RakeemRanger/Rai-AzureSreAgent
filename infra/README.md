# Infrastructure

Bicep that deploys the Azure SRE Agent and the managed identity it runs as. Deploy it only through the release pipeline (see [../.pipelines/README.md](../.pipelines/README.md)); there are no environment values in this folder.

## Layout

| File | Scope | Creates |
| --- | --- | --- |
| `main.bicep` | resource group | Entry point. Calls the two modules below. |
| `identity/msi.bicep` | resource group | User-assigned managed identity (`Microsoft.ManagedIdentity/userAssignedIdentities`). |
| `agent/agent.bicep` | resource group | The SRE agent (`Microsoft.App/agents`), assigned the identity both as the resource identity and as `actionConfiguration.identity`. Outputs `agentEndpoint`, `agentId` and `agentClientId`. |
| `main.parameters.json` | n/a | Parameter **template**. Every value is a token such as `__AgentName__`. |

`main.json` is the compiled ARM template. It is build output and is git-ignored.

## Parameters

Each `main.bicep` parameter is filled from the settings repo through the token and binding below.

| Parameter | Token | Settings key (`sreAgent.`) |
| --- | --- | --- |
| `region` | `__AgentRegion__` | `geography.azure_name` |
| `msi_name` | `__AgentMsiName__` | `agentMsiName` |
| `sreAgentName` | `__AgentName__` | `sreAgentName` |
| `agentMode` | `__AgentMode__` | `agentMode` |
| `agentAccesLevel` | `__AgentAccessLevel__` | `accessLevel` |
| `agentModelProvider` | `__AgentModelProvider__` | `modelProvider` |
| `agentDefaultModel` | `__AgentDefaultModel__` | `defaultModelName` |
| `agentUpgradeChannel` | `__AgentUpgradeChannel__` | `upgradeChannel` |

Parameter names are spelled exactly as in the Bicep (`agentAccesLevel`, and `msiNname` inside the identity module). Keep the spelling when you reference them.

### Allowed values

Azure validates these when the agent is created, so a wrong value fails the deployment stage after a successful what-if.

| Setting (`sreAgent.`) | Allowed values |
| --- | --- |
| `agentMode` | `Review`, `Autonomous`, `ReadOnly` |
| `accessLevel` | `Low`, `High` |
| `upgradeChannel` | `Stable`, `Preview` |
| `modelProvider` | `MicrosoftFoundry`, `Anthropic`, `OpenAI` (no space) |

`modelProvider` values come from the deployment service's error message; the others come from the [`Microsoft.App/agents` reference](https://learn.microsoft.com/en-us/azure/templates/microsoft.app/agents). What-if does not catch an invalid provider, so check the value before you release.

## Defaults and permissions

- Settings currently deploy the agent in `Review` mode with `Low` access in every environment. In `Review` mode an SRE Agent Administrator approves Azure infrastructure write actions before they run. See [run modes](https://learn.microsoft.com/en-us/azure/sre-agent/run-modes).
- Run mode is also set per response plan and per scheduled task, where Microsoft's default is `Autonomous`. Set those to `Review` for production.
- `actionConfiguration.identity` is set to the same managed identity, so actions run as it. It was added in commit `99eebb9`.
- This deployment creates the identity but does **not** assign RBAC roles itself. Microsoft's docs say an agent whose identity has no role assignments can do nothing; what the service assigns by default to an agent created from Bicep is not documented here, so check the identity's role assignments in Azure. Grant it access to the resource groups the agent should investigate separately. See [agent permissions](https://learn.microsoft.com/en-us/azure/sre-agent/permissions).

## Build and validate

```sh
az bicep build --file infra/main.bicep --outfile /tmp/main.json
```

The Bicep compiles without errors. If your Bicep CLI reports `BCP081` for `Microsoft.App/agents@2026-07-01`, it is a missing-type-definition warning rather than an error; `az bicep upgrade` updates the CLI. The resource schema is in the [`Microsoft.App/agents` reference](https://learn.microsoft.com/en-us/azure/templates/microsoft.app/agents).

## Add a parameter

1. Add the `param` to `main.bicep` (and the module that uses it).
2. Add a token to `main.parameters.json`.
3. Add a rule for the token in `src/Deploy/RaiAgent/reconcileConfigs.json`.
4. Add the setting to every environment file in the settings repo.
5. Run the tests. Unbound tokens and unused rules fail the resolver.
