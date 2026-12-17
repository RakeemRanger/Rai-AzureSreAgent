# Pipelines

Build and release pipelines that ship the Azure SRE Agent. Every change reaches an environment the same way: tested, built once, scanned, previewed, approved, then deployed.

```mermaid
flowchart LR
    A[Test and compile Bicep] --> B[Publish ARM bundle]
    B --> C[SBOM and security scan]
    C --> D[Release: what-if]
    D -->|approval| E[Release: deploy]
```

The pipelines extend the governed templates in [RangerAi.GovernedPipelines](https://github.com/RakeemRanger/RangerAi.GovernedPipelines) (`/v2/rai-arm-governed-pipeline.yml@templates`). This repo supplies only what is specific to the agent: the build stage and the release reconcile step. Template paths are relative to the referenced repository, not to the agent's source directory.

## Files

| File | Purpose |
| --- | --- |
| `build/unofficial-build.yml` | Build for day-to-day branches. Publishes `drop_raiagentice-aiplatofrom`. |
| `build/official-build.yml` | Build for releases. Publishes `drop_arm-template`, which the governed template signs and republishes as `drop_official-arm-template`. |
| `build/templates/BuildBundle.yml` | Shared build steps: install dependencies, run pytest, publish test results, build the bundle, publish the artifact. |
| `release/unofficial-release.yml` | Release for `test` and `stage`. Takes the build from the branch the release is run on. |
| `release/official-release.yml` | Release for `test`, `stage` and `prod`. Takes the official build from `main`. |
| `release/templates/Rai.SreAgent.Reconcile.yml` | Resolves environment settings into ARM parameters. Included by the governed release. |
| `scripts/` | Python used by the steps above. See [scripts/README.md](scripts/README.md). |

## Build

1. Python 3.11 is selected and `test/requirements.txt` is installed.
2. All tests under `test/` run. Results are published as the **Python tests** run, so they show as build health. A failing test stops the build before the bundle is created.
3. `scripts/build/build.py` compiles `infra/main.bicep` to `main.json` and copies the tokenized `infra/main.parameters.json` next to it as `main.parameters.template.json`.
4. The governed post-build stage generates an SPDX SBOM (`drop_sbom-manifest`) and runs Microsoft Security DevOps (`drop_code-analysis-logs`). Official builds are also signed where the artifact type supports it.

The bundle contains no environment values, so the same artifact is promoted through every environment.

## Release

Both release pipelines take an `environment` (`test`, `stage`, `prod` for official) and a `geography` (`eastus`).

1. **`ArmWhatIf` stage.** Checks out this repo and `Rai.Agentic.Settings`, downloads the bundle, SBOM and scan results, and validates them. The reconcile step then turns the selected settings file into a resolved parameter file and runs `az deployment group what-if` against it.
2. **`ArmDeploy` stage.** Repeats the reconcile step, re-runs what-if, then runs `az deployment group create`.

Each stage runs in the `rai-arm-release` environment, which requires one approval from the `Ranger AI Release Approvers` group. Builds never use that environment.

The reconcile step creates the resource group with `az group create` only when the settings file sets `sreAgent.createResourceGroup` to `true`. Otherwise the group must already exist.

## Registering in Azure DevOps

The four YAML files are registered as separate pipelines in project `RAI`, under the folder `\Rai.AzureSreAgent`. Each pipeline's default branch is `main`.

| Pipeline | Folder | YAML |
| --- | --- | --- |
| `Rai-AzureSreAgent-UnOfficial-Build` | `\Rai.AzureSreAgent\Build` | `build/unofficial-build.yml` |
| `Rai-AzureSreAgent-Official-Build` | `\Rai.AzureSreAgent\Build` | `build/official-build.yml` |
| `Rai-AzureSreAgent-Unofficial-Release` | `\Rai.AzureSreAgent\Release` | `release/unofficial-release.yml` |
| `Rai-AzureSreAgent-Official-Release` | `\Rai.AzureSreAgent\Release` | `release/official-release.yml` |

Each release's `source:` must name the build pipeline it consumes: `Rai-AzureSreAgent-Unofficial-Build` for the unofficial release and `Rai-AzureSreAgent-Official-Build` for the official release. Azure DevOps matches `source:` without regard to case, which is why `UnOfficial` and `Unofficial` both resolve.

If you rename a build pipeline, update `source:` in the matching release file. If two pipelines ever share a name, `source:` must include the folder path.

## Known gaps

- The governed templates do not yet verify that a build published test results. Today this is enforced only by `BuildBundle.yml`.
- The unofficial artifact name `drop_raiagentice-aiplatofrom` is a legacy spelling from the repository's former name. It appears in the unofficial build, the shared build steps and the unofficial release, so rename it in all three together.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Template not found | Repository alias, `ref`, `.yml` extension and the repository-relative path. |
| `Checkpoint.ExtendsCheck` fails before any task runs | The Azure DevOps required-template check does not match the repository, ref or path of the pipeline. |
| Release cannot find the artifact | The release `source:` name and `armArtifactName` against what the build published. |
| `Settings file not found` | The `RaiSettings` checkout and the file `src/Agentic/<env>/<geography>-<env>.json` in the settings repo. |
| `ResourceGroupNotFound` during what-if | The group does not exist and `createResourceGroup` is `false` for that environment. |
| `DefaultModel.Provider is invalid` in the deploy stage | `sreAgent.modelProvider` in the settings file is not an allowed value, for example `Microsoft Foundry` instead of `MicrosoftFoundry`. See [allowed values](../infra/README.md#allowed-values). What-if passes because it does not validate the provider. |
| `Could not parse the what-if output` | The governed template must pass `--no-pretty-print` to `az deployment ... what-if`; without it the CLI returns text. |
| `az` not found in a script | `run_command` resolves executables with `shutil.which`; check the agent `PATH`. |

## Run the build locally

Use Python 3.11 and Azure CLI:

```sh
python -m pip install -r test/requirements.txt
python -m pytest test
python .pipelines/scripts/build/build.py \
  --template infra/main.parameters.json \
  --bicep infra/main.bicep \
  --output-directory /tmp/arm-bundle
```

## References

- [Use YAML templates](https://learn.microsoft.com/en-us/azure/devops/pipelines/process/templates)
- [Pipeline approvals and checks](https://learn.microsoft.com/en-us/azure/devops/pipelines/process/approvals)
- [Pipeline resources](https://learn.microsoft.com/en-us/azure/devops/pipelines/process/resources)
