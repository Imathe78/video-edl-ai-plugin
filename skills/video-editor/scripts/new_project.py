#!/usr/bin/env python3
"""
new_project.py — Creates a new project with a standard folder structure.

Usage:
    python new_project.py <project_name> [--base-dir <path>]

By default creates the project in CWD/projects/<project_name>.
With --base-dir, creates in <base-dir>/<project_name>.
"""

import argparse
import json
import os
import sys
from datetime import datetime


def main():
    parser = argparse.ArgumentParser(
        description="Create a new video editing project."
    )
    parser.add_argument("project_name", help="Project name")
    parser.add_argument(
        "--base-dir",
        default=None,
        help="Base directory for the project (default: CWD/projects/)",
    )
    args = parser.parse_args()

    # Determine base path (CWD/projects/ by default)
    if args.base_dir:
        projects_dir = os.path.abspath(args.base_dir)
    else:
        projects_dir = os.path.join(os.getcwd(), "projects")

    project_path = os.path.join(projects_dir, args.project_name)

    # Validate name doesn't contain path separators (path traversal)
    if args.project_name != os.path.basename(args.project_name) or args.project_name in (".", ".."):
        print("Error: project name cannot contain path separators.", file=sys.stderr)
        sys.exit(1)

    if os.path.exists(project_path):
        print(f"Error: project '{args.project_name}' already exists at {project_path}", file=sys.stderr)
        sys.exit(1)

    # Create folder structure
    subdirs = ["media", "transcripts", "metadata", "exports"]
    for subdir in subdirs:
        dir_path = os.path.join(project_path, subdir)
        os.makedirs(dir_path, exist_ok=True)
        # Create .gitkeep
        gitkeep = os.path.join(dir_path, ".gitkeep")
        with open(gitkeep, "w"):
            pass

    # Create project.json
    project_info = {
        "name": args.project_name,
        "created": datetime.now().isoformat(),
    }
    project_json_path = os.path.join(project_path, "project.json")
    with open(project_json_path, "w", encoding="utf-8") as f:
        json.dump(project_info, f, indent=2, ensure_ascii=False)

    print(f"Project created: {project_path}")


if __name__ == "__main__":
    main()
