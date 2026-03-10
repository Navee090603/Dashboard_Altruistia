# AI Agent Architecture (Rule-Based, LLM-Ready)

## Purpose
The AI agent analyzes persisted monitoring event logs and emits anomaly insights for operations.

## Current Design
- Module: `monitoring_engine.ai_agent.RuleBasedAIAgent`
- Input: `StateStore` event logs (`events` table)
- Output: `EventType.AI_INSIGHT` events pushed into the same central queue as SLA/workflow events
- Integration point: `MonitoringEngine._ai_loop()`

## Detection Rules
1. Repeated SLA breach pattern (`SLA_BREACH` count >= 3/day)
2. Conversion delay trend spike (`CONVERSION_DELAY` today >= 40% over yesterday)
3. Missing output pattern (`FILE_MISSING` on STEP_3 >= 2/day)
4. STEP_1 stuck frequency (`FILE_STUCK` on STEP_1 >= 2/day)
5. Workflow anomaly burst (`CRITICAL` severity count >= 5/day)

## Example Insights
- "Conversion delays increased by 40% today."
- "Files frequently stuck in STEP_1."
- "Missing STEP_3 output pattern detected."

## LLM-Ready Evolution
Future adapter interface:
- `InsightExplainer.generate(insight_event, context_window)`
- Plug in LLM summarization/explanation without changing detection core.
- Keep deterministic rule detections as guardrails; LLM adds narrative and triage suggestions.
