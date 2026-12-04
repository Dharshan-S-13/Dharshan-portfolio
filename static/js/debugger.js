document.addEventListener("DOMContentLoaded", () => {
  const editor = document.getElementById("code-editor");
  const runButton = document.getElementById("run-button");
  const clearButton = document.getElementById("clear-button");
  const unsaved = document.getElementById("unsaved-indicator");
  const ids = ["empty-state", "loading-state", "error-card", "explanation-card", "fix-card", "output-card", "review-card", "chat-card", "notice"];
  let submissionId = null;
  let correctedCode = "";
  const byId = (id) => document.getElementById(id);
  const show = (id, visible = true) => byId(id).classList.toggle("hidden", !visible);

  function resetResults() {
    ids.forEach((id) => show(id, false));
    show("empty-state");
    submissionId = null;
    correctedCode = "";
    byId("chat-log").replaceChildren(Object.assign(document.createElement("p"), { className: "chat-hint", textContent: "Ask why the error happened or request another example." }));
  }
  editor.addEventListener("input", () => unsaved.classList.toggle("visible", true));
  clearButton.addEventListener("click", () => { editor.value = ""; unsaved.classList.remove("visible"); resetResults(); editor.focus(); });

  async function analyze() {
    const code = editor.value;
    if (!code.trim()) { byId("notice").textContent = "Add some Python code before running the debugger."; show("notice"); return; }
    if (code.length > 20000) { byId("notice").textContent = "Keep your code under 20,000 characters."; show("notice"); return; }
    ids.forEach((id) => show(id, false));
    show("loading-state");
    runButton.disabled = true;
    try {
      const response = await fetch("/api/analyze", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ code, language: "python" }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Analysis failed. Please try again.");
      submissionId = data.submission_id;
      if (data.status === "error") {
        byId("error-title").textContent = data.error_type || "Error";
        byId("error-message").textContent = data.error_message || "An unknown error occurred.";
        const line = data.line_number;
        byId("error-location").textContent = line ? `Near line ${line}` : "Line number unavailable";
        show("error-location", Boolean(line));
        show("error-card");
        byId("explanation").textContent = data.explanation || "No explanation was returned.";
        byId("concept-tag").textContent = data.concept_tag ? `LEARNING TOPIC · ${data.concept_tag}` : "";
        show("concept-tag", Boolean(data.concept_tag));
        show("explanation-card");
        correctedCode = data.corrected_code || "";
        byId("fixed-code").textContent = correctedCode;
        show("fix-card", Boolean(correctedCode));
        show("chat-card", Boolean(submissionId));
      } else {
        byId("program-output").textContent = data.output || "(No output)";
        show("output-card");
        byId("review-feedback").textContent = data.ai_feedback || "Your code ran successfully. Try changing an input and predicting the result.";
        show("review-card");
      }
      unsaved.classList.remove("visible");
    } catch (error) {
      byId("notice").textContent = error.message || "Could not reach the debugger. Check that the server is running.";
      show("notice");
    } finally {
      show("loading-state", false);
      runButton.disabled = false;
    }
  }
  runButton.addEventListener("click", analyze);
  editor.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") { event.preventDefault(); analyze(); }
    if (event.key === "Tab") { event.preventDefault(); const start = editor.selectionStart; editor.setRangeText("    ", start, editor.selectionEnd, "end"); editor.dispatchEvent(new Event("input")); }
  });
  byId("apply-fix").addEventListener("click", () => { if (correctedCode) { editor.value = correctedCode; editor.dispatchEvent(new Event("input")); editor.focus(); } });

  byId("chat-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const input = byId("chat-input");
    const message = input.value.trim();
    if (!message || !submissionId) return;
    input.value = "";
    addChatMessage(message, "user");
    const button = byId("chat-form").querySelector("button");
    button.disabled = true;
    try {
      const response = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ submission_id: submissionId, message }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Could not get a reply.");
      addChatMessage(data.reply, "assistant");
    } catch (error) { addChatMessage(error.message, "assistant"); }
    finally { button.disabled = false; input.focus(); }
  });
  function addChatMessage(text, role) {
    const log = byId("chat-log");
    const hint = log.querySelector(".chat-hint");
    if (hint) hint.remove();
    const message = document.createElement("p");
    message.className = `chat-message chat-${role}`;
    message.textContent = text;
    log.appendChild(message);
    log.scrollTop = log.scrollHeight;
  }
});
