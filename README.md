# RaiAgentic-AiPlatform

## Azure DevOps Pipeline

The unofficial and official builds are defined in `.pipelines/build/unofficial-build.yml` and `.pipelines/build/official-build.yml`. Both use the GitHub service connection `github.com_RakeemRanger (1)` to resolve the `RangerAi.GovernedPipelines` templates and compile the same Bicep entrypoint.

The pipeline extends `/v2/rai-arm-governed-pipeline.yml@templates` on `refs/heads/main`, selects `build-unofficial`, and supplies its own stage through `buildStages`. Template paths are relative to the referenced repository, not to the agent's source directory. Verify the service connection can access both repositories and that the required-template check matches the repository, ref, and path.

The unofficial build publishes `drop_raiagentice-aiplatofrom`; the official build publishes `drop_official-arm-template`. Each artifact contains the compiled `main.json` ARM template and tokenized `main.parameters.template.json`. The source token file is `infra/main.parameters.json`; the build copies it into the artifact. The governed templates add SBOM and Microsoft Security DevOps checks, plus signing for supported official artifact types.

## Running Python

The build's `Agent Build Bundle` PowerShell task runs `.pipelines/scripts/build/build.py` on a `windows-latest` agent. It uses `$(Build.SourcesDirectory)` for the single checkout and does not read environment settings.

The script uses `.pipelines/scripts/run_cmd.py` to compile Bicep. Command output is written to the job log; a missing command or nonzero exit fails Python and the PowerShell task. Compilation does not authenticate to Azure. Azure operations requiring authentication should use an appropriately scoped Azure service connection and an authenticated task.

The build selects Python 3.11 with `UsePythonVersion@0`, installs `test/requirements.txt`, and runs pytest over the entire `test` directory before creating the bundle. Test results are published in JUnit format, and failures prevent the bundle from being published.

The script copies `infra/main.parameters.json` without replacing tokens and compiles `infra/main.bicep` to `main.json`. The resulting artifact is independent of the target environment.

For local checks, use Python 3.11 and Azure CLI, then run:

```sh
python .pipelines/scripts/build/build.py --template infra/main.parameters.json \
	--bicep infra/main.bicep --output-directory /tmp/arm-bundle
python -m pip install -r test/requirements.txt
python -m pytest test
```

## Release And Reviews

Register `.pipelines/release/unofficial-release.yml` and `.pipelines/release/official-release.yml` as separate release pipelines. Their build resources are `RakeemRanger.RaiAgentic-AiPlatform` and `RakeemRanger.RaiAgentic-AiPlatform.Official`, respectively; register the official build pipeline with that name. Both callers select a settings environment and geography.

`.pipelines/release/templates/Rai.SreAgent.Reconcile.yml` is an app-owned steps template for the shared governed release to include after artifact download and settings checkout, before what-if. It uses `src/Deploy/RaiAgent/reconcileConfigs.json` to resolve tokens from the selected settings file into a temporary ARM parameter file and emits deployment context variables. It runs `az group create` only when the selected settings set `sreAgent.createResourceGroup` to `true` (prod); test and stage assume their groups already exist. The shared platform template must include this app template and consume `ArmParametersPath`, `ResolvedResourceGroupName`, and `ResolvedDeploymentLocation` for resource-group what-if/deployment. It must also forward `settingsEnvironment` for official releases. Until those platform changes are merged, these app release callers are prepared but the reconcile flow is not connected end-to-end.

Settings files are `src/Agentic/<environment>/<geography>-<environment>.json` in `Rai.Agentic.Settings`. The settings PR adds the test, stage, and prod eastus files. Prod is the only one configured to create its resource group. Keep secrets out of settings and rendered ARM parameters.

The `rai-arm-release` Azure DevOps environment is intended to require one approval from the `Ranger AI Release Approvers` group. Build jobs do not use that environment. Check the environment's **Approvals and checks** in Azure DevOps before relying on the gate.

The governed templates repository has a `CODEOWNERS` file. GitHub enforces owner review only when branch protection or a ruleset requires it; a PR author cannot approve their own PR. The release environment approval is separate from GitHub review.

## Extending Pipeline Scripts

Build and release can share Python utilities when both need them. A possible future layout is `.pipelines/python/pipeline_scripts/` with an `__init__.py`, shared modules, and separate build and release entry points. Add `.pipelines/python` to `PYTHONPATH`, then invoke modules with `python -m pipeline_scripts.build` or `python -m pipeline_scripts.release`. This package and release entry point are not implemented yet. If shared scripts live in the templates repository instead, check out that repository explicitly; a template reference alone does not make its scripts available to a job.

## Troubleshooting

- **Template not found:** Check the repository alias, ref, `.yml` extension, and repository-relative template path.
- **Settings path empty or missing:** Check both repository checkouts, `SETTINGS_PATH`, the selected environment, and runtime variable expansion in the task.
- **Import error:** Check the module name, checkout location, and Python import path. Build and release scripts share helpers under `.pipelines/scripts/`.
- **Command not found or command failure:** Check the agent's `PATH`, installed tools, and task log. On Windows, `run_command` resolves executables such as `az.cmd` using `PATH`.
- **Missing release artifacts:** Ensure the selected build publishes the expected ARM artifact and the shared post-build stage publishes the SBOM and SARIF evidence.

## References

- [Customize Python pipelines](https://learn.microsoft.com/en-us/azure/devops/pipelines/ecosystems/customize-python)
- [Use YAML templates](https://learn.microsoft.com/en-us/azure/devops/pipelines/process/templates)
- [Pipeline approvals and checks](https://learn.microsoft.com/en-us/azure/devops/pipelines/process/approvals)
- [Required code owner reviews](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners#codeowners-and-branch-protection)