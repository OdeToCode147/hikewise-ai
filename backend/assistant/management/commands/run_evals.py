import json
from concurrent.futures import ThreadPoolExecutor

import anthropic
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from assistant.agent import ask
from assistant.evals.keyword_search import search_by_keyword
from assistant.evals.questions import find_bad_quotes, load_questions, score_search
from assistant.evals.scoring import score, summarise
from assistant.search import search_passages
from trails.models import Trail

# US dollars per million tokens for Claude Haiku 5.5, checked December 2026.
INPUT_PRICE = 0.10
OUTPUT_PRICE = 0.50


class Command(BaseCommand):
    help = "Ask every test question and score the answers. Costs a few US cents."

    def add_arguments(self, parser):
        parser.add_argument("name", nargs="?", help="Saved as data/evals/<name>.json")
        parser.add_argument("--repeats", type=int, default=3)
        parser.add_argument(
            "--questions",
            choices=["practice", "held-out"],
            default="practice",
            help="Only run held-out to report a final score, never to improve things.",
        )
        parser.add_argument(
            "--check-only",
            action="store_true",
            help="Check the questions and the search. Free: the AI is not used.",
        )

    def handle(self, *args, **options):
        questions = load_questions()
        bad = find_bad_quotes(questions)
        if bad:
            raise CommandError(f"These quotes are not in the official data: {bad}")
        self.stdout.write(f"All quotes in {len(questions)} questions match the data.")

        held_out = options["questions"] == "held-out"
        questions = [item for item in questions if item["held_out"] == held_out]
        search = {}
        for name, function in (
            ("by meaning", search_passages),
            ("by keyword", search_by_keyword),
        ):
            places = search[name] = score_search(function)
            self.stdout.write(
                f"Search {name}: right passage in the top 8 for "
                f"{sum(place is not None for place in places.values())} of {len(places)} "
                f"questions, and first for {sum(place == 1 for place in places.values())}."
            )
        if options["check_only"]:
            return
        if not options["name"]:
            raise CommandError("Give this run a name, such as keyword-search.")

        runs = [item for item in questions for _ in range(options["repeats"])]
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(run, runs))
        report = {
            "ran_at": timezone.localtime().isoformat(timespec="seconds"),
            "model": settings.CLAUDE_MODEL,
            "questions": options["questions"],
            "repeats": options["repeats"],
            "cost_usd": round(
                sum(
                    result["input_tokens"] * INPUT_PRICE
                    + result["output_tokens"] * OUTPUT_PRICE
                    for result in results
                )
                / 1_000_000,
                4,
            ),
            "scores": summarise(results),
            "search": search,
            "results": results,
        }
        folder = settings.DATA_DIR / "evals"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{options['name']}.json"
        path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        for name, scores in report["scores"].items():
            self.stdout.write(f"{name:10} {scores}")
        self.stdout.write(
            self.style.SUCCESS(f"Cost US${report['cost_usd']}. Saved to {path}")
        )


def run(question):
    try:
        result = ask(
            question["question"],
            Trail.objects.get(source_id=question["walk"]),
            # More patient than the live site, so a busy moment does not spoil a run.
            client=anthropic.Anthropic(
                api_key=settings.ANTHROPIC_API_KEY, timeout=120, max_retries=6
            ),
        )
    finally:
        connection.close()  # each thread opens its own
    return {
        "id": question["id"],
        "kind": question["kind"],
        "question": question["question"],
        "score": score(question, result.answer),
        "outcome": result.answer.outcome,
        "paragraphs": result.answer.paragraphs,
        "sources": [source["title"] for source in result.answer.sources],
        "tools_used": result.tools_used,
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
    }
