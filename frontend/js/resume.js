requireAuth();
shell("resume.html", "AI Resume Analyzer", `
  <article class="card">
    <div class="dropzone"><h3>Upload resume PDF</h3>
      <input id="pdf" type="file" accept="application/pdf"><br><br>
      <button class="btn" id="upload">Analyze resume</button>
    </div>
    <p id="status" class="loading"></p>
  </article>
  <article class="card" style="margin-top:18px">
    <h2 class="section-title">Resume history</h2>
    <div id="resumeHistory" class="loading">Loading resume history...</div>
  </article>
  <div id="result"></div>
`);

async function loadResumeHistory() {
  const history = document.querySelector("#resumeHistory");
  try {
    const resumes = await api("/resume/history");
    history.innerHTML = resumes.length ? `<div class="table-wrap"><table class="table">
      <thead><tr><th>Resume</th><th>Score</th><th>Date</th><th></th></tr></thead>
      <tbody>${resumes.map(resume => `<tr>
        <td>${escapeHtml(resume.original_name || "Resume")}</td>
        <td>${escapeHtml(resume.score ?? "N/A")}</td>
        <td>${escapeHtml(resume.created_at.slice(0, 10))}</td>
        <td><button class="btn secondary delete-resume" data-id="${resume.id}" type="button">Delete</button></td>
      </tr>`).join("")}</tbody></table></div>` : '<p class="empty">No resumes uploaded yet.</p>';
    history.querySelectorAll(".delete-resume").forEach(button => {
      button.onclick = async () => {
        if (!confirm("Permanently delete this resume and its analysis?")) return;
        try {
          await api(`/resume/${button.dataset.id}`, { method: "DELETE" });
          await loadResumeHistory();
        } catch (error) {
          history.insertAdjacentHTML("beforeend", `<p class="error">${escapeHtml(error.message)}</p>`);
        }
      };
    });
  } catch (error) {
    history.textContent = error.message;
  }
}

document.querySelector("#upload").onclick = async () => {
  const file = document.querySelector("#pdf").files[0];
  const status = document.querySelector("#status");
  if (!file) {
    status.textContent = "Select a PDF resume first.";
    return;
  }

  const formData = new FormData();
  formData.append("file", file);
  status.textContent = "Extracting and analyzing resume...";

  try {
    const result = await api("/resume/upload", { method: "POST", body: formData });
    const analysis = result.analysis;
    status.textContent = "";
    document.querySelector("#result").innerHTML = `
      <div class="cards" style="margin-top:18px">
        <article class="card"><h3>Resume score</h3><div class="value">${escapeHtml(result.score)}/100</div></article>
        <article class="card"><h3>Skills found</h3><div class="value">${escapeHtml(analysis.extracted_skills.length)}</div></article>
        <article class="card"><h3>Missing sections</h3><div class="value">${escapeHtml(analysis.missing_sections.length)}</div></article>
      </div>
      <div class="card-grid">
        <article class="card">
          <h3>Extracted skills</h3>
          <p>${analysis.extracted_skills.map(skill => `<span class="badge">${escapeHtml(skill)}</span> `).join("") || "None detected"}</p>
          <h3>Strengths</h3><ul>${analysis.strengths.map(item => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
        </article>
        <article class="card"><h3>Improvements</h3><ul>${analysis.suggestions.map(item => `<li>${escapeHtml(item)}</li>`).join("")}</ul></article>
      </div>`;
    await loadResumeHistory();
  } catch (error) {
    status.textContent = error.message;
  }
};

loadResumeHistory();
