import json
import sys
import argparse
import subprocess
import os
import shutil
from pathlib import Path

CMD_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CMD_ROOT))
from scripts.run_cmd import run_command



class BuildAgent:
    """
    RAI Agentic Build
    """
    def __init__(self):
       self.root_path = Path(__file__).resolve().parents[3]

    def fetch_bicep_files(self, ):
        bicep_root = self.root_path / 'infra'
        bicep_files = []
        for path in bicep_root.rglob('*.bicep'):
            if path.is_file():
                bicep_files.append(path)
        return bicep_files

    def run_test(self, ):
        unit_test_path = self.root_path / 'test' / 'unit'
        run_command(['echo', f'Running RaiAgentic-AiPlatform Unit Test in {unit_test_path}'])
        return run_command(['pytest', '-m', unit_test_path])

    def create_arm_bundle(self, parameter_template, bicep_entrypoint, output_directory):
        parameter_template = Path(parameter_template)
        bicep_entrypoint = Path(bicep_entrypoint)
        output_directory = Path(output_directory)
        if not parameter_template.is_file():
            raise FileNotFoundError(f'Parameter template not found: {parameter_template}')
        if not bicep_entrypoint.is_file():
            raise FileNotFoundError(f'Bicep entrypoint not found: {bicep_entrypoint}')

        output_directory.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(parameter_template, output_directory / 'main.parameters.template.json')
        arm_output = output_directory / 'main.json'
        run_command([
            'az', 'bicep', 'build',
            '--file', str(bicep_entrypoint),
            '--outfile', str(arm_output),
        ])
        print(f'Created ARM build bundle in {output_directory}')
    
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--test')
    parser.add_argument('--template')
    parser.add_argument('--bicep')
    parser.add_argument('--output-directory')
    args = parser.parse_args()
    if args.test == 'valid':
        build = BuildAgent()
        paths = build.fetch_bicep_files()
        if not paths:
            print(f'No Bicep files found under {build.root_path / "infra"}')
        for path in paths:
            print(path)
        entrypoint = build.root_path / 'infra' / 'main.bicep'
        if entrypoint in paths:
            output = entrypoint.with_suffix('.json')
            run_command(['az', 'bicep', 'build', '--file', str(entrypoint), '--outfile', str(output)])
            build.run_test()
    elif args.template and args.bicep and args.output_directory:
        BuildAgent().create_arm_bundle(args.template, args.bicep, args.output_directory)
    else:
        parser.error('Provide --test valid or all of --template, --bicep, and --output-directory.')


if __name__ == '__main__':
    main()
