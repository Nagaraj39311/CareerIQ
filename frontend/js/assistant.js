requireAuth();shell("assistant.html","AI Career Assistant","<div class=\"chat-box\" id=\"chat\"><div class=\"message assistant\">Hello! Ask me about resume readiness, skill gaps, jobs, learning plans, interviews, or projects.</div></div><div class=\"chat-input\"><input id=\"message\" placeholder=\"Ask CareerIQ...\"><button class=\"btn\" id=\"send\">Send</button></div>");
let conversationId = null;

async function send() {
  const input = document.querySelector("#message");
  const text = input.value.trim();
  if (!text) return;

  const chat = document.querySelector("#chat");
  chat.insertAdjacentHTML("beforeend", `<div class="message user">${escapeHtml(text)}</div>`);
  input.value = "";

  try {
    const response = await api("/agent/chat", {
      method: "POST",
      body: JSON.stringify({ message: text, conversation_id: conversationId }),
    });
    conversationId = response.conversation_id;
    chat.insertAdjacentHTML(
      "beforeend",
      `<div class="message assistant">${escapeHtml(response.response)}${response.provider_notice ? `<br><small>${escapeHtml(response.provider_notice)}</small>` : ""}</div>`,
    );
    chat.scrollTop = chat.scrollHeight;
  } catch (error) {
    chat.insertAdjacentHTML(
      "beforeend",
      `<div class="message assistant error">${escapeHtml(error.message)}</div>`,
    );
  }
}

document.querySelector("#send").onclick = send;
document.querySelector("#message").onkeydown = event => {
  if (event.key === "Enter") send();
};
