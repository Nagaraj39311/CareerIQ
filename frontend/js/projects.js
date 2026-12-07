requireAuth();
shell("projects.html", "Project Recommendations", `
  <article class="card"><button class="btn" id="recommend">Recommend projects</button></article>
  <div id="projects" class="loading">Loading recommendations...</div>
`);

async function load() {
  try {
    render(await api("/projects/recommended"));
  } catch (error) {
    document.querySelector("#projects").textContent = error.message;
  }
}

function render(rows) {
  document.querySelector("#projects").innerHTML = rows.length ? `
    <div class="page-grid" style="margin-top:18px">
      ${rows.map(project => `
        <article class="card">
          <span class="badge">${escapeHtml(project.difficulty)}</span>
          <h3>${escapeHtml(project.title)}</h3>
          <p>${escapeHtml(project.description)}</p>
          <p><strong>Stack:</strong> ${escapeHtml(project.technology_stack)}</p>
          <p><strong>Skills:</strong> ${escapeHtml(project.skills_gained)}</p>
          <p><strong>Roadmap:</strong> ${escapeHtml(project.roadmap)}</p>
        </article>`).join("")}
    </div>` : '<article class="card empty" style="margin-top:18px">No recommendations yet.</article>';
}

document.querySelector("#recommend").onclick = async () => {
  try {
    const rows = await api("/projects/recommend", {
      method: "POST",
      body: JSON.stringify({ experience_level: "entry" }),
    });
    render(rows);
  } catch (error) {
    alert(error.message);
  }
};

load();
