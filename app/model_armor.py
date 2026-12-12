"""Google Cloud Model Armor screening with the 'sg-prompt-guard' template."""
import logging
import os
import re

from google.api_core.client_options import ClientOptions
from google.cloud import modelarmor_v1

TEMPLATE_ID = "sg-prompt-guard"
_client = None


def _get_client(location: str) -> modelarmor_v1.ModelArmorClient:
    global _client
    if _client is None:
        _client = modelarmor_v1.ModelArmorClient(
            client_options=ClientOptions(api_endpoint=f"modelarmor.{location}.rep.googleapis.com"))
    return _client


def screen_prompt(prompt: str) -> None:
    """Screen a user prompt with Model Armor. Raise ValueError if any filter matches.

    Uses PROJECT_ID / DEPLOY_LOCATION from the environment (.env).
    """
    project = os.environ.get("PROJECT_ID") or os.environ.get("GOOGLE_CLOUD_PROJECT")
    location = os.environ.get("DEPLOY_LOCATION", "asia-southeast1")
    request = modelarmor_v1.SanitizeUserPromptRequest(
        name=f"projects/{project}/locations/{location}/templates/{TEMPLATE_ID}",
        user_prompt_data=modelarmor_v1.DataItem(text=prompt),
    )
    result = _get_client(location).sanitize_user_prompt(request=request).sanitization_result
    if result.filter_match_state == modelarmor_v1.FilterMatchState.MATCH_FOUND:
        matched = [name for name, fr in result.filter_results.items()
                   if re.search(r"match_state:\s*MATCH_FOUND\b", str(fr))]
        raise ValueError(f"Model Armor blocked this prompt (template '{TEMPLATE_ID}', filters: {matched})")
    logging.info("Model Armor: prompt passed '%s'", TEMPLATE_ID)
