"""Connect the web app, the existing LLM client, and the drawing tools."""

import asyncio
import json
import sys
from datetime import timedelta
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import ImageContent

from llm_client import ask_llm

MAX_CALLS = 24
SHOW_DRAWING_TOOL = "show_drawing"
EXAMPLE_PROMPT = "Draw a house with a triangular roof and a door."
EXAMPLE_CALLS = [
    {"name": "draw_rectangle", "arguments": {"x": 5, "y": 9, "width": 10, "height": 8, "color": "blue"}},
    {"name": "draw_triangle", "arguments": {"x1": 4, "y1": 9, "x2": 10, "y2": 4, "x3": 16, "y3": 9, "color": "coral"}},
    {"name": "draw_rectangle", "arguments": {"x": 9, "y": 13, "width": 2, "height": 4, "color": "ink"}},
]


def parse_plan(text: str) -> list:
    # Some models wrap JSON in a Markdown code block even when asked for raw JSON.
    text = text.strip()
    if text.startswith("```") and text.endswith("```"):
        _, _, text = text.partition("\n")
        text = text.removesuffix("```").strip()

    try:
        plan = json.loads(text)
        # Keep non-finite numbers out of the JSON response sent to the browser.
        json.dumps(plan, allow_nan=False)
    except (ValueError, RecursionError) as error:
        raise RuntimeError("The model returned invalid JSON for the drawing. Try again.") from error

    calls = plan.get("calls") if isinstance(plan, dict) else None
    if not isinstance(calls, list) or len(calls) > MAX_CALLS:
        raise RuntimeError(f"The model must return a list of at most {MAX_CALLS} tool calls.")

    for call in calls:
        if (
            not isinstance(call, dict)
            or not isinstance(call.get("name"), str)
            or not isinstance(call.get("arguments"), dict)
        ):
            raise RuntimeError("A model tool call is missing a name or arguments.")

    return calls


async def draw(provider: str, prompt: str, model: str = "") -> dict:
    server = StdioServerParameters(
        command=sys.executable, args=[str(Path(__file__).with_name("mcp_server.py"))]
    )
    shapes = []
    history = []

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write, read_timeout_seconds=timedelta(seconds=10)) as session:
            await session.initialize()
            tools = [tool for tool in (await session.list_tools()).tools if tool.name != SHOW_DRAWING_TOOL]
            tool_names = {tool.name for tool in tools}

            if provider == "example":
                calls = EXAMPLE_CALLS
            else:
                tool_schemas = [
                    {"name": tool.name, "description": tool.description, "inputSchema": tool.inputSchema}
                    for tool in tools
                ]
                instructions = (
                    "Plan a drawing on a 20 by 20 grid. The origin is at the top-left. "
                    "X increases to the right and Y increases down. Grid edges are 0 and 20. "
                    "Use whole-number coordinates and draw backgrounds before foreground shapes. "
                    f"Use only the tools below, with at most {MAX_CALLS} calls in drawing order. "
                    'Return only JSON in the form {"calls": [{"name": "tool_name", "arguments": {}}]}. '
                    'If the request cannot be drawn with the available tools, return {"calls": []}.\n'
                    f"Available tools: {json.dumps(tool_schemas)}\n"
                    f"Drawing request: {json.dumps(prompt)}"
                )
                try:
                    calls = parse_plan(await asyncio.to_thread(ask_llm, provider, instructions, model))
                except RuntimeError as error:
                    return {"error": str(error)}

            for call in calls:
                name = call["name"]
                arguments = call["arguments"]
                entry = {"name": name, "arguments": arguments}
                if name not in tool_names:
                    entry["error"] = "This drawing tool is unavailable."
                else:
                    result = await session.call_tool(name, arguments)
                    if result.isError or not isinstance(result.structuredContent, dict):
                        details = "\n".join(block.text for block in result.content if block.type == "text")
                        entry["error"] = details or "The tool returned no shape."
                    else:
                        shapes.append(result.structuredContent)
                history.append(entry)

            result = await session.call_tool(SHOW_DRAWING_TOOL)
            if not result.isError:
                for content in result.content:
                    if isinstance(content, ImageContent) and content.mimeType == "image/png":
                        return {
                            "shapes": shapes,
                            "calls": history,
                            "image": f"data:image/png;base64,{content.data}",
                        }

    return {"error": "The MCP server could not return the drawing image."}
