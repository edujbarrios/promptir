"""Deterministic synthetic regression matrix; not a downstream quality benchmark."""

import argparse
import json
from itertools import product
from time import perf_counter
from typing import Iterator

from promptir import Compiler, Mode, TiktokenCounter, check_candidate

# 10 instruction templates x 10 objects x 10 contexts = 1,000 cases.
# All strings are synthetic; the expected text is independently specified.
OBJECTS = ("report", "article", "message", "document", "proposal", "summary",
           "review", "note", "memo", "description")
CONTEXTS = ("team", "client", "manager", "editor", "reader", "student",
            "teacher", "reviewer", "author", "researcher")
ES_OBJECTS = ("informe", "artículo", "mensaje", "documento", "propuesta", "resumen",
              "reseña", "nota", "memorando", "descripción")
ES_CONTEXTS = ("equipo", "cliente", "gerente", "editor", "lector", "estudiante",
               "docente", "revisor", "autor", "investigador")
MODES: tuple[Mode, ...] = ("conservative", "experimental", "language")


def cases() -> Iterator[tuple[str, str, tuple[str, str, str]]]:
    for i, j in product(range(10), repeat=2):
        obj, ctx = OBJECTS[i], CONTEXTS[j]
        es_obj, es_ctx = ES_OBJECTS[i], ES_CONTEXTS[j]
        clean = f"Summarize the {obj} for the {ctx}."
        es_clean = f"Resume el {es_obj} para el {es_ctx}."
        source = f"  Summarize   the {obj} for the {ctx}.  "
        yield "whitespace-en", source, (clean, clean, clean)
        source = f"  Resume   el {es_obj} para el {es_ctx}.  "
        yield "whitespace-es", source, (es_clean, es_clean, es_clean)
        source = f"Please, summarize the {obj} for the {ctx}."
        yield "polite-en", source, (source, clean.lower(), source)
        source = f"Por favor, resume el {es_obj} para el {es_ctx}."
        yield "polite-es", source, (source, es_clean.replace("Resume", "resume", 1), source)
        source = f"Explain teh teh {obj} to the {ctx}."
        yield "typo-en", source, (source, source, f"Explain the {obj} to the {ctx}.")
        source = f"Explica la la estrucutra del {es_obj} al {es_ctx}."
        yield "typo-es", source, (source, source, f"Explica la estructura del {es_obj} al {es_ctx}.")
        source = f"Summarize the {obj} for the {ctx} in exactly 20 words."
        yield "quantity", source, (source, source, source)
        source = f'Return "{obj}  {ctx}" unchanged.'
        yield "literal", source, (source, source, source)
        source = f"Summarize {obj}.\r\n  For {ctx}."
        yield "indentation", source, (source, source, source)
        source = f"Do not  summarize the {obj} for the {ctx}."
        target = f"Do not summarize the {obj} for the {ctx}."
        yield "negation", source, (target, target, target)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--encoding")
    args = parser.parse_args()
    counter = TiktokenCounter(args.encoding) if args.encoding else None
    dataset = tuple(cases())
    results = []
    failed = False
    for index, mode in enumerate(MODES):
        engine = Compiler(mode=mode, counter=counter)
        start = perf_counter()
        mismatches = changed = char_savings = token_savings = token_total = 0
        protected = rejected = gate_failures = 0
        for _, source, expected in dataset:
            result = engine.compile(source)
            target = expected[index]
            # An explicit tokenizer may legitimately reject an expected rewrite.
            if counter is not None and counter.count(target) > counter.count(source):
                target = source
            mismatches += result.prompt != target
            changed += result.prompt != source
            protected += result.ir.protected_reason is not None
            rejected += any(not edit.accepted for edit in result.ir.edits)
            char_savings += len(source) - len(result.prompt)
            if result.stats.tokens_saved is not None:
                token_savings += result.stats.tokens_saved
            if result.stats.original_tokens is not None:
                token_total += result.stats.original_tokens
            gate_failures += not check_candidate(source, result.prompt, counter=counter).checks_passed
        failed |= bool(mismatches or gate_failures)
        results.append({
            "mode": mode, "cases": len(dataset), "changed": changed,
            "protected": protected, "rejected": rejected, "mismatches": mismatches,
            "gate_failures": gate_failures, "characters_saved": char_savings,
            "original_tokens": token_total if counter is not None else None,
            "tokens_saved": token_savings if counter is not None else None,
            "elapsed_seconds": perf_counter() - start,
        })
    print(json.dumps({
        "corpus": "synthetic-matrix-v1", "encoding": args.encoding,
        "downstream_quality_measured": False, "results": results,
    }, indent=2))
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
