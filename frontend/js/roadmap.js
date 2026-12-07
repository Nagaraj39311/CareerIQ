requireAuth();
shell("roadmap.html", "Learning Roadmap", `
  <article class="card"><button class="btn" id="generate">Generate personalized roadmap</button></article>
  <div id="tasks" class="loading">Loading roadmap...</div>
`);

async function load() {
  try {
    const result = await api("/roadmap");
    render(result.tasks);
  } catch (error) {
    document.querySelector("#tasks").textContent = error.message;
  }
}

function render(tasks) {
  document.querySelector("#tasks").innerHTML = tasks.length ? `
    <div class="page-grid" style="margin-top:18px">
      ${tasks.map(task => `
        <article class="card">
          <h3>Week ${escapeHtml(task.week)}</h3>
          <h4>${escapeHtml(task.title)}</h4>
          <p>${escapeHtml(task.description)}</p>
          <label><input type="checkbox" data-task="${escapeHtml(task.id)}" ${task.completed ? "checked" : ""}> Completed</label>
        </article>`).join("")}
    </div>` : '<article class="card empty" style="margin-top:18px">Generate a roadmap to begin your plan.</article>';

  document.querySelectorAll("[data-task]").forEach(checkbox => {
    checkbox.onchange = async () => {
      try {
        await api(`/roadmap/tasks/${encodeURIComponent(checkbox.dataset.task)}`, {
          method: "PATCH",
          body: JSON.stringify({ completed: checkbox.checked }),
        });
      } catch (error) {
        checkbox.checked = !checkbox.checked;
        alert(error.message);
      }
    };
  });
}

document.querySelector("#generate").onclick = async () => {
  const tasks = document.querySelector("#tasks");
  tasks.textContent = "Generating roadmap...";
  try {
    const result = await api("/roadmap/generate", { method: "POST", body: JSON.stringify({}) });
    render(result.tasks);
  } catch (error) {
    tasks.textContent = error.message;
  }
};

load();
