// The browser sends messages to Python. Keep API keys on the server.
const form = document.querySelector("#chat");
const input = document.querySelector("#message");
const messages = document.querySelector("#messages");
const status = document.querySelector("#status");
const reset = document.querySelector("#reset");
const send = document.querySelector("#send");

const chips = document.querySelectorAll(".chip");

function setBusy(busy) {
  reset.disabled = busy;
  send.disabled = busy;
  chips.forEach((chip) => { chip.disabled = busy; });
}

// Text nodes and links only: user and model text can never become executable HTML.
function addText(row, text) {
  for (const part of text.split(/(https?:\/\/[^\s]+)/)) {
    if (/^https?:\/\//.test(part)) {
      const link = document.createElement("a");
      link.href = part;
      link.textContent = part;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      row.append(link);
    } else {
      row.append(part.replaceAll("**", ""));
    }
  }
}

function addMessage(role, message, tools = []) {
  const row = document.createElement("article");
  row.className = role;
  const who = document.createElement("strong");
  who.textContent = role === "user" ? "You" : "EcoGuard";
  row.append(who);
  addText(row, message);
  if (tools.length) {
    const used = document.createElement("small");
    used.textContent = "Tools used: " + tools.join(", ");
    row.append(used);
  }
  messages.append(row);
  row.scrollIntoView({ block: "nearest" });
}

async function request(path, body) {
  const options = body === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const response = await fetch(path, options);
  const result = await response.json();
  if (!response.ok) {
    throw new Error(typeof result.detail === "string" ? result.detail : "Check the request and try again.");
  }
  return result;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message || send.disabled) return;
  setBusy(true);
  status.textContent = "EcoGuard is checking…";
  try {
    const result = await request("/api/chat", { message });
    addMessage("user", message);
    addMessage("assistant", result.answer, result.tools);
    input.value = "";
    status.textContent = "Reply received.";
  } catch (error) {
    status.textContent = error.message;
  } finally {
    setBusy(false);
  }
});

reset.addEventListener("click", async () => {
  setBusy(true);
  try {
    await request("/api/reset", {});
    messages.replaceChildren();
    input.value = "";
    status.textContent = "New conversation started.";
  } catch (error) {
    status.textContent = error.message;
  } finally {
    setBusy(false);
  }
});

chips.forEach((chip) => chip.addEventListener("click", () => {
  input.value = chip.textContent;
  form.requestSubmit();
}));

request("/api/session").then((session) => {
  for (const message of session.messages) addMessage(message.role, message.content);
  status.textContent = session.configured ? "Ready" : "Add your project prompt and API key to begin.";
  setBusy(false);
}).catch((error) => {
  status.textContent = error.message + " Refresh the page to reconnect.";
});
