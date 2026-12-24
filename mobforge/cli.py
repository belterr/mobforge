import argparse
import json
import os
import re
from concurrent.futures import ProcessPoolExecutor
from functools import partial

from .check import check_file
from .preview import VIEWS, Preview


TEMPLATES = os.path.join(os.path.dirname(__file__), "templates")
BASES = ("blank", "humanoid", "winged", "warning")


def main():
    parser = argparse.ArgumentParser(prog="mobforge", description="Generates and checks Blockbench creature models for BetterModel.")
    commands = parser.add_subparsers(required=True)
    command = commands.add_parser("new", help="write a starting script to mobs/")
    command.add_argument("name", metavar="NAME", type=name)
    command.add_argument("--base", choices=BASES, default="blank", help="grey boxes with the joints of this body, or a grey ground warning (default: blank)")
    command.set_defaults(run=run_new)
    command = commands.add_parser("check", help="check .bbmodel files against the model rules, in every pose")
    command.add_argument("models", nargs="+", metavar="MODEL")
    command.add_argument("--areas", help="JSON file with the area of each blow")
    command.add_argument("--translucent", action="store_true", help="allow half-transparent pixels")
    command.set_defaults(run=run_check)
    command = commands.add_parser("preview", help="draw a .bbmodel from fixed cameras, without Blockbench")
    command.add_argument("model", metavar="MODEL")
    command.add_argument("--animations", nargs="*", metavar="NAME", help="draw these animations instead, or all of them if none is named")
    command.add_argument("--view", choices=VIEWS, default="corner", help="the camera of the animations (default: corner)")
    command.add_argument("--times", nargs="+", type=float, default=[], metavar="S", help="the moments of the still picture, in seconds")
    command.add_argument("--focus", nargs="+", default=[], metavar="BONE", help="fit the cameras to these bones")
    command.add_argument("--size", type=size, default=(480, 480), metavar="WxH", help="size of each picture (default: 480x480)")
    command.set_defaults(run=run_preview)
    args = parser.parse_args()
    raise SystemExit(args.run(args))


def name(text):
    if not re.fullmatch(r"[a-z][a-z0-9_]*", text):
        raise argparse.ArgumentTypeError("use small letters, digits and _, and start with a letter")
    return text


def size(text):
    width, height = map(int, text.split("x"))
    return width, height


def run_new(args):
    with open(os.path.join(TEMPLATES, f"{args.base}.py"), encoding="utf-8") as file:
        script = file.read().replace("NAME", args.name)
    path = f"mobs/{args.name}.py"
    os.makedirs("mobs", exist_ok=True)
    try:
        with open(path, "x", encoding="utf-8") as file:
            file.write(script)
    except FileExistsError:
        raise SystemExit(f"{path} exists already")
    print(path)
    return 0


def run_preview(args):
    preview = Preview(args.model, args.focus, args.size)
    if args.animations is None:
        print(preview.views())
        return 0
    for path in preview.animate(args.animations or list(preview.animations), args.view, args.times):
        print(path)
    return 0


def run_check(args):
    areas = []
    if args.areas:
        with open(args.areas, encoding="utf-8") as file:
            areas = json.load(file)
    task = partial(check_file, areas=areas, translucent=args.translucent)
    workers = min(len(args.models), max(1, os.cpu_count() // 2))
    failed = False
    with ProcessPoolExecutor(workers) as pool:
        results = list(pool.map(task, args.models))
    for path, problems in zip(args.models, results):
        errors = sum(not p.warning for p in problems)
        failed |= errors > 0
        print(f"{path}: {errors} errors, {len(problems) - errors} warnings")
        for p in problems:
            print(f"  {'warning' if p.warning else 'error'} {p.rule}: {p.text}")
    return int(failed)
