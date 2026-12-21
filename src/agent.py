import json
import os
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from prompts import SYSTEM_INSTRUCTION, RequirementAnalysis, build_user_prompt

DEFAULT_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODELS = [
    "gemini-3.5-flash-lite",
]


def _read_requirements_csv(input_csv: Path) -> pd.DataFrame:
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return pd.read_csv(input_csv, encoding=encoding)
        except UnicodeDecodeError:
            continue
    return pd.read_csv(input_csv, encoding="utf-8", errors="replace")


def _generate_with_retry(
    client: genai.Client,
    model_name: str,
    prompt: str,
    config: types.GenerateContentConfig,
    customer_id: str,
    max_retries: int = 3,
) -> types.GenerateContentResponse:
    candidates: list[str] = []
    for candidate in [model_name, *FALLBACK_MODELS]:
        if candidate and candidate not in candidates:
            candidates.append(candidate)

    last_err: Exception | None = None
    for candidate in candidates:
        for attempt in range(max_retries):
            try:
                return client.models.generate_content(
                    model=candidate,
                    contents=prompt,
                    config=config,
                )
            except errors.ServerError as exc:
                last_err = exc
                if exc.code == 503 and attempt < max_retries - 1:
                    sleep_seconds = 2**attempt
                    print(
                        f"[{customer_id}] 503 on {candidate}, retrying in {sleep_seconds}s "
                        f"(attempt {attempt + 1}/{max_retries})..."
                    )
                    time.sleep(sleep_seconds)
                    continue
                print(f"[{customer_id}] ServerError ({exc.code}) on {candidate}; trying next model.")
                break

    raise RuntimeError(
        f"All model candidates failed for {customer_id}: {last_err}"
    )


def run_agent(
    input_csv: Path = Path("data/customer_requirements.csv"),
    output_json: Path = Path("data/agent_output.json"),
    output_csv: Path = Path("data/traceability_draft.csv"),
    model_name: str = DEFAULT_MODEL,
) -> None:
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY in environment or .env file.")

    client = genai.Client(api_key=api_key)
    df = _read_requirements_csv(input_csv)

    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_csv.parent.mkdir(parents=True, exist_ok=True)

    results: list[dict] = []
    rows_for_matrix: list[dict] = []

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        response_mime_type="application/json",
        response_schema=RequirementAnalysis,
        temperature=0.2,
    )

    for _, row in df.iterrows():
        customer_id = str(row["customer_id"]).strip()
        module = str(row["module"]).strip()
        priority = str(row["priority"]).strip()
        description = str(row["customer_description"]).strip()

        prompt = build_user_prompt(customer_id, module, priority, description)
        response = _generate_with_retry(
            client=client,
            model_name=model_name,
            prompt=prompt,
            config=config,
            customer_id=customer_id,
        )

        analysis = RequirementAnalysis.model_validate_json(response.text)
        results.append(
            {
                "module": module,
                "priority": priority,
                "customer_description": description,
                "analysis": analysis.model_dump(),
            }
        )

        questions_joined = " | ".join(analysis.clarification_questions)
        if not analysis.system_requirements:
            rows_for_matrix.append(
                {
                    "customer_id": customer_id,
                    "sys_id": "",
                    "module": module,
                    "priority": priority,
                    "is_ambiguous": analysis.is_ambiguous,
                    "ambiguity_reason": analysis.ambiguity_reason,
                    "clarification_questions": questions_joined,
                    "technical_statement": "",
                    "acceptance_criteria": "",
                    "verification_method": "",
                    "human_review_status": "PENDING",
                    "reviewer_notes": "",
                }
            )
        else:
            for sys_req in analysis.system_requirements:
                rows_for_matrix.append(
                    {
                        "customer_id": customer_id,
                        "sys_id": sys_req.sys_id,
                        "module": module,
                        "priority": priority,
                        "is_ambiguous": analysis.is_ambiguous,
                        "ambiguity_reason": analysis.ambiguity_reason,
                        "clarification_questions": questions_joined,
                        "technical_statement": sys_req.technical_statement,
                        "acceptance_criteria": sys_req.acceptance_criteria,
                        "verification_method": sys_req.verification_method,
                        "human_review_status": "PENDING",
                        "reviewer_notes": "",
                    }
                )

        # Guardado parcial por iteración para proteger el progreso ante cortes
        output_json.write_text(
            json.dumps(results, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        pd.DataFrame(rows_for_matrix).to_csv(
            output_csv,
            index=False,
            encoding="utf-8-sig",
        )

    print(f"Processed {len(df)} customer requirements.")
    print(f"Saved JSON: {output_json}")
    print(f"Saved traceability draft: {output_csv}")


if __name__ == "__main__":
    run_agent()
