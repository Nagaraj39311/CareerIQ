const DEFAULT_API_URL = "https://careeriq-2dqa.onrender.com";
const configuredApiUrl = document.querySelector('meta[name="careeriq-api-url"]')?.content
  || localStorage.getItem("careeriq_api_url")
  || DEFAULT_API_URL;
const API_URL = configuredApiUrl.trim().replace(/\/+$/, "");

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, character => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;",
  })[character]);
}

async function api(path, options = {}) {
  if (!API_URL) {
    throw new Error("CareerIQ API URL is not configured. Set the careeriq-api-url meta tag or careeriq_api_url in local storage.");
  }
  const token = localStorage.getItem("careeriq_token");
  const headers = options.headers ? new Headers(options.headers) : new Headers();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  let response;
  try {
    response = await fetch(API_URL + path, { ...options, headers });
  } catch (error) {
    throw new Error(
      `Unable to reach the CareerIQ API. Check your connection and that ${API_URL} is available.`,
    );
  }
  const text = await response.text();
  let data = {};
  if (text) {
    try { data = JSON.parse(text); } catch { data = { detail: text }; }
  }
  if (!response.ok) throw new Error(data.detail || "Request failed");
  return data;
}

function requireAuth() {
  if (!localStorage.getItem("careeriq_token")) {
    location.href = "login.html";
  }
}

function sidebar(active) {
  const links = [
    ["dashboard.html","Dashboard"],["profile.html","Profile"],["resume.html","Resume Analyzer"],
    ["jobs.html","Job Explorer"],["skills.html","Skill Gap"],["roadmap.html","Learning Roadmap"],
    ["interview.html","Interview Studio"],["projects.html","Projects"],["assistant.html","AI Assistant"],
    ["applications.html","Applications"],["admin.html","Admin"]
  ];
  if (localStorage.getItem("careeriq_role") !== "admin") {
    links.splice(links.findIndex(([, label]) => label === "Admin"), 1);
  }
  return `<aside class="sidebar"><div class="brand">Career<span>IQ</span></div><nav>${links.map(([href,label])=>`<a class="${active===href?'active':''}" href="${href}">${label}</a>`).join("")}</nav></aside>`;
}

function shell(active, title, content) {
  document.body.innerHTML = `<div class="app-shell">${sidebar(active)}<main class="main"><div class="topbar"><h1>${title}</h1><div class="topbar-actions">${window.themeToggleMarkup()}<button class="btn secondary" onclick="logout()">Log out</button></div></div>${content}</main></div>`;
}

function logout() {
  localStorage.removeItem("careeriq_token");
  localStorage.removeItem("careeriq_role");
  location.href = "login.html";
}
