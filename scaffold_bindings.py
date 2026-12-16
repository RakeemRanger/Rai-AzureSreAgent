import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TOKEN_PATTERN = re.compile(r"__[^_]+__")
CONFIG_PATTERN = re.compile(r"\$config\(([^)]+)\)")


def parameter_token(name):
    words = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name)
    words = re.sub(r"[^A-Za-z0-9]+", " ", words).split()
    return "__" + "".join(word[0].upper() + word[1:] for word in words) + "__"


def rooted_path(value):
    path = Path(value).expanduser()
    return path if path.is_absolute() else ROOT / path


def prompt_path(label, default):
    value = input(f"{label} [{default}]: ").strip() or default
    return rooted_path(value)


def prompt_token(parameter_name, used_tokens):
    default = parameter_token(parameter_name)
    while True:
        token = input(f"  Find token [{default}]: ").strip() or default
        if not TOKEN_PATTERN.fullmatch(token):
            print("  Token must be wrapped in double underscores, e.g. __AgentName__.")
        elif token in used_tokens:
            print("  That token is already assigned to another parameter.")
        else:
            return token


def prompt_config_path(token):
    while True:
        path = input(f"  Settings path for {token} (e.g. infrastructure.agentMsiName): ").strip()
        expression = f"$config({path})"
        if CONFIG_PATTERN.fullmatch(expression):
            return expression
        print("  Enter a non-empty dot-separated settings path.")


def compile_and_read_parameters(bicep_path):
    with tempfile.TemporaryDirectory(prefix="bicep-scaffold-") as temp_dir:
        arm_path = Path(temp_dir) / "main.json"
        subprocess.run(
            ["az", "bicep", "build", "--file", str(bicep_path), "--outfile", str(arm_path)],
            check=True,
        )
        arm_template = json.loads(arm_path.read_text(encoding="utf-8"))
    return arm_template.get("parameters", {})


def display_path(path):
    try:
        return path.relative_to(ROOT)
    except ValueError:
        return path


def scaffold(bicep_path, parameters_path, bindings_path):
    if not bicep_path.is_file():
        raise FileNotFoundError(f"Bicep file not found: {bicep_path}")

    parameters = compile_and_read_parameters(bicep_path)
    if not parameters:
        raise ValueError(f"No parameters found in compiled Bicep template: {bicep_path}")

    print(f"\nFound {len(parameters)} Bicep parameter(s) in {display_path(bicep_path)}.")
    parameter_values = {}
    reconcile = []
    used_tokens = set()

    for name, specification in parameters.items():
        default = specification.get("defaultValue")
        if default is not None:
            include = input(f"\n{name} ({specification['type']}) has a Bicep default. Bind an override? [y/N]: ").strip().lower()
            if include not in {"y", "yes"}:
                print("  Keeping the Bicep default.")
                continue
        else:
            print(f"\n{name} ({specification['type']}) requires a binding.")

        token = prompt_token(name, used_tokens)
        config_expression = prompt_config_path(token)
        used_tokens.add(token)
        parameter_values[name] = {"value": token}
        reconcile.append({"find": token, "replaceWith": config_expression})

    resource_group_path = input(
        "\nSettings path for deployment resource group [infrastructure.mainRgName]: "
    ).strip() or "infrastructure.mainRgName"
    resource_group_expression = f"$config({resource_group_path})"
    if not CONFIG_PATTERN.fullmatch(resource_group_expression):
        raise ValueError("Invalid resource-group config path.")

    parameter_template = {
        "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#",
        "contentVersion": "1.0.0.0",
        "parameters": parameter_values,
    }
    bindings = {
        "deployment": {"resourceGroupName": resource_group_expression},
        "reconcile": reconcile,
    }

    for output_path, content in ((parameters_path, parameter_template), (bindings_path, bindings)):
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {display_path(output_path)}")


def main():
    parser = argparse.ArgumentParser(description="Scaffold tokenized ARM parameters and release bindings from Bicep.")
    parser.add_argument("--bicep", default="infra/main.bicep", help="Bicep deployment entrypoint")
    parser.add_argument(
        "--parameters-output",
        default="ad-hoc/main.parameters.template.json",
        help="Tokenized ARM parameters template output",
    )
    parser.add_argument(
        "--bindings-output",
        default="ad-hoc/reconcileConfigs.json",
        help="Release bindings JSON output",
    )
    args = parser.parse_args()

    bicep_path = prompt_path("Bicep entrypoint", args.bicep)
    parameters_path = prompt_path("Parameters template output", args.parameters_output)
    bindings_path = prompt_path("Bindings output", args.bindings_output)
    scaffold(bicep_path, parameters_path, bindings_path)


if __name__ == "__main__":
    main()