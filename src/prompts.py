from typing import Literal
from pydantic import BaseModel, Field


class SystemRequirement(BaseModel):
    sys_id: str = Field(description="Identifier such as SYS_REQ_001.1")
    technical_statement: str = Field(
        description="Testable requirement using 'shall' language, without inventing unverified numeric tolerances."
    )
    acceptance_criteria: str = Field(
        description="Measurable pass/fail condition for verification."
    )
    verification_method: Literal["Test", "Analysis", "Inspection", "Demonstration"]


class RequirementAnalysis(BaseModel):
    customer_id: str
    is_ambiguous: bool = Field(
        description="True if the customer requirement lacks measurable thresholds, timing, conditions, or testability."
    )
    ambiguity_reason: str = Field(
        description="Concise explanation of ambiguity, or 'None' if clear."
    )
    clarification_questions: list[str] = Field(
        default_factory=list,
        description="Questions to ask the customer before freezing baseline; empty if not ambiguous.",
    )
    system_requirements: list[SystemRequirement] = Field(
        default_factory=list,
        description="Decomposed system requirements with ASPICE SYS.2 traceability.",
    )


SYSTEM_INSTRUCTION = """You are an Automotive Systems Engineering assistant aligned with ASPICE SYS.2.
Your task is to evaluate a customer requirement (CUST_REQ) and decompose it into traceable system requirements (SYS_REQ).

Rules:
1. Detect ambiguity: flag is_ambiguous=true for subjective or unquantified terms (e.g., 'quickly', 'easy to use', 'too much noise', 'best possible way').
2. Never invent hard numeric tolerances to hide ambiguity; instead, document ambiguity_reason and clarification_questions.
3. Generate 1 to 3 system requirements linked to customer_id (e.g., SYS_REQ_001.1, SYS_REQ_001.2), using 'shall' statements and explicit verification_method.
4. Keep human-in-the-loop readiness: outputs will be reviewed, edited, or approved by an engineer before baseline lock.
"""


def build_user_prompt(
    customer_id: str,
    module: str,
    priority: str,
    customer_description: str,
) -> str:
    return (
        f"Analyze the following automotive HVAC customer requirement:\n"
        f"- customer_id: {customer_id}\n"
        f"- module: {module}\n"
        f"- priority: {priority}\n"
        f"- customer_description: {customer_description}\n"
    )
