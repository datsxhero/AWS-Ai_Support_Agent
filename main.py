"""
Customer Support AI Agent — Starter Code
==========================================
Your task is to complete this file by implementing all sections marked
with # TODO comments.

Reference the step-by-step solution files and INSTRUCTIONS.md for guidance.
Do NOT copy the solution directly — work through each section yourself.

Run locally (after filling in config values):
  uv run main.py '{"prompt": "Hello", "customer_id": "CUST-123", "session_id": "s1"}'

Deploy to AgentCore:
  agentcore deploy

Invoke deployed agent:
  agentcore invoke '{"prompt": "Hello", "customer_id": "CUST-123", "session_id": "s1"}'
"""

# ── Imports ───────────────────────────────────────────────────────────────────
# These imports are provided. Do not remove them.
from strands import Agent, tool
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from bedrock_agentcore.memory import MemoryClient
from strands.models import BedrockModel
from strands.tools.mcp.mcp_client import MCPClient
from mcp.client.streamable_http import streamable_http_client
import argparse, json
import math
import os, asyncio, boto3
from strands.hooks import (
    HookProvider, AfterInvocationEvent, HookRegistry, MessageAddedEvent,
)
import logging
import uuid
from typing import Dict
from bedrock_agentcore.tools.code_interpreter_client import code_session
from strands_tools.browser import AgentCoreBrowser


logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger("CSAI_Agent")

# ── TODO 1 — App Initialisation ───────────────────────────────────────────────
# Create a BedrockAgentCoreApp instance.
# This registers the ASGI server for AgentCore deployment.
# There must be exactly one instance per deployment.
#
# Hint: app = BedrockAgentCoreApp()

app = BedrockAgentCoreApp()
# Suppress interactive tool-consent prompts (required in headless deployments).
os.environ["BYPASS_TOOL_CONSENT"] = "true"


# ── TODO 2 — Configuration ────────────────────────────────────────────────────
# Replace the placeholder strings with your actual AWS resource values.
# You collected these in Part 1 of the INSTRUCTIONS.
#
# GATEWAY_URL format: https://<alias>.gateway.bedrock-agentcore.<region>.amazonaws.com/mcp
# KB_ID     format: 10-character alphanumeric string from the KB console
# REGION:    your AWS region, e.g. "us-east-1"
# MEMORY_ID   format: shown in the AgentCore Memory console

GATEWAY_URL = "https://customersupportgateway-asptwtpaki.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp"   # TODO: Replace with your Gateway URL
KB_ID       = "BXKM6UMW36"       # TODO: Replace with your Knowledge Base ID
REGION      = "us-east-1"       # TODO: Replace with your AWS region
MEMORY_ID   = "customer_support_agent_memory-xKnMxL5gVP"       # TODO: Replace with your Memory ID


# ── TODO 3 — Model and Clients ────────────────────────────────────────────────
# Create:
#   1. A BedrockModel using model_id "global.amazon.nova-2-lite-v1:0"
#   2. A MemoryClient with region_name=REGION
#   3. A boto3 client for the "bedrock-agent-runtime" service in REGION
#
# Hint: model = BedrockModel(model_id=model_id)

model_id = "global.amazon.nova-2-lite-v1:0"

# Create the Bedrock model
model = BedrockModel(
    model_id=model_id,
    region_name=REGION,
)

# Create the Memory client
memory_client = MemoryClient(
    region_name=REGION,
)

# Create the Bedrock Agent Runtime client
_bedrock_runtime = boto3.client(
    "bedrock-agent-runtime",
    region_name=REGION,
)

# ── TODO 4 — Namespace Helper ─────────────────────────────────────────────────
# Implement get_namespaces() to return a dict mapping strategy type to
# namespace template string.
#
# Steps:
#   1. Call mem_client.get_memory_strategies(memory_id) to get strategy list
#   2. Return a dict: { strategy["type"]: strategy["namespaces"][0] for each strategy }
#
# Example output:
#   { "SEMANTIC": "cs_agent/{actorId}/facts",
#     "USER_PREFERENCE": "cs_agent/{actorId}/preferences" }

def get_namespaces(mem_client: MemoryClient, memory_id: str) -> Dict:
    """Return a dict mapping strategy type to namespace template string."""
    strategies = mem_client.get_memory_strategies(memory_id)
    namespaces = {}

    for strategy in strategies:
        strategy_type = (
            strategy.get("type")
            or strategy.get("memoryStrategyType")
        )
        templates = (
            strategy.get("namespaces")
            or strategy.get("namespaceTemplates")
            or []
        )

        if strategy_type and templates:
            namespaces[strategy_type] = templates[0]

    return namespaces


# ── TODO 5 — Memory Hook ──────────────────────────────────────────────────────
# Implement MemoryHook, a HookProvider subclass that adds long-term memory.
#
# The class needs:
#   __init__(self, actor_id, session_id, memory_client, memory_id)
#     — store all four as instance attributes
#     — call get_namespaces() and store the result as self.namespaces
#
#   retrieve_customer_context(self, event: MessageAddedEvent)
#     — only runs for plain-text user messages (not tool results)
#     — for each strategy namespace, call memory_client.retrieve_memories(
#         memory_id, namespace (formatted with actorId), query, top_k=5)
#     — collect non-empty memory texts tagged with their strategy type
#     — if any memories found, prepend them to the user message as:
#         "Customer Context:\n<memories>\n\n<original_message>"
#
#   save_support_interaction(self, event: AfterInvocationEvent)
#     — walk the message list backwards to find the last plain-text user
#       query and the last assistant response
#     — call memory_client.create_event(memory_id, actor_id, session_id,
#         messages=[(customer_query, "USER"), (agent_response, "ASSISTANT")])
#
#   register_hooks(self, registry: HookRegistry)
#     — register retrieve_customer_context on MessageAddedEvent
#     — register save_support_interaction on AfterInvocationEvent


class MemoryHook(HookProvider):
    """Long-term memory hook for the customer support agent."""

    def __init__(
        self,
        actor_id: str,
        session_id: str,
        memory_client: MemoryClient,
        memory_id: str,
    ):
        self.actor_id = actor_id
        self.session_id = session_id
        self.memory_client = memory_client
        self.memory_id = memory_id
        self.namespaces = get_namespaces(memory_client, memory_id)
        self.original_query = ""

    @staticmethod
    def _get_plain_text(message) -> str:
        """Return text only for messages containing plain-text blocks."""
        if not isinstance(message, dict):
            return ""

        if message.get("role") not in ("user", "assistant"):
            return ""

        content = message.get("content", [])
        if not isinstance(content, list) or not content:
            return ""

        texts = []
        for block in content:
            if not isinstance(block, dict):
                return ""
            if not isinstance(block.get("text"), str):
                return ""
            texts.append(block["text"])

        return "\n".join(texts).strip()

    @staticmethod
    def _get_memory_text(record) -> str:
        """Extract text from a retrieved memory record."""
        if not isinstance(record, dict):
            return ""

        content = record.get("content")

        if isinstance(content, dict):
            return str(content.get("text", "")).strip()

        if isinstance(content, str):
            return content.strip()

        return str(record.get("text", "")).strip()

    def retrieve_customer_context(self, event: MessageAddedEvent):
        """Retrieve relevant memories and prepend them to the user message."""
        message = event.message

        # Only process plain-text user messages, not tool results.
        query = self._get_plain_text(message)

        if not query or message.get("role") != "user":
            return

        if not self.original_query:
            self.original_query = query

        collected = []

        for strategy_type, template in self.namespaces.items():
            namespace = (
                template
                .replace("{actorId}", self.actor_id)
                .replace("{sessionId}", self.session_id)
            )

            try:
                records = self.memory_client.retrieve_memories(
                    memory_id=self.memory_id,
                    namespace=namespace,
                    query=query,
                    top_k=5,
                )

                for record in records:
                    memory_text = self._get_memory_text(record)
                    if memory_text:
                        collected.append(
                            f"[{strategy_type}] {memory_text}"
                        )

            except Exception:
                logger.warning(
                    "Memory retrieval failed for strategy %s",
                    strategy_type,
                    exc_info=True,
                )

        if collected:
            context = "\n".join(collected)
            message["content"] = [
                {
                    "text": (
                        f"Customer Context:\n{context}\n\n"
                        f"{query}"
                    )
                }
            ]

    def save_support_interaction(self, event: AfterInvocationEvent):
        """Save the completed turn to memory after the agent responds."""
        messages = event.agent.messages

        agent_response = ""
        assistant_index = None

        # Find the latest plain-text assistant response.
        for index in range(len(messages) - 1, -1, -1):
            message = messages[index]

            if (
                isinstance(message, dict)
                and message.get("role") == "assistant"
            ):
                text = self._get_plain_text(message)
                if text:
                    agent_response = text
                    assistant_index = index
                    break

        if assistant_index is None:
            logger.warning(
                "No plain-text assistant response found to save."
            )
            return

        # Find the latest plain-text user query before that response.
        customer_query = self.original_query

        if not customer_query:
            for index in range(assistant_index - 1, -1, -1):
                message = messages[index]
                if isinstance(message, dict) and message.get("role") == "user":
                    customer_query = self._get_plain_text(message)
                    if customer_query:
                        break

        if not customer_query:
            logger.warning(
                "No plain-text customer query found to save."
            )
            return

        try:
            self.memory_client.create_event(
                memory_id=self.memory_id,
                actor_id=self.actor_id,
                session_id=self.session_id,
                messages=[
                    (customer_query, "USER"),
                    (agent_response, "ASSISTANT"),
                ],
            )
            logger.info("Support interaction saved to memory.")

        except Exception:
            logger.warning(
                "Failed to save support interaction.",
                exc_info=True,
            )

    def register_hooks(self, registry: HookRegistry) -> None:
        """Register both memory callbacks."""
        registry.add_callback(
            MessageAddedEvent,
            self.retrieve_customer_context,
        )
        registry.add_callback(
            AfterInvocationEvent,
            self.save_support_interaction,
        )


# ── TODO 6 — Knowledge Base Tool ─────────────────────────────────────────────
# Implement search_knowledge_base(query) using the @tool decorator.
#
# Steps:
#   1. Guard: if KB_ID is empty return "Knowledge base not configured."
#   2. Call _bedrock_runtime.retrieve(
#          knowledgeBaseId=KB_ID,
#          retrievalQuery={"text": query}
#      )
#   3. Extract resp["retrievalResults"]; return a message if empty
#   4. Join the text chunks with "\n---\n" and return the result
#
# The docstring is the tool description — the model uses it to decide when
# to call this tool, so keep it clear and accurate.

@tool
def search_knowledge_base(query: str) -> str:
    """
    Search the Amazon product catalog and support knowledge base.
    Use this for product specifications, return policies, warranty
    information, loyalty program details, and order status definitions.

    Args:
        query: The question or topic to search for

    Returns:
        Relevant information retrieved from the knowledge base
    """
    # TODO: Implement the Knowledge Base search
    if not KB_ID or KB_ID == "<kbid>":
        return "Knowledge base not configured."

    try:
        resp = _bedrock_runtime.retrieve(
            knowledgeBaseId=KB_ID,
            retrievalQuery={"text": query},
        )

        results = resp.get("retrievalResults", [])

        if not results:
            return "No relevant information found in the knowledge base."

        chunks = []

        for result in results:
            content = result.get("content", {})
            text = content.get("text", "")

            if text and text.strip():
                chunks.append(text.strip())

        if not chunks:
            return "No readable text found in the knowledge base."

        return "\n---\n".join(chunks)

    except Exception:
        logger.exception("Knowledge Base search failed.")
        return "Knowledge base search failed. Please try again later."


# ── TODO 7 — Loyalty Discount Tool (Code Interpreter) ────────────────────────
# Implement calculate_loyalty_discount() using the @tool decorator.
#
# The tool must:
#   1. Build a self-contained Python code string that:
#       • Defines earn_rates: {"standard": 1, "device": 2, "fresh": 5}
#       • Defines tier_rates: {"Silver": 0.00, "Gold": 0.10, "Platinum": 0.15}
#       • Calculates points_redeemed (floor to nearest 500, cap at 50% of order)
#       • Calculates tier_discount (applied to subtotal after points)
#       • Calculates final_total, total_savings, points_earned, remaining_points
#       • Prints a JSON result dict
#   2. Execute the code with code_session(REGION).invoke("executeCode", {...})
#      using language="python" and clearContext=True
#   3. Return the first result event as a JSON string
#   4. Include a fallback that computes only the tier discount if the
#      Code Interpreter is unavailable

@tool
def calculate_loyalty_discount(
    loyalty_points: int,
    tier: str,
    order_total: float,
    product_category: str = "standard",
) -> str:
    """
    Calculate the loyalty discount for a customer order using the
    AgentCore Code Interpreter. Runs exact arithmetic in a secure sandbox.

    Args:
        loyalty_points:   Customer's current points balance
        tier:             Customer tier — Silver, Gold, or Platinum
        order_total:      Order total in USD
        product_category: standard, device, or fresh

    Returns:
        Full discount breakdown and final price
    """
    
    # Build a self-contained Python script for Code Interpreter.
    code = f"""
import json
import math

loyalty_points = {int(loyalty_points)}
tier = {json.dumps(tier)}
order_total = {float(order_total)}
product_category = {json.dumps(product_category)}

earn_rates = {{"standard": 1, "device": 2, "fresh": 5}}
tier_rates = {{"Silver": 0.00, "Gold": 0.10, "Platinum": 0.15}}

if order_total < 0 or loyalty_points < 0:
    raise ValueError("Order total and loyalty points must be non-negative.")

if tier not in tier_rates:
    raise ValueError("Invalid membership tier.")

if product_category not in earn_rates:
    raise ValueError("Invalid product category.")

# Each 500 points redeems $5; redemption cannot exceed 50% of the order.
available_points = (loyalty_points // 500) * 500
max_redeemable_points = int((order_total * 0.5) // 5) * 500
points_redeemed = min(available_points, max_redeemable_points)
points_discount = points_redeemed / 100.0

subtotal_after_points = max(0.0, order_total - points_discount)
tier_discount = subtotal_after_points * tier_rates[tier]
final_total = max(0.0, subtotal_after_points - tier_discount)
total_savings = order_total - final_total

points_earned = math.floor(final_total * earn_rates[product_category])
remaining_points = loyalty_points - points_redeemed + points_earned

result = {{
    "order_total": round(order_total, 2),
    "points_redeemed": points_redeemed,
    "points_discount": round(points_discount, 2),
    "tier_discount": round(tier_discount, 2),
    "tier_discount_pct": round(tier_rates[tier] * 100),
    "final_total": round(final_total, 2),
    "total_savings": round(total_savings, 2),
        "total_discount_pct": round(
        (total_savings / order_total * 100) if order_total > 0 else 0,
        2,
    ),
    "points_earned": points_earned,
    "remaining_points": remaining_points
}}

print(json.dumps(result))
"""

    try:
        with code_session(REGION) as client:
            response = client.invoke(
                "executeCode",
                {
                    "code": code,
                    "language": "python",
                    "clearContext": True,
                },
            )

        # Extract and verify Code Interpreter execution results.
        events = response.get("stream", [])
        results = []

        for event in events:
            if "result" in event:
                result = event["result"]
                logger.info(
                    "Code Interpreter result: %s",
                    json.dumps(result, default=str),
                )

                if result.get("isError"):
                    raise RuntimeError(
                        f"Code Interpreter execution failed: {result}"
                    )

                results.append(result)

        if not results:
            raise RuntimeError(
                "Code Interpreter returned no execution results."
            )

        result = results[-1]

        structured = result.get("structuredContent")
        if isinstance(structured, dict):
            stdout = structured.get("stdout", "").strip()
            if stdout:
                return stdout

        content = result.get("content", [])
        for block in content:
            if isinstance(block, dict) and isinstance(block.get("text"), str):
                text = block["text"].strip()
                if text:
                    return text

        raise RuntimeError("Code Interpreter returned no readable result.")

    except Exception as e:
        logger.warning(
            "Code Interpreter unavailable; using local fallback: %s",
            e,
        )

        earn_rates = {"standard": 1, "device": 2, "fresh": 5}
        tier_rates = {"Silver": 0.00, "Gold": 0.10, "Platinum": 0.15}

        if order_total < 0 or loyalty_points < 0:
            return json.dumps({
                "error": "Order total and loyalty points must be non-negative."
            })

        if tier not in tier_rates:
            return json.dumps({"error": "Invalid membership tier."})

        if product_category not in earn_rates:
            return json.dumps({"error": "Invalid product category."})

        # Safe fallback: apply only the tier discount.
        # Do not redeem or earn points when Code Interpreter is unavailable.
        points_redeemed = 0
        points_discount = 0.0
        tier_discount = order_total * tier_rates[tier]
        final_total = max(0.0, order_total - tier_discount)
        total_savings = order_total - final_total

        return json.dumps({
            "order_total": round(order_total, 2),
            "points_redeemed": points_redeemed,
            "points_discount": round(points_discount, 2),
            "tier_discount": round(tier_discount, 2),
            "tier_discount_pct": round(tier_rates[tier] * 100),
            "final_total": round(final_total, 2),
            "total_savings": round(order_total - final_total, 2),
            "points_earned": 0,
            "remaining_points": loyalty_points,
            "fallback": True,
        })

# ── TODO 8 — Agent Entrypoint ─────────────────────────────────────────────────
# Implement the invoke() function decorated with @app.entrypoint.
#
# Steps:
#   1. Extract user_input, actor_id, and session_id from the payload
#      (generate a UUID if session_id is missing)
#   2. Instantiate MemoryHook for this actor/session
#   3. Instantiate AgentCoreBrowser(region=REGION)
#   4. Build the tools list: [search_knowledge_base, calculate_loyalty_discount,
#                            agent_core_browser.browser]
#   5. Connect to the Gateway via MCPClient, load gateway_tools, extend tools list
#   6. Create and invoke the Agent with all tools, hooks, and system_prompt
#   7. Return the text from the first content block of the response
#   8. Handle exceptions gracefully

@app.entrypoint
async def invoke(payload, context=None):
    """
    Main handler called by AgentCore for every incoming request.
    """
    if not isinstance(payload, dict):
        return "Invalid request: payload must be a JSON object."

    user_input = payload.get("prompt") or payload.get("user_input")
    if not isinstance(user_input, str) or not user_input.strip():
        return "Please provide a customer question in the 'prompt' field."

    actor_id = str(
        payload.get("customer_id")
        or payload.get("actor_id")
        or "anonymous"
    )
    session_id = str(payload.get("session_id") or uuid.uuid4())

    if not GATEWAY_URL or GATEWAY_URL == "<gateway_url>":
        return "AgentCore Gateway is not configured yet."

    if not MEMORY_ID or MEMORY_ID == "<mem_id>":
        return "AgentCore Memory is not configured yet."

    memory_hook = MemoryHook(
        actor_id=actor_id,
        session_id=session_id,
        memory_client=memory_client,
        memory_id=MEMORY_ID,
    )

    agent_core_browser = AgentCoreBrowser(region=REGION)
    tools = [
        search_knowledge_base,
        calculate_loyalty_discount,
        agent_core_browser.browser,
    ]

    system_prompt = """
You are a customer support agent for NovaMart.

Rules:
1. For order tracking, use the Gateway order-tracker tools.
2. For refund requests, use refund-processor tools:
   - initiate_refund
   - check_refund_status
   - get_return_label
3. Collect the required order ID and reason before initiating a refund.
4. Never claim a refund was submitted unless the tool confirms success.
5. Use search_knowledge_base for policy questions when configured.
6. Use calculate_loyalty_discount for loyalty discount calculations.
7. Never invent order details, refund statuses, or company policies.
8. If a tool fails or returns no data, explain that clearly.
- Before initiating a refund, require both an order ID and a reason.
- Never initiate a refund if either field is missing; ask the customer for the missing information first.
"""

    try:
        with MCPClient(
            lambda: streamable_http_client(GATEWAY_URL)
        ) as mcp_client:
            gateway_tools = mcp_client.list_tools_sync()
            tools.extend(gateway_tools)

            agent = Agent(
                model=model,
                tools=tools,
                hooks=[memory_hook],
                system_prompt=system_prompt,
            )

            response = await agent.invoke_async(user_input)

            message = getattr(response, "message", None)
            if message is None and isinstance(response, dict):
                message = response.get("message", response)

            if isinstance(message, dict):
                content = message.get("content", [])
                if isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict) and isinstance(
                            block.get("text"), str
                        ):
                            return block["text"]

            return str(response)

    except Exception:
        logger.exception("Agent invocation failed.")
        return (
            "Sorry, the customer support agent encountered an error. "
            "Please try again later."
        )


if __name__ == "__main__":
    app.run()
