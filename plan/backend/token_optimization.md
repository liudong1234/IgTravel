# Token Usage Optimization Plan

This plan outlines strategies to reduce LLM token consumption in the IgTravel backend.

## 1. Structured Output Enforcement
Currently, the LLM is asked to return JSON via a text prompt.
- **Goal:** Use LangChain's `with_structured_output` (for supported models like OpenAI or DeepSeek) to ensure the model only outputs the necessary JSON fields, avoiding verbose explanations or incorrect formats.
- **Benefit:** Reduces "reasoning" or "filler" tokens and ensures a more compact response.

## 2. Refined Prompting
- **Goal:** Minimize the system prompt while maintaining clarity.
- **Actions:**
    - Remove redundant instructions in `_build_planning_prompt`.
    - Use shorter keys in the JSON response (e.g., `desc` instead of `description`).
    - Move "Tips" generation to a rule-based system or a smaller, cheaper LLM call if necessary, rather than asking the main planner to generate them every time.

## 3. Request Payload Pruning
- **Goal:** Only send necessary parts of the `TravelPlanRequest` to the LLM.
- **Actions:**
    - Remove `user_settings` and other internal configuration from the prompt payload.
    - Pre-process `interests` to a comma-separated string instead of a full JSON list if it saves space.

## 4. Response Trimming
- **Goal:** Prevent the LLM from generating long summaries or repetitive tips.
- **Actions:**
    - Set `max_tokens` appropriately for the expected itinerary length.
    - Instruct the LLM to provide concise activity descriptions.

## 5. Schema Simplification
- **Goal:** Simplify the `itinerary` structure returned by the LLM.
- **Actions:**
    - Instead of `{"itinerary": [{"day": 1, "activities": [...]}]}`, use a more flat structure if possible, though the current one is already fairly efficient.
