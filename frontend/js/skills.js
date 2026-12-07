requireAuth();
shell("skills.html", "Skill Gap Analysis", `
  <article class="card">
    <div class="form-group"><label for="role">Target role</label><input id="role" value="Python Backend Developer"></div>
    <button class="btn" id="analyze">Analyze skill gap</button>
  </article>
  <div id="result" class="loading">Loading analysis...</div>
`);

async function load() {
  try {
    render(await api("/skills/gaps"));
  } catch (error) {
    renderError(error);
  }
}

async function analyze() {
  const role = document.querySelector("#role").value;
  try {
    const result = await api("/skills/analyze", {
      method: "POST",
      body: JSON.stringify({ target_role: role }),
    });
    render(result);
  } catch (error) {
    renderError(error);
  }
}

function renderError(error) {
  document.querySelector("#result").textContent = error.message;
}

function render(result) {
  document.querySelector("#result").innerHTML = `
    <div class="cards" style="margin-top:18px">
      <article class="card"><h3>Readiness</h3><div class="value">${escapeHtml(result.score)}%</div></article>
      <article class="card"><h3>Matched skills</h3><div class="value">${escapeHtml(result.matched.length)}</div></article>
      <article class="card"><h3>Missing skills</h3><div class="value">${escapeHtml(result.missing.length)}</div></article>
      <article class="card"><h3>Timeline</h3><div class="value">${escapeHtml(result.timeline)}</div></article>
    </div>
    <div class="card-grid">
      <article class="card"><h3>Matched</h3><p>${result.matched.map(skill => `<span class="badge success">${escapeHtml(skill)}</span> `).join("") || "None"}</p></article>
      <article class="card"><h3>Priority learning areas</h3><p>${result.priority.map(skill => `<span class="badge">${escapeHtml(skill)}</span> `).join("") || "None"}</p></article>
    </div>`;
}

document.querySelector("#analyze").onclick = analyze;
load();
