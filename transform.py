# transform.py
import os
import json
from glob import glob
from utils import html_to_text, parse_timestamp
from tqdm import tqdm

def load_raw_pages(project_key):
    pattern = f"raw/{project_key}_*.json"
    files = sorted(glob(pattern), key=lambda p: int(p.split("_")[-1].split(".")[0]))
    for fpath in files:
        with open(fpath, "r") as f:
            yield json.load(f)

def issue_to_example(issue):
    fields = issue.get("fields", {})
    comments = []
    for c in (fields.get("comment") or {}).get("comments", []):
        comments.append({
            "author": (c.get("author") or {}).get("displayName"),
            "created": parse_timestamp(c.get("created")),
            "body": html_to_text(c.get("body"))
        })
    project_key = None
    if fields.get("project") and fields["project"].get("key"):
        project_key = fields["project"]["key"]
    else:
        # fallback from issue key (e.g., "HADOOP-8" → "HADOOP")
        if issue.get("key"):
            project_key = issue["key"].split("-", 1)[0]
    example = {
        "id": issue.get("key"),
        "project": project_key,
        "title": fields.get("summary"),
        "status": (fields.get("status") or {}).get("name"),
        "priority": (fields.get("priority") or {}).get("name") if fields.get("priority") else None,
        "assignee": (fields.get("assignee") or {}).get("displayName") if fields.get("assignee") else None,
        "reporter": (fields.get("reporter") or {}).get("displayName") if fields.get("reporter") else None,
        "labels": fields.get("labels") or [],
        "created": parse_timestamp(fields.get("created")),
        "updated": parse_timestamp(fields.get("updated")),
        "issuetype": (fields.get("issuetype") or {}).get("name"),
        "description": html_to_text(fields.get("description")),
        "comments": comments,
        "derived": {
            "summary": None,   # placeholder for later LLM summarization
            "qna_pairs": None, # placeholder for QnA extraction
            "classification": None
        }
    }
    return example

def transform_project(project_key, out_path=None):
    if out_path is None:
        out_path = f"output/{project_key}.jsonl"
    os.makedirs("output", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as outf:
        for page in load_raw_pages(project_key):
            for issue in page.get("issues", []):
                example = issue_to_example(issue)
                json_line = json.dumps(example, ensure_ascii=False)
                outf.write(json_line + "\n")
    print(f"Wrote transformed JSONL to {out_path}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--projects", nargs="+", required=True)
    args = parser.parse_args()
    for p in args.projects:
        transform_project(p)
