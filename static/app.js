const form = document.querySelector("#draw-form");
const promptField = document.querySelector("#prompt");
const providerField = document.querySelector("#provider");
const modelField = document.querySelector("#model");
const drawButton = document.querySelector("#draw");
const exampleButton = document.querySelector("#example");
const status = document.querySelector("#status");
const drawingImage = document.querySelector("#grid");
const emptyCanvas = document.querySelector("#empty-canvas");
const callList = document.querySelector("#calls");
const emptyCalls = document.querySelector("#empty-calls");
const callCount = document.querySelector("#call-count");
const drawingSource = document.querySelector("#drawing-source");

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
    renderCalls(result.calls);
    const shapeCount = result.shapes.length;
    const errorCount = result.calls.length - shapeCount;
    drawingImage.src = result.image;
    drawingImage.alt = `20 by 20 grid. ${shapeCount} ${shapeCount === 1 ? "shape" : "shapes"} drawn.`;
    drawingImage.hidden = false;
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
