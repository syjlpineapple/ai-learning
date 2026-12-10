"""Collect real model answers under retrieved and gold-evidence conditions."""

from __future__ import annotations

import argparse
from importlib.metadata import version
from pathlib import Path

from ai_app.vector_store import SearchResult
from nlp.course79.course_79 import load_lab, publish, select_context
from nlp.course80.course_80 import LocalCrossEncoder, weights_sha256

SYSTEM = (
    "Use only the provided passages. Give a short answer and cite the passage IDs in brackets. "
    "If the passages do not fully answer the question, say 'Insufficient evidence'."
)
MAX_PROMPT_TOKENS = 1024
MAX_NEW_TOKENS = 64


class LocalGenerator:
    def __init__(self, directory: Path, threads: int) -> None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.weights_sha256 = weights_sha256(directory)
        torch.set_num_threads(threads)
        tokenizer_options = {"local_files_only": True, "trust_remote_code": False}
        path = str(directory.resolve())
        self.tokenizer = AutoTokenizer.from_pretrained(path, **tokenizer_options)
        self.model = AutoModelForCausalLM.from_pretrained(path, use_safetensors=True, **tokenizer_options).eval()

    def answer(self, question: str, evidence: list[SearchResult]) -> dict:
        import torch

        if not evidence:
            return {"origin": "application_refusal", "text": "Insufficient evidence",
                    "input_tokens": 0, "output_tokens": 0, "at_output_limit": False}
        passages = "\n".join(f"[{row.chunk.source}] {row.chunk.content}" for row in evidence)
        messages = [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Passages:\n{passages}\n\nQuestion: {question}"},
        ]
        inputs = self.tokenizer.apply_chat_template(
            messages, add_generation_prompt=True, tokenize=True, return_dict=True, return_tensors="pt",
        )
        input_tokens = inputs["input_ids"].shape[1]
        model_limit = getattr(self.model.config, "max_position_embeddings", MAX_PROMPT_TOKENS + MAX_NEW_TOKENS)
        if input_tokens > MAX_PROMPT_TOKENS or input_tokens + MAX_NEW_TOKENS > model_limit:
            raise ValueError(f"Prompt has {input_tokens} tokens and exceeds the registered experiment budget.")
        with torch.inference_mode():
            generated = self.model.generate(
                **inputs, do_sample=False, max_new_tokens=MAX_NEW_TOKENS,
                pad_token_id=self.tokenizer.eos_token_id,
            )
        new_tokens = generated[0, input_tokens:]
        return {
            "origin": "model",
            "text": self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip(),
            "input_tokens": input_tokens,
            "output_tokens": len(new_tokens),
            "at_output_limit": len(new_tokens) == MAX_NEW_TOKENS,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--reranker-dir", type=Path)
    parser.add_argument("--candidate-limit", type=int, default=8)
    parser.add_argument("--top-k", type=int, default=2)
    parser.add_argument("--budget", type=int, default=240)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not 1 <= args.top_k <= args.candidate_limit or min(args.budget, args.threads) < 1:
        parser.error("Require 1 <= top-k <= candidate-limit and positive budget and threads.")
    lab = load_lab()
    generator = LocalGenerator(args.model_dir, args.threads)
    reranker = LocalCrossEncoder(args.reranker_dir, batch_size=8, threads=args.threads) if args.reranker_dir else None
    candidates = lab.candidates(args.candidate_limit)
    records = []
    for case in lab.cases:
        initial = candidates[case.id]
        ranking = reranker.rank(case.question, initial) if reranker is not None else initial
        context = select_context(ranking, args.top_k, args.budget)
        oracle = [SearchResult(lab.chunks[source], 0.0) for source in case.evidence]
        conditions = {"retrieved": context}
        if oracle:
            conditions["oracle"] = oracle
        records.append({
            "id": case.id,
            "question": case.question,
            "gold_sources": list(case.evidence),
            "candidate_sources": [row.chunk.source for row in initial],
            "ranked_top_sources": [row.chunk.source for row in ranking[:args.top_k]],
            "runs": {
                condition: {"sources": [row.chunk.source for row in evidence], **generator.answer(case.question, evidence)}
                for condition, evidence in conditions.items()
            },
        })
    publish({
        "split": "development", "data_sha256": lab.data_sha256,
        "generator_weights_sha256": generator.weights_sha256,
        "reranker_weights_sha256": reranker.weights_sha256 if reranker is not None else None,
        "transformers": version("transformers"), "torch": version("torch"), "threads": args.threads,
        "candidate_limit": args.candidate_limit, "top_k": args.top_k, "budget_chars": args.budget,
        "system_prompt": SYSTEM, "max_new_tokens": MAX_NEW_TOKENS, "do_sample": False,
        "records": records,
    }, args.output)


if __name__ == "__main__":
    main()
