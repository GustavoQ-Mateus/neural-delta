import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

CORES = 6
Edit = tuple[str, str, str]
VARIANTS: dict[str, list[Edit]] = {
    "base": [],
    "tight": [
        ("system/fvSolution", r"relTol\s+0\.1;", "relTol 0.01;"),
        ("system/fvSolution", r"relTol\s+0\.01;\n    }\n\n    Phi", "relTol 0.001;\n    }\n\n    Phi"),
    ],
    "nolimiter": [("system/fvSchemes", r"grad\(U\)\s+cellLimited Gauss linear 1;", "grad(U) Gauss linear;")],
    "upwind": [
        (
            "system/fvSchemes",
            r"div\(phi,U\)\s+bounded Gauss linearUpwindV grad\(U\);",
            "div(phi,U) bounded Gauss upwind;",
        )
    ],
    "simple": [
        ("system/fvSolution", r"consistent\s+yes;", "consistent no;"),
        (
            "system/fvSolution",
            r"relaxationFactors\s*\{",
            "relaxationFactors\n{\n    fields\n    {\n        p 0.3;\n    }\n",
        ),
        ("system/fvSolution", r"U\s+0\.9;", "U 0.7;"),
    ],
    "wheelsstatic": [
        (
            "0.orig/U",
            r"type\s+rotatingWallVelocity;\s*\$wheel_\w+;\s*value\s+uniform \(0 0 0\);",
            "type noSlip;",
        )
    ],
}


def apply_edits(target: Path, edits: list[Edit]) -> bool:
    reinitialise = False
    for relative, pattern, replacement in edits:
        file = target / relative
        text, count = re.subn(pattern, replacement, file.read_text(encoding="utf-8"))
        if count == 0:
            raise SystemExit(f"no match for {pattern} in {file}")
        file.write_text(text, encoding="utf-8")
        reinitialise = reinitialise or relative.startswith("0.orig")
    return reinitialise


def reinitialise_fields(target: Path) -> None:
    for processor in sorted(target.glob("processor*")):
        shutil.copytree(target / "0.orig", processor / "0", dirs_exist_ok=True)
    command = ["mpirun", "--oversubscribe", "-np", str(CORES), "potentialFoam", "-writephi", "-parallel"]
    with (target / "log.potentialFoam").open("w") as output:
        subprocess.check_call(command, cwd=target, stdout=output, stderr=subprocess.STDOUT)


def write_every_iteration(target: Path, iterations: str) -> None:
    control = target / "system" / "controlDict"
    text = control.read_text(encoding="utf-8")
    text = re.sub(r"endTime\s+\$iterations;", f"endTime {iterations};", text)
    text = re.sub(r"writeControl\s+clockTime;", "writeControl timeStep;", text)
    text = re.sub(r"writeInterval\s+\$checkpointSeconds;", "writeInterval 1;", text)
    control.write_text(text.replace("purgeWrite      2;", "purgeWrite      3;"), encoding="utf-8")


def main(name: str, mode: str, mesh: str, iterations: str, work: Path) -> None:
    base = work / f"base_{mode}_{mesh}" / "case"
    target = work / f"run_{mode}_{mesh}_{name}"
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(base, target, ignore=shutil.ignore_patterns("postProcessing", "logs"))
    if apply_edits(target, VARIANTS[name]):
        reinitialise_fields(target)
    write_every_iteration(target, iterations)
    started = time.monotonic()
    command = ["mpirun", "--oversubscribe", "-np", str(CORES), "simpleFoam", "-parallel"]
    with (target / "log.simpleFoam").open("w") as output:
        code = subprocess.call(command, cwd=target, stdout=output, stderr=subprocess.STDOUT)
    print(name, "exit", code, "seconds", round(time.monotonic() - started))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], Path(sys.argv[5]))
