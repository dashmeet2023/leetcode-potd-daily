"""Daily LeetCode automation: fetch POTD -> solve with Gemini -> submit -> push to POTD repo."""
import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

from leetcode_client import LeetCode
from solver import solve

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")

# Separate git repo that receives ONLY the daily POTD commits.
REPO_DIR = Path(os.getenv("SOLUTIONS_REPO_DIR", str(ROOT / "leetcode-potd-daily")))

EXT = {"python3": "py", "python": "py", "cpp": "cpp", "java": "java",
       "javascript": "js", "typescript": "ts", "golang": "go", "rust": "rs"}


def git(*args: str) -> None:
    subprocess.run(["git", *args], cwd=REPO_DIR, check=True)


def env_flag(name: str, default: str) -> bool:
    return os.getenv(name, default) == "1"


def main() -> int:
    lang = os.getenv("LANG_SLUG", "python3")
    attempts = int(os.getenv("MAX_ATTEMPTS", "3"))
    model = os.getenv("GEMINI_MODEL", "gemini-helium")
    dry = env_flag("DRY_RUN", "0")

    if not (REPO_DIR / ".git").exists():
        print(f"ERROR: {REPO_DIR} is not a git repo. Clone the POTD repo there first.")
        return 2

    # Sync first so a run from another machine (e.g. cloud) is never duplicated/conflicting.
    try:
        git("pull", "--rebase")
    except subprocess.CalledProcessError:
        print("Warning: git pull failed; continuing with local state.")

    lc = LeetCode(os.environ["LEETCODE_SESSION"], os.environ["LEETCODE_CSRF"])
    p = lc.potd()
    print(f"POTD {p['date']}: #{p['questionFrontendId']} {p['title']} [{p['difficulty']}]")
    if p.get("isPaidOnly") or not p.get("content"):
        print("Premium-only problem; skipping.")
        return 0

    sol_dir = REPO_DIR / "solutions"
    sol_dir.mkdir(exist_ok=True)
    name = f"{p['date']}-{p['questionFrontendId'].zfill(4)}-{p['titleSlug']}.{EXT.get(lang, 'txt')}"
    if (sol_dir / name).exists():
        if env_flag("TEST_SUBMIT", "0"):
            print(f"TEST_SUBMIT=1: re-submitting existing solutions/{name} to verify cloud submit...")
            code = (sol_dir / name).read_text(encoding="utf-8")
            verdict = lc.submit(p["titleSlug"], p["questionId"], lang, code)
            status = verdict.get("status_msg")
            print(f"Cloud test submit verdict: {status}")
            return 0 if status == "Accepted" else 1
        print(f"Already solved and saved today (solutions/{name}); nothing to do.")
        return 0

    starter = next((c["code"] for c in p["codeSnippets"] if c["langSlug"] == lang), "")
    feedback, code, verdict = "", "", {}
    for i in range(1, attempts + 1):
        print(f"Attempt {i}/{attempts}: generating solution...")
        code = solve(model, p, lang, starter, feedback)
        if dry:
            print("DRY_RUN=1 -> not submitting.")
            break
        verdict = lc.submit(p["titleSlug"], p["questionId"], lang, code)
        status = verdict.get("status_msg")
        print(f"Verdict: {status}")
        if status == "Accepted":
            break
        feedback = (
            f"{status}\n{verdict.get('full_runtime_error') or verdict.get('full_compile_error') or ''}\n"
            f"last_testcase={verdict.get('last_testcase')} expected={verdict.get('expected_output')} "
            f"got={verdict.get('code_output')}"
        )

    accepted = verdict.get("status_msg") == "Accepted"
    if accepted or dry:
        (sol_dir / name).write_text(code, encoding="utf-8")
        print(f"Saved solutions/{name}")

    if accepted and env_flag("GIT_PUSH", "1"):
        git("add", f"solutions/{name}")
        git("commit", "-m", f"POTD {p['date']}: {p['questionFrontendId']}. {p['title']} ({p['difficulty']})")
        git("push", "-u", "origin", "HEAD")
        print("Pushed to GitHub.")
    elif not dry and not accepted:
        print("Not accepted after all attempts; nothing committed.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
