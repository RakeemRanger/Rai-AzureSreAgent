# Pipeline scripts

Python used by the build and release pipelines. Pipeline steps call these scripts rather than embedding logic in YAML, so they can be tested with pytest (see [../../test/README.md](../../test/README.md)).

| Script | Used by | What it does |
| --- | --- | --- |
| `build/build.py` | Build | Compiles `infra/main.bicep` to `main.json` and copies the parameter template beside it. |
| `release/resolve_deployment.py` | Release | Replaces tokens in the parameter template with environment settings and writes the deployment context. |
| `run_cmd.py` | Both | `run_command`: runs an external command and raises if it fails. |

## build/build.py

```sh
python .pipelines/scripts/build/build.py \
  --template infra/main.parameters.json \
  --bicep infra/main.bicep \
  --output-directory <dir>
```

Writes `main.json` and `main.parameters.template.json` to `<dir>`. It fails if either input is missing. It does not read environment settings or authenticate to Azure.

## release/resolve_deployment.py

```sh
python .pipelines/scripts/release/resolve_deployment.py \
  --settings <settings.json> \
  --bindings src/Deploy/RaiAgent/reconcileConfigs.json \
  --template <main.parameters.template.json> \
  --parameters-output <resolved.parameters.json> \
  --context-output <deployment-context.json>
```

Inputs and rules:

- The template holds tokens such as `__AgentName__`; the bindings file maps each token to a settings path written `$config(dotted.path)`. See [src/README.md](../../src/README.md).
- It fails on a token with no rule, a rule whose token is not in the template, a missing settings path, or an empty value.
- `--context-output` receives `resourceGroupName`, `location` and `createResourceGroup`, which the release uses to run what-if and, when allowed, create the group.

## run_cmd.py

`run_command(cmd)` resolves the executable with `shutil.which` so Windows shims such as `az.cmd` are found, then runs it and raises on a nonzero exit.

## Import path

Scripts import each other as `scripts.…`, with `.pipelines` added to `sys.path`. Tests do the same in `test/unit/test_build_dependancies.py`.

## Shared automation

`run_cmd.py` and `resolve_deployment.py` are not specific to this agent and are candidates to move to a shared CI/CD automation repository. Until that exists they live here.
