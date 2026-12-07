requireAuth();
shell("jobs.html", "Job Explorer", `
  <article class="card">
    <div class="page-grid">
      <div class="form-group"><label for="q">Job title or keywords</label><input id="q" placeholder="Python Developer"></div>
      <div class="form-group"><label for="location">City or region</label><input id="location" placeholder="Bangalore or Remote"></div>
      <div class="form-group"><label for="country">Country</label><select id="country">
        <option value="in" selected>India</option><option value="gb">United Kingdom</option><option value="us">United States</option>
        <option value="ca">Canada</option><option value="au">Australia</option><option value="nz">New Zealand</option>
        <option value="sg">Singapore</option><option value="de">Germany</option><option value="fr">France</option>
        <option value="nl">Netherlands</option><option value="it">Italy</option><option value="es">Spain</option>
        <option value="at">Austria</option><option value="be">Belgium</option><option value="br">Brazil</option>
        <option value="pl">Poland</option><option value="ru">Russia</option><option value="za">South Africa</option>
      </select></div>
      <div class="form-group"><label for="mode">Work mode</label><select id="mode"><option value="">All</option><option value="remote">Remote</option><option value="hybrid">Hybrid</option><option value="onsite">Onsite</option></select></div>
    </div>
    <button class="btn" id="search">Search jobs</button>
    <p class="muted">Searches CareerIQ listings and configured authorized providers. Results depend on provider coverage and country.</p>
  </article>
  <article class="card" style="margin-top:18px">
    <div id="sourceStatus" aria-live="polite"></div>
    <div id="jobs" class="loading">Loading opportunities...</div>
    <div id="pagination" class="toolbar"></div>
    <div id="jobFeedback" aria-live="polite"></div>
  </article>
`);

let currentPage = 1;

async function loadJobs() {
  const params = new URLSearchParams({
    q: document.querySelector("#q").value,
    location: document.querySelector("#location").value,
    work_mode: document.querySelector("#mode").value,
    country: document.querySelector("#country").value,
    page: currentPage,
  });
  const jobs = document.querySelector("#jobs");
  jobs.innerHTML = '<div class="loading">Loading opportunities...</div>';
  try {
    const response = await api("/jobs/search?" + params);
    const rows = response.results;
    document.querySelector("#sourceStatus").innerHTML = response.sources
      .filter(source => !source.ok)
      .map(source => `<p class="error">${escapeHtml(source.message)}</p>`)
      .join("");
    jobs.innerHTML = rows.length ? `
      <div class="table-wrap">
        <table class="table">
          <thead><tr><th>Role</th><th>Location</th><th>Mode</th><th>Required skills</th><th>Source</th><th>Actions</th></tr></thead>
          <tbody>${rows.map(job => `
            <tr>
              <td><button class="btn secondary" data-action="details" data-id="${job.id}">${escapeHtml(job.title)}</button></td>
              <td>${escapeHtml(job.location || "Not specified")}</td>
              <td>${escapeHtml(job.work_mode)}</td>
              <td>${escapeHtml(job.required_skills || "Not specified")}</td>
              <td>${escapeHtml(job.source)}</td>
              <td><div class="nav-actions">
                <button class="btn secondary" data-action="match" data-id="${job.id}">Match</button>
                <button class="btn" data-action="save" data-id="${job.id}">Track</button>
              </div></td>
            </tr>`).join("")}</tbody>
        </table>
      </div>` : '<div class="empty">No jobs match these filters. Try another location, country, or keywords.</div>';
    document.querySelector("#pagination").innerHTML = `
      <span class="muted">Page ${response.page} · ${response.total_results} provider/local results</span>
      <div class="nav-actions">
        <button class="btn secondary" id="previousPage" ${currentPage <= 1 ? "disabled" : ""}>Previous</button>
        <button class="btn secondary" id="nextPage" ${!response.has_more ? "disabled" : ""}>Next</button>
      </div>`;
    document.querySelector("#previousPage").onclick = () => { currentPage -= 1; loadJobs(); };
    document.querySelector("#nextPage").onclick = () => { currentPage += 1; loadJobs(); };
  } catch (error) {
    jobs.innerHTML = `<div class="empty error">${escapeHtml(error.message)}</div>`;
    document.querySelector("#sourceStatus").textContent = "";
    document.querySelector("#pagination").textContent = "";
  }
}

document.querySelector("#search").onclick = () => { currentPage = 1; loadJobs(); };
document.querySelector("#jobs").addEventListener("click", async event => {
  const button = event.target.closest("button[data-action]");
  if (!button) return;
  const { action, id } = button.dataset;
  const feedback = document.querySelector("#jobFeedback");
  feedback.innerHTML = '<p class="loading">Working...</p>';

  try {
    if (action === "details") {
      const job = await api(`/jobs/${id}`);
      feedback.innerHTML = `
        <article class="card" style="margin-top:18px">
          <div class="toolbar"><h2 class="section-title">${escapeHtml(job.title)} · ${escapeHtml(job.company)}</h2>
            ${job.application_url ? `<a class="btn" href="${escapeHtml(job.application_url)}" target="_blank" rel="noopener noreferrer">Open application</a>` : ""}
          </div>
          <p>${escapeHtml(job.description || "No description provided.")}</p>
          <p><strong>Required skills:</strong> ${escapeHtml(job.required_skills || "Not specified")}</p>
          <p class="muted">Source: ${escapeHtml(job.source)} · Last verified: ${escapeHtml(job.last_verified.slice(0, 10))}</p>
        </article>`;
    } else if (action === "match") {
      const match = await api("/jobs/match", { method:"POST", body:JSON.stringify({ job_id:Number(id) }) });
      feedback.innerHTML = `
        <article class="card" style="margin-top:18px">
          <h2 class="section-title">Skill compatibility: ${escapeHtml(match.compatibility_score)}%</h2>
          <p><strong>Matched:</strong> ${escapeHtml(match.matched_skills.join(", ") || "No matching skills recorded")}</p>
          <p><strong>Skills to develop:</strong> ${escapeHtml(match.missing_skills.join(", ") || "No required skills missing")}</p>
        </article>`;
    } else if (action === "save") {
      await api("/applications", {
        method:"POST",
        body:JSON.stringify({ job_id:Number(id), status:"saved", notes:"Saved from Job Explorer" }),
      });
      feedback.innerHTML = '<p class="success">Job added to your application tracker.</p>';
      button.textContent = "Tracked";
      button.disabled = true;
    }
  } catch (error) {
    feedback.innerHTML = `<p class="error">${escapeHtml(error.message)}</p>`;
  }
});

document.querySelector("#q").addEventListener("keydown", event => {
  if (event.key === "Enter") { currentPage = 1; loadJobs(); }
});
loadJobs();
