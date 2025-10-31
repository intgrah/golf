import argparse
import hashlib
import subprocess
import sys
import zipfile

from config.paths import BUILD_DIR
from config.kaggle import api, COMPETITION


def git_commit_hash():
    return subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip()


def zip_sha256_hash(filename):
    h = hashlib.sha256()
    with open(filename, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_task_spec(spec: str) -> list[int]:
    """
    '100-200,202,205-207' -> [100,101,...,200,202,205,206,207]
    Inclusive ranges; whitespace ignored; deduplicated & sorted.
    """
    out = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            s, e = int(a), int(b)
            if s > e:
                s, e = e, s
            out.update(range(s, e + 1))
        else:
            out.add(int(part))
    return sorted(out)


def main():
    p = argparse.ArgumentParser(
        description="Create and submit submission.zip (optionally selecting specific tasks)."
    )
    p.add_argument(
        "spec",
        nargs="?",
        help="Comma-separated indices and inclusive ranges, e.g. '100-200,202'. "
        "If omitted, all .py files in SOLUTION_DIR are included.",
    )
    args = p.parse_args()

    indices = list(range(1, 401))
    if args.spec:
        indices = parse_task_spec(args.spec)

    added_files = []
    with zipfile.ZipFile("submission.zip", "w", zipfile.ZIP_DEFLATED) as zf:
        for i in indices:
            filename = f"task{i:03d}.py"
            path = BUILD_DIR / filename
            if path.exists():
                zf.write(path, arcname=filename)
                added_files.append(filename)
            else:
                if args.spec:
                    print(f"Warning: {filename} not found; skipping.", file=sys.stderr)

    if not added_files:
        print(
            "No files were added to submission.zip; aborting submission.",
            file=sys.stderr,
        )
        sys.exit(1)

    zip_hash = zip_sha256_hash("submission.zip")
    commit_hash = git_commit_hash()

    # Build the submission message. If a spec was provided, include the list that actually made it into the zip.
    msg = f"{commit_hash} (sha256: {zip_hash})"
    if args.spec:
        msg += " files=[" + ",".join(added_files) + "]"

    api.competition_submit(
        file_name="submission.zip",
        message=msg,
        competition=COMPETITION,
    )


if __name__ == "__main__":
    main()
