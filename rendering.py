"""Keep a drawing in memory and export it as a PNG."""

from io import BytesIO

from PIL import Image, ImageDraw

GRID_SIZE = 20
IMAGE_SIZE = 800
SUPERSAMPLE = 2
PIXEL_SIZE = IMAGE_SIZE * SUPERSAMPLE
CELL_SIZE = PIXEL_SIZE // GRID_SIZE
COLORS = {
    "blue": "#8994eb",
    "teal": "#5db8a6",
    "yellow": "#efc460",
    "coral": "#ed8d79",
    "ink": "#262c4f",
    "white": "#ffffff",
}


class DrawingCanvas:
    def __init__(self):
        self.image = Image.new("RGB", (PIXEL_SIZE, PIXEL_SIZE), "#fafbff")
        self.painter = ImageDraw.Draw(self.image)

        for cell in range(1, GRID_SIZE):
            offset = cell * CELL_SIZE
            self.painter.line((offset, 0, offset, PIXEL_SIZE), fill="#e3e6f0", width=SUPERSAMPLE)
            self.painter.line((0, offset, PIXEL_SIZE, offset), fill="#e3e6f0", width=SUPERSAMPLE)

    def draw_polygon(self, points: list[tuple[int, int]], color: str) -> None:
        pixels = [(x * CELL_SIZE, y * CELL_SIZE) for x, y in points]
        self.painter.polygon(pixels, fill=COLORS[color])
        self.painter.line([*pixels, pixels[0]], fill="#333a58", width=2 * SUPERSAMPLE, joint="curve")

    def to_png(self) -> bytes:
        output = BytesIO()
        self.image.resize((IMAGE_SIZE, IMAGE_SIZE), Image.Resampling.LANCZOS).save(output, format="PNG")
        return output.getvalue()
