"""Minimal LeetCode client: problem of the day, submit, poll result."""
import html
import re
import time

import requests

BASE = "https://leetcode.com"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

POTD_QUERY = """
query questionOfToday {
  activeDailyCodingChallengeQuestion {
    date
    link
    question {
      questionId
      questionFrontendId
      title
      titleSlug
      difficulty
      isPaidOnly
      content
      exampleTestcases
      codeSnippets { langSlug code }
    }
  }
}
"""


def html_to_text(raw: str) -> str:
    text = re.sub(r"<(br|/p|/li|/pre)\s*/?>", "\n", raw or "")
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


class LeetCode:
    def __init__(self, session_cookie: str, csrf: str):
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": UA, "Referer": BASE})
        self.s.cookies.set("LEETCODE_SESSION", session_cookie, domain="leetcode.com")
        self.s.cookies.set("csrftoken", csrf, domain="leetcode.com")
        self.csrf = csrf

    def potd(self) -> dict:
        r = self.s.post(
            f"{BASE}/graphql",
            json={"query": POTD_QUERY},
            headers={"x-csrftoken": self.csrf},
            timeout=30,
        )
        r.raise_for_status()
        data = r.json()["data"]["activeDailyCodingChallengeQuestion"]
        q = data["question"]
        q["date"] = data["date"]
        q["text"] = html_to_text(q["content"])
        return q

    def submit(self, slug: str, question_id: str, lang: str, code: str) -> dict:
        """Submit and poll until a final verdict. Returns the final result JSON."""
        r = self.s.post(
            f"{BASE}/problems/{slug}/submit/",
            json={"lang": lang, "question_id": question_id, "typed_code": code},
            headers={
                "x-csrftoken": self.csrf,
                "Referer": f"{BASE}/problems/{slug}/",
                "Origin": BASE,
            },
            timeout=30,
        )
        if r.status_code in (403, 429):
            raise RuntimeError(
                f"LeetCode blocked the request (HTTP {r.status_code}). Cookies may be "
                "expired or a bot check is required - refresh cookies from your browser."
            )
        r.raise_for_status()
        sub_id = r.json()["submission_id"]
        for _ in range(60):
            time.sleep(2)
            c = self.s.get(f"{BASE}/submissions/detail/{sub_id}/check/", timeout=30)
            c.raise_for_status()
            res = c.json()
            if res.get("state") == "SUCCESS":
                return res
        raise TimeoutError("Timed out waiting for submission verdict")
