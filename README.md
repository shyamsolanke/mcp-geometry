# MCP Geometry

Give a language model a prompt and see what it draws on a 20 × 20 grid using rectangles and triangles. The app shows the drawing alongside the Model Context Protocol (MCP) tool calls that produced it, so you can compare how models approach the same prompt.

## Model comparison

Six models received the same two prompts, “Draw a robot face” and “Draw a sunflower.” The animation shows their drawings side by side. Empty cards mark runs that returned no drawing.

![Model comparison animation showing robot faces and sunflowers drawn on a grid](docs/mcp-geometry-model-comparison.gif)

## Run locally

From the project directory, use Python 3.11 or newer.

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python server.py
```

Open [the local app](http://127.0.0.1:8765) and click **Try example**. The built-in house runs through the real MCP drawing tools without an API key. For your own prompt, start the server from a terminal with `GEMINI_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY` set, choose that provider, and click **Draw**. Use **Model settings** to enter a model ID if you want to override the default from `llm_client.py`.

If port 8765 is busy, run `python server.py --port 8766` and open the address printed in the terminal.

## How it works

![Architecture animation showing how a prompt travels from the browser to the Python backend, language model, and MCP drawing tools](docs/mcp-geometry-flow.gif)

1. `server.py` starts a Python web server on `127.0.0.1`. `do_GET` serves the HTML, CSS, and JavaScript to the browser.
2. `static/app.js` sends the form values as JSON to `POST /api/draw`. `do_POST` in `server.py` reads those values and calls `draw`.
3. `drawing.py` opens a local MCP connection to `mcp_server.py` and discovers `draw_rectangle` and `draw_triangle`. It gives their names and argument schemas to the model using `llm_client.py`. The model returns a JSON list of requested calls in one response.
4. `drawing.py` sends each requested call to the MCP server. The MCP tools validate the coordinates and return shape data. The browser receives the shapes and call history as JSON and renders them side by side.

## What comes next

- Save and replay attempts to compare drawings and tool calls across models.
- Let a model review its finished drawing and revise it.
- Give the model a five-shape limit and see which details it keeps.
- Explore whether a score for matching the prompt could serve as a reward for reinforcement learning.
