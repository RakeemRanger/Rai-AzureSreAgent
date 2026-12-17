# Source

Deployment configuration that connects the infrastructure to environment settings.

## Deploy/RaiAgent/reconcileConfigs.json

The binding manifest read by the release's reconcile step. It tells `resolve_deployment.py` which setting fills each token in `infra/main.parameters.json`, and which resource group to deploy to.

```json
{
  "deployment": {
    "resourceGroupName": "$config(sreAgent.mainRgName)",
    "location": "$config(sreAgent.geography.azure_name)",
    "createResourceGroup": "$config(sreAgent.createResourceGroup)"
  },
  "reconcile": [
    { "find": "__AgentName__", "replaceWith": "$config(sreAgent.sreAgentName)" }
  ]
}
```

- `deployment` selects the resource group, location, and whether the release may create the group.
- `reconcile` has one rule per token. `find` is a token like `__AgentName__`. `replaceWith` must be `$config(path.to.setting)`; anything else is rejected.
- Tokens must be unique, every token in the template needs a rule, and every rule must be used.

The full token list is in [../infra/README.md](../infra/README.md).

## Where settings come from

Values live in the `Rai.Agentic.Settings` repository, one file per environment and geography:

```
src/Agentic/<environment>/<geography>-<environment>.json
```

The release selects the file from its `environment` and `geography` parameters and reads the keys under `sreAgent`. Keep secrets out of settings and out of resolved parameter files.
