"""Drawing tools for a 20 × 20 grid. The MCP client launches this file."""

from typing import Annotated, Literal

from mcp.server.fastmcp import FastMCP, Image
from pydantic import Field

from rendering import GRID_SIZE, DrawingCanvas

Coordinate = Annotated[int, Field(strict=True, ge=0, le=GRID_SIZE)]
Length = Annotated[int, Field(strict=True, ge=1, le=GRID_SIZE)]
Color = Literal["blue", "teal", "yellow", "coral", "ink", "white"]

mcp = FastMCP("MCP Geometry")
# The web app starts a separate MCP process for each drawing request.
canvas = DrawingCanvas()


@mcp.tool(structured_output=True)
def draw_rectangle(
    x: Coordinate, y: Coordinate, width: Length, height: Length, color: Color
) -> dict[str, int | str]:
    """Draw a filled rectangle. (x, y) is its top-left corner on the grid."""
    right, bottom = x + width, y + height
    if right > GRID_SIZE or bottom > GRID_SIZE:
        raise ValueError("The rectangle must fit inside the 20 × 20 grid.")

    canvas.draw_polygon([(x, y), (right, y), (right, bottom), (x, bottom)], color)
    return {"type": "rectangle", "x": x, "y": y, "width": width, "height": height, "color": color}


@mcp.tool(structured_output=True)
def draw_triangle(
    x1: Coordinate, y1: Coordinate,
    x2: Coordinate, y2: Coordinate,
    x3: Coordinate, y3: Coordinate,
    color: Color,
) -> dict[str, str | list[list[int]]]:
    """Draw a filled triangle given three grid vertices (x1, y1), (x2, y2), (x3, y3)."""
    if (x2 - x1) * (y3 - y1) == (x3 - x1) * (y2 - y1):
        raise ValueError("The triangle's vertices must form a triangle with nonzero area.")

    points = [(x1, y1), (x2, y2), (x3, y3)]
    canvas.draw_polygon(points, color)
    return {"type": "triangle", "points": [list(point) for point in points], "color": color}


@mcp.tool(structured_output=False)
def show_drawing() -> Image:
    """Return a PNG of the current canvas, including all shapes drawn in this session."""
    return Image(data=canvas.to_png(), format="png")


if __name__ == "__main__":
    mcp.run(transport="stdio")
