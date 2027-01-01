"""Replacement for the v1 embed Edge Function's SQL demo workflow."""
import argparse
import json

from config import load_settings, MAX_QUESTION_CHARS
from core.errors import AppError
from core.runtime import create_runtime


def main():
    parser = argparse.ArgumentParser(description="Embed a test query and save it to demo_queries.")
    parser.add_argument("question")
    parser.add_argument("--show-vector", action="store_true")
    args = parser.parse_args()
    question = args.question.strip()
    if not question or len(question) > MAX_QUESTION_CHARS:
        parser.error("Question must contain 1–8000 characters.")
    try:
        runtime = create_runtime(load_settings())
        [vector] = runtime.embedder.embed([question])
        runtime.database.save_demo_query(question, vector)
    except (AppError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps({"saved": True, "dimensions": len(vector),
                      **({"embedding": vector} if args.show_vector else {})}))


if __name__ == "__main__":
    main()
