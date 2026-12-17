# Rai-AzureSreAgent

Leveraging Azure SRE Agent to achieve **zero toil in production environments**.

This repository deploys the [Azure SRE Agent](https://learn.microsoft.com/en-us/azure/sre-agent/overview) as code, through governed pipelines, so the agent that takes over operational toil is itself repeatable, reviewed and auditable.

## The problem: toil

Toil is operational work that is manual, repetitive, automatable, and grows with the service without leaving anything better behind. On-call engineers spend much of their time on it:

- Hunting through alerts, dashboards, logs and tickets to work out what changed and why a service is degraded.
- Correlating an incident with a recent deployment by hand.
- Running the same health checks and compliance sweeps on a schedule.
- Rediscovering fixes that someone solved before but never wrote down.

## The value

Azure SRE Agent investigates alongside the team. On an alert it queries your monitoring tools, correlates signals, identifies a probable cause, and proposes a mitigation. It can also run scheduled checks and answer questions about the environment, and it retains context from earlier investigations.

```mermaid
flowchart LR
    A[Alert fires] --> B[Agent gathers signals<br/>and correlates changes]
    B --> C[Probable cause<br/>and proposed fix]
    C --> D{Review mode}
    D -->|Engineer approves| E[Agent applies mitigation]
    D -->|Engineer declines| F[Engineer handles it]
```

The engineer moves from **investigating** to **deciding**. The agent does the gathering, and a person approves anything that changes the environment.

## Goals

| Goal | What it means here |
| --- | --- |
| Less time to understand an incident | Engineers start from a root-cause hypothesis and supporting evidence, not a blank screen. |
| Fewer repetitive tasks done by hand | Routine checks and sweeps run on a schedule instead of from a person's calendar. |
| Knowledge that outlives the person | Prior root causes and resolutions are reused rather than rediscovered. |
| Safe by default | The agent is deployed gated: `Review` mode, `Low` access level, `Stable` channel and one named managed identity. See [Gating the agent](#gating-the-agent). |
| The agent itself has no toil | No hand-built environments: every agent is deployed from the same tested artifact by the same pipeline. |

These are intended outcomes, not measured results. Useful measures to track are time to first root-cause hypothesis, the share of incidents that needed no manual investigation, and the share of changes deployed through the pipeline.

## How it is delivered

Every change follows one path: **test, build once, scan, preview, approve, deploy.** The same artifact is promoted through `test`, `stage` and `prod`, and environment values come from a separate settings repository, so nothing is edited by hand per environment.

## Gating the agent

Zero toil is the destination. Trust is earned on the way there. The agent is deployed with deliberately restrictive settings so that it is reliable first and powerful later. Each setting below is code, so it is previewed by what-if and approved before it reaches an environment.

| Azure property | Deployed value | What it gates |
| --- | --- | --- |
| `actionConfiguration.mode` | `Review` | The agent proposes; an SRE Agent Administrator approves Azure infrastructure write actions before they run. |
| `actionConfiguration.accessLevel` | `Low` | The lower of the two access levels (`Low`, `High`). The agent starts with the least reach. |
| `actionConfiguration.identity` | The environment's managed identity, for example `rai-sre-agent-eastus-test-msi` | Actions run as one named, auditable identity. This repository assigns it no roles itself, so check its role assignments in Azure to confirm exactly what it can reach. |
| `defaultModel` | Provider `MicrosoftFoundry`, name `Automatic` | The same provider and model selection in every environment, so behaviour is comparable from test to prod. |
| `upgradeChannel` | `Stable` | The agent receives stable releases only, not `Preview` features, for reliability. |

These values are identical in `test`, `stage` and `prod`. Run mode is also set per response plan and per scheduled task, where Microsoft's default is `Autonomous`. This repository sets the agent-level mode only, so set each plan and task to `Review` as well.

Raising any of these settings is itself a gated change: it is an edit to the settings file in `Rai.Agentic.Settings`, deployed through the same what-if preview and approval. Reviewers see the property change, for example `Review` to `Autonomous`, before it applies.

### Earning trust

The agent has to earn read-write, `High` access. We do not raise it on confidence; we raise it on evidence.

```mermaid
flowchart LR
    A[Review and Low<br/>observe and approve] --> B[Evaluation suite<br/>passes]
    B --> C[Autonomous for one<br/>narrow task in test]
    C --> D[Stage, then prod]
    D --> E[Consider High access<br/>and narrow RBAC roles]
```

1. **Observe.** Run in `Review` and `Low` and watch what the agent proposes. Microsoft's guidance is to observe for two to four weeks and move only the patterns you consistently approve to `Autonomous`.
2. **Build an evaluation suite.** This does not exist yet, and nothing is elevated until it does. It should replay a fixed set of incident and scheduled-task scenarios with known good outcomes, and run on every settings change and agent upgrade. Candidate measures: root-cause accuracy against the cause a human confirmed, the share of proposed actions that were approved, unsafe or out-of-scope proposals (the target is zero), and time to first hypothesis.
3. **Elevate one thing at a time.** Start with a single narrow task in `test`, then `stage`, then `prod`, using the same artifact. Consider `accessLevel: High` and any RBAC roles only after autonomous behaviour has been consistent, and grant roles at resource-group scope.
4. **Keep the way back.** Rollback is a revert of the settings file followed by a release, through the same gates.

Until the evaluation suite exists, the settings stay as they are.

## Controls

| Control | Where it is enforced |
| --- | --- |
| Governed pipeline templates are required | `RangerAi.GovernedPipelines` and the Azure DevOps required-template check. |
| Tests gate the build, and results show as build health | [.pipelines](.pipelines/README.md) |
| SBOM generated and security scan must pass | Governed post-build stage. |
| What-if preview before every deployment | Governed release stages. |
| Human approval before preview and before deploy | `rai-arm-release` environment, `Ranger AI Release Approvers`. |
| Infrastructure is code, with no secrets in settings | [infra](infra/README.md) and the settings repository. |
| Agent is gated: `Review` mode, `Low` access, `Stable` channel, named identity | Environment settings, applied by [infra](infra/README.md). See [Gating the agent](#gating-the-agent). |

## Repository map

Each folder has its own README with the detail.

| Folder | Purpose |
| --- | --- |
| [.pipelines](.pipelines/README.md) | Build and release pipelines and how to register and troubleshoot them. |
| [.pipelines/scripts](.pipelines/scripts/README.md) | Python used by the pipelines. |
| [infra](infra/README.md) | Bicep for the agent and its managed identity. |
| [src](src/README.md) | Binding manifest that maps environment settings to infrastructure parameters. |
| [test](test/README.md) | Tests that gate every build. |

## Related repositories

| Repository | Role |
| --- | --- |
| `RangerAi.GovernedPipelines` | Shared pipeline templates that enforce the controls above. |
| `Rai.Agentic.Settings` | Per-environment values: `src/Agentic/<environment>/<geography>-<environment>.json`. |

## Scope today

This repository deploys the agent and its identity. It does not yet configure incident connections, runbooks, skills or role assignments, so the agent needs those set up before it can investigate your resources. Grant the managed identity only the access the agent needs.

This repository was previously named `RaiAgentic-AiPlatform`. Its Azure DevOps pipelines are now named `Rai-AzureSreAgent-*`; see [.pipelines](.pipelines/README.md#registering-in-azure-devops). The unofficial artifact name `drop_raiagentice-aiplatofrom` still uses the old spelling.

## References

- [Overview of Azure SRE Agent](https://learn.microsoft.com/en-us/azure/sre-agent/overview)
- [Run modes](https://learn.microsoft.com/en-us/azure/sre-agent/run-modes)
- [Agent permissions](https://learn.microsoft.com/en-us/azure/sre-agent/permissions)
