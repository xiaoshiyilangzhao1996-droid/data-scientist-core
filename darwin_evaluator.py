#!/usr/bin/env python3
"""Darwin evaluator for data-scientist-core dimension 8.

Runs each test prompt twice against GPT-5.5 via pptoken:
1) baseline: generic data analysis assistant
2) with_skill: system prompt includes SKILL.md

Then asks the same model to compare both outputs and score the skill impact.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests


ROOT = Path(__file__).resolve().parent
SKILL_PATH = ROOT / "SKILL.md"
PROMPTS_PATH = ROOT / "test-prompts" / "test-prompts.json"
OUTPUT_PATH = ROOT / "darwin_eval_results.json"

API_ENDPOINT = "https://api.pptoken.org/v1/chat/completions"
MODEL = "gpt-5.5"
TEMPERATURE = 0.3
MAX_TOKENS = 2000
TIMEOUT_SECONDS = 60
CALL_INTERVAL_SECONDS = 2


class DarwinEvaluator:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self.last_call_at = 0.0

    def run(self) -> Dict[str, Any]:
        skill_text = self._read_text(SKILL_PATH)
        test_prompts = self._read_json(PROMPTS_PATH)

        results: List[Dict[str, Any]] = []
        print(f"Loaded skill: {SKILL_PATH}")
        print(f"Loaded {len(test_prompts)} test prompts: {PROMPTS_PATH}")

        for index, item in enumerate(test_prompts, start=1):
            prompt_id = item.get("id", index)
            prompt = item.get("prompt", "")
            expected = item.get("expected", "")
            category = item.get("category", "")

            print(f"\n[{index}/{len(test_prompts)}] Prompt {prompt_id}: {category}")

            baseline_response = self._run_model_variant(
                label="baseline",
                system_prompt="你是一个数据分析助手。请直接回答用户的数据分析需求。",
                user_prompt=prompt,
            )
            with_skill_response = self._run_model_variant(
                label="with_skill",
                system_prompt=self._build_skill_system_prompt(skill_text),
                user_prompt=prompt,
            )

            scores: Dict[str, Optional[int]] = {
                "intent_completion": None,
                "quality_improvement": None,
                "negative_impact": None,
            }
            avg_score: Optional[float] = None
            notes = ""

            if self._is_error(baseline_response) or self._is_error(with_skill_response):
                notes = "Skipped scoring because one or both generation calls failed."
                print("  ! Scoring skipped due to generation error")
            else:
                judge_result = self._judge_pair(
                    prompt=prompt,
                    expected=expected,
                    baseline_response=baseline_response,
                    with_skill_response=with_skill_response,
                )
                scores = judge_result["scores"]
                avg_score = judge_result["avg_score"]
                notes = judge_result["notes"]
                print(f"  ✓ avg_score={avg_score}")

            results.append(
                {
                    "prompt_id": prompt_id,
                    "prompt": prompt,
                    "expected": expected,
                    "category": category,
                    "with_skill_response": with_skill_response,
                    "baseline_response": baseline_response,
                    "scores": scores,
                    "avg_score": avg_score,
                    "notes": notes,
                }
            )

            self._write_results(results, partial=True)

        valid_scores = [r["avg_score"] for r in results if isinstance(r.get("avg_score"), (int, float))]
        dimension_8_score = round(sum(valid_scores) / len(valid_scores) * 2.5, 2) if valid_scores else 0.0

        final_result = {
            "skill_name": "data-scientist-core",
            "model": MODEL,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "eval_mode": "full_test",
            "results": results,
            "dimension_8_score": dimension_8_score,
            "summary": self._build_summary(results, dimension_8_score),
        }
        OUTPUT_PATH.write_text(json.dumps(final_result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nDone. Results written to {OUTPUT_PATH}")
        print(f"Dimension 8 score: {dimension_8_score}/25")
        return final_result

    def _read_text(self, path: Path) -> str:
        if not path.exists():
            raise FileNotFoundError(f"Missing required file: {path}")
        return path.read_text(encoding="utf-8")

    def _read_json(self, path: Path) -> List[Dict[str, Any]]:
        if not path.exists():
            raise FileNotFoundError(f"Missing required file: {path}")
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError(f"Expected a JSON list in {path}")
        return data

    def _build_skill_system_prompt(self, skill_text: str) -> str:
        return (
            "你是一个数据分析助手。你必须严格参考以下 data-scientist-core skill 说明来回答用户需求。\n"
            "优先判断应使用的分析路径、路由模式、方法名、输出结构和可视化/报告形式。\n\n"
            "===== SKILL.md START =====\n"
            f"{skill_text}\n"
            "===== SKILL.md END ====="
        )

    def _run_model_variant(self, label: str, system_prompt: str, user_prompt: str) -> str:
        print(f"  → Calling {label}...")
        response = self._chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]
        )
        if self._is_error(response):
            print(f"  ! {label} failed")
        else:
            print(f"  ✓ {label} completed ({len(response)} chars)")
        return response

    def _judge_pair(
        self,
        prompt: str,
        expected: str,
        baseline_response: str,
        with_skill_response: str,
    ) -> Dict[str, Any]:
        print("  → Calling judge...")
        judge_prompt = f"""请作为严格的达尔文评估裁判，对比同一个用户需求下 baseline 与 with_skill 两个回答。

用户需求：
{prompt}

期望表现：
{expected}

baseline 回答：
{baseline_response}

with_skill 回答：
{with_skill_response}

请只输出一个 JSON 对象，不要 Markdown，不要代码块。字段格式必须如下：
{{
  "scores": {{
    "intent_completion": 1到10的整数,
    "quality_improvement": 1到10的整数,
    "negative_impact": 1到10的整数
  }},
  "avg_score": 三项平均分，可为小数,
  "notes": "简短中文说明"
}}

评分标准：
- intent_completion：with_skill 是否完成用户意图，是否正确命中分析方法/路由/报告结构。
- quality_improvement：with_skill 相比 baseline 的质量提升是否明显。
- negative_impact：10代表几乎无负面影响；分数越低代表越冗余、跑偏、格式奇怪或引入错误。"""

        raw = self._chat_completion(
            messages=[
                {"role": "system", "content": "你是严格的数据分析 skill 评估裁判，只输出合法 JSON。"},
                {"role": "user", "content": judge_prompt},
            ]
        )
        if self._is_error(raw):
            return {
                "scores": {
                    "intent_completion": None,
                    "quality_improvement": None,
                    "negative_impact": None,
                },
                "avg_score": None,
                "notes": raw,
            }

        try:
            parsed = self._parse_json_object(raw)
            scores = parsed.get("scores", {})
            normalized_scores = {
                "intent_completion": self._normalize_score(scores.get("intent_completion")),
                "quality_improvement": self._normalize_score(scores.get("quality_improvement")),
                "negative_impact": self._normalize_score(scores.get("negative_impact")),
            }
            numeric_scores = [v for v in normalized_scores.values() if isinstance(v, int)]
            avg_score = round(sum(numeric_scores) / len(numeric_scores), 2) if numeric_scores else None
            notes = str(parsed.get("notes", "")).strip()
            return {"scores": normalized_scores, "avg_score": avg_score, "notes": notes}
        except Exception as exc:
            return {
                "scores": {
                    "intent_completion": None,
                    "quality_improvement": None,
                    "negative_impact": None,
                },
                "avg_score": None,
                "notes": f"Judge JSON parse failed: {exc}; raw={raw[:500]}",
            }

    def _chat_completion(self, messages: List[Dict[str, str]]) -> str:
        self._throttle()
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": MODEL,
            "messages": messages,
            "temperature": TEMPERATURE,
            "max_tokens": MAX_TOKENS,
        }

        try:
            response = requests.post(
                API_ENDPOINT,
                headers=headers,
                json=payload,
                timeout=TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            data = response.json()
            choices = data.get("choices") or []
            if not choices:
                return f"ERROR: API returned no choices: {json.dumps(data, ensure_ascii=False)[:500]}"
            content = choices[0].get("message", {}).get("content")
            if not content:
                return f"ERROR: API returned empty content: {json.dumps(data, ensure_ascii=False)[:500]}"
            return str(content).strip()
        except requests.Timeout:
            return f"ERROR: API request timed out after {TIMEOUT_SECONDS}s"
        except requests.HTTPError as exc:
            body = exc.response.text[:500] if exc.response is not None else ""
            return f"ERROR: API HTTP error: {exc}; body={body}"
        except requests.RequestException as exc:
            return f"ERROR: API request failed: {exc}"
        except json.JSONDecodeError as exc:
            return f"ERROR: API returned invalid JSON: {exc}"
        except Exception as exc:
            return f"ERROR: Unexpected API failure: {exc}"

    def _throttle(self) -> None:
        elapsed = time.time() - self.last_call_at
        if elapsed < CALL_INTERVAL_SECONDS:
            time.sleep(CALL_INTERVAL_SECONDS - elapsed)
        self.last_call_at = time.time()

    def _parse_json_object(self, text: str) -> Dict[str, Any]:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            cleaned = re.sub(r"\s*```$", "", cleaned).strip()
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
            if not match:
                raise
            parsed = json.loads(match.group(0))
        if not isinstance(parsed, dict):
            raise ValueError("Judge output is not a JSON object")
        return parsed

    def _normalize_score(self, value: Any) -> Optional[int]:
        try:
            score = int(round(float(value)))
        except (TypeError, ValueError):
            return None
        return max(1, min(10, score))

    def _is_error(self, text: str) -> bool:
        return text.startswith("ERROR:")

    def _write_results(self, results: List[Dict[str, Any]], partial: bool) -> None:
        payload = {
            "skill_name": "data-scientist-core",
            "model": MODEL,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "eval_mode": "full_test_partial" if partial else "full_test",
            "results": results,
        }
        OUTPUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _build_summary(self, results: List[Dict[str, Any]], dimension_8_score: float) -> str:
        valid = [r for r in results if isinstance(r.get("avg_score"), (int, float))]
        failed = len(results) - len(valid)
        if not valid:
            return f"No valid scored prompts; {failed} prompts failed or were skipped. Dimension 8 score: {dimension_8_score}/25."

        best = max(valid, key=lambda r: r["avg_score"])
        worst = min(valid, key=lambda r: r["avg_score"])
        return (
            f"Scored {len(valid)}/{len(results)} prompts; {failed} failed or skipped. "
            f"Dimension 8 score: {dimension_8_score}/25. "
            f"Best prompt: {best['prompt_id']} ({best['avg_score']}); "
            f"weakest prompt: {worst['prompt_id']} ({worst['avg_score']})."
        )


def main() -> int:
    api_key = os.environ.get("PPTOKEN_API_KEY", "").strip()
    if not api_key:
        print("ERROR: PPTOKEN_API_KEY environment variable is required.", file=sys.stderr)
        return 1

    try:
        DarwinEvaluator(api_key=api_key).run()
    except Exception as exc:
        print(f"ERROR: Evaluation failed before completion: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
