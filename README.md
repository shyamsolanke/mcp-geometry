# MCP Geometry

A learning project that compares how language models build figures on a 20 × 20 grid using drawing tools exposed through the Model Context Protocol (MCP).

## First demo

- Enter a prompt such as "Draw a house with a triangular roof and a door."
- Watch the model choose tools and supply coordinates.
- See the drawing and tool calls side by side.

The first demo is planned as a local browser UI, a Python API, and an MCP server exposing `draw_rectangle` and `draw_triangle`.

## What comes next

Save and replay each attempt, then give different models the same prompt and compare their drawings and tool calls.
