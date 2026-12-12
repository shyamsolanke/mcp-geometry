const form = document.querySelector("#draw-form");
const promptField = document.querySelector("#prompt");
const providerField = document.querySelector("#provider");
const modelField = document.querySelector("#model");
const drawButton = document.querySelector("#draw");
const exampleButton = document.querySelector("#example");
const status = document.querySelector("#status");
const canvas = document.querySelector("#grid");
const context = canvas.getContext("2d");
const emptyCanvas = document.querySelector("#empty-canvas");
const callList = document.querySelector("#calls");
const emptyCalls = document.querySelector("#empty-calls");
const callCount = document.querySelector("#call-count");
const drawingSource = document.querySelector("#drawing-source");

const gridSize = 20;
const scale = canvas.width / gridSize;
const colors = {
  blue: "#8994eb",
  teal: "#5db8a6",
  yellow: "#efc460",
  coral: "#ed8d79",
  ink: "#262c4f",
  white: "#ffffff",
};

function renderGrid(shapes) {
  context.clearRect(0, 0, canvas.width, canvas.height);
  context.strokeStyle = "#e3e6f0";
  context.lineWidth = 1;
  context.beginPath();
  for (let cell = 1; cell < gridSize; cell++) {
    const offset = cell * scale + 0.5;
    context.moveTo(offset, 0);
    context.lineTo(offset, canvas.height);
    context.moveTo(0, offset);
    context.lineTo(canvas.width, offset);
  }
  context.stroke();

  for (const shape of shapes) {
    context.fillStyle = colors[shape.color];
    context.strokeStyle = "#333a58";
    context.lineWidth = 2;
    context.beginPath();
    if (shape.type === "rectangle") {
      context.rect(shape.x * scale, shape.y * scale, shape.width * scale, shape.height * scale);
    } else if (shape.type === "triangle") {
      const [first, second, third] = shape.points;
      context.moveTo(first[0] * scale, first[1] * scale);
      context.lineTo(second[0] * scale, second[1] * scale);
      context.lineTo(third[0] * scale, third[1] * scale);
      context.closePath();
    }
    context.fill();
    context.stroke();
  }
  canvas.setAttribute("aria-label", `20 by 20 grid. ${shapes.length} shapes drawn.`);
}

function renderCalls(calls) {
  callList.replaceChildren();
  for (const call of calls) {
    const item = document.createElement("li");
    const name = document.createElement("code");
    name.className = "call-name";
    name.textContent = call.name;
    const args = document.createElement("p");
    args.className = "call-arguments";
    args.textContent = Object.entries(call.arguments)
      .map(([key, value]) => `${key}=${JSON.stringify(value)}`)
      .join(", ");
    item.append(name, args);
    if (call.error) {
      const error = document.createElement("p");
      error.className = "call-error";
      error.textContent = call.error;
      item.append(error);
    }
    callList.append(item);
  }
  emptyCalls.hidden = calls.length > 0;
  callCount.hidden = calls.length === 0;
  callCount.textContent = `${calls.length} ${calls.length === 1 ? "call" : "calls"}`;
}

async function requestDrawing(useExample) {
  const prompt = promptField.value.trim();
  if (!useExample && !prompt) {
    status.textContent = "Enter a drawing prompt first.";
    status.classList.add("error");
    promptField.focus();
    return;
  }

  const provider = useExample ? "example" : providerField.value;
  const source = useExample ? "Built-in example" : providerField.selectedOptions[0].textContent;
  const model = useExample ? "" : modelField.value.trim();
  drawButton.disabled = true;
  exampleButton.disabled = true;
  status.classList.remove("error");
  status.textContent = useExample ? "Drawing the example…" : `Waiting for ${source}…`;

  try {
    const response = await fetch("/api/draw", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ provider, prompt, model }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "The drawing request failed.");

    if (useExample) promptField.value = result.prompt;
    renderGrid(result.shapes);
    renderCalls(result.calls);
    const shapeCount = result.shapes.length;
    const errorCount = result.calls.length - shapeCount;
    emptyCanvas.hidden = shapeCount > 0;
    emptyCanvas.textContent = "No shapes to display";
    emptyCalls.textContent = "No drawing tools were called.";
    drawingSource.hidden = false;
    drawingSource.textContent = `${source}${model ? ` · ${model}` : ""} · ${result.prompt}`;
    status.textContent = shapeCount ? `Drew ${shapeCount} ${shapeCount === 1 ? "shape" : "shapes"}.` : "No shapes drawn.";
    if (errorCount) status.textContent += ` ${errorCount} ${errorCount === 1 ? "tool call failed" : "tool calls failed"}.`;
  } catch (error) {
    status.textContent = error.message;
    status.classList.add("error");
  } finally {
    drawButton.disabled = false;
    exampleButton.disabled = false;
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  requestDrawing(false);
});
exampleButton.addEventListener("click", () => requestDrawing(true));
providerField.addEventListener("change", () => { modelField.value = ""; });
renderGrid([]);
