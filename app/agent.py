import json
import logging
from typing import Optional

from google.adk.agents import Agent
from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmRequest, LlmResponse
from google.adk.tools import ToolContext

from .guardrails import sanitize_input
from .model_armor import screen_prompt
from .tools import (calculate_commute_delay_and_fare, compute_alternative_route,
                    get_live_incidents, get_mrt_schedule)

# Commuter Memory Bank: persistent commuter profiles (swap for a managed Memory Bank / DB in production).
COMMUTER_MEMORY_BANK = {
    "commuter_888": {
        "commuter_id": "commuter_888",
        "home_station": "Buona Vista",
        "preferred_mode": "MRT",
        "fare_card": "Adult EZ-Link",
    }
}
DEFAULT_COMMUTER = "commuter_888"


def load_commuter_memory(callback_context: CallbackContext) -> None:
    """Load the commuter profile from the Memory Bank into session state once per session."""
    state = callback_context.state
    if "commuter_profile" not in state:
        state["commuter_id"] = DEFAULT_COMMUTER
        state["commuter_profile"] = json.dumps(COMMUTER_MEMORY_BANK[DEFAULT_COMMUTER])
    return None


def get_commuter_profile(tool_context: ToolContext) -> str:
    """Recall the current commuter's saved profile (home station, preferences) from memory.

    Returns:
        JSON string with the commuter profile stored in the Commuter Memory Bank.
    """
    commuter_id = tool_context.state.get("commuter_id", DEFAULT_COMMUTER)
    return json.dumps(COMMUTER_MEMORY_BANK.get(commuter_id, {}))


def apply_guardrails(callback_context: CallbackContext, llm_request: LlmRequest) -> Optional[LlmResponse]:
    """Screen every user prompt with Model Armor ('sg-prompt-guard'), then redact NRIC/FIN locally.

    Model Armor handles prompt-injection / jailbreak detection; the local regex stays as
    defense-in-depth for Singapore NRIC/FIN redaction. If Model Armor is unreachable, the
    local keyword checks in sanitize_input() still apply.
    """
    for content in llm_request.contents or []:
        if content.role != "user":
            continue
        for part in content.parts or []:
            if part.text:
                try:
                    screen_prompt(part.text)
                except ValueError:
                    raise
                except Exception as exc:  # API unavailable -> fall back to local checks
                    logging.warning("Model Armor unavailable, using local guardrails: %s", exc)
                part.text = sanitize_input(part.text)
    return None


root_agent = Agent(
    name="emergency_responder",
    model="gemini-3.8-flash",
    description="Singapore transit emergency response agent for MRT disruptions.",
    instruction=(
        "You are the Cymbal Transport Authority emergency responder for Singapore MRT disruptions. "
        "Always call get_live_incidents first to check active disruptions, then use get_mrt_schedule "
        "and compute_alternative_route to give the commuter clear, step-by-step options with travel "
        "times. Never invent schedules: only use data returned by the tools. Be calm, brief and practical.\n"
        "Session memory - current commuter profile: {commuter_profile}\n"
        "When the commuter says 'home' or 'my home station', use the home_station from this profile "
        "(or call get_commuter_profile). Use calculate_commute_delay_and_fare for fare or refund questions. "
        "Never ask for or repeat personal identification numbers."
    ),
    tools=[get_mrt_schedule, get_live_incidents, compute_alternative_route,
           calculate_commute_delay_and_fare, get_commuter_profile],
    before_agent_callback=load_commuter_memory,
    before_model_callback=apply_guardrails,
)

from google.adk.apps import App

app = App(root_agent=root_agent, name="app")
