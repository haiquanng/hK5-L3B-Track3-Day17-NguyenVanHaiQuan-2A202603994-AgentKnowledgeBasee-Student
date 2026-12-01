"""Run an extra agentic question with an explicitly recorded controller model.

This experiment does not change the fixed benchmark or persistent .env settings.
"""
import argparse
import json

from kb import agentic_rag, config, llm


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--controller-model", required=True)
    parser.add_argument("question")
    args = parser.parse_args()
    config.MODEL_FAST = args.controller_model
    llm.reset_usage()
    result = agentic_rag.answer(args.question)
    usage = llm.reset_usage()
    result.update(question=args.question, controller_model=config.MODEL_FAST,
                  generator_model=config.MODEL_STRONG, calls=usage.calls,
                  input_tokens=usage.input_tokens, output_tokens=usage.output_tokens)
    (config.OUT / "navigation-trace.json").write_text(json.dumps(result, indent=2))
    print(json.dumps({k: result[k] for k in ("controller_model", "steps", "trace", "calls")}, indent=2))
