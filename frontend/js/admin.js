requireAuth();
shell("admin.html", "Admin Dashboard", '<div id="admin"><div class="loading">Loading platform analytics...</div></div>');

(async () => {
  try {
    const data = await api("/admin/dashboard");
    document.querySelector("#admin").innerHTML = `
      <div class="cards">
        <article class="card"><h3>Students</h3><div class="value">${escapeHtml(data.students)}</div></article>
        <article class="card"><h3>Active jobs</h3><div class="value">${escapeHtml(data.jobs)}</div></article>
        <article class="card"><h3>Companies</h3><div class="value">${escapeHtml(data.companies)}</div></article>
        <article class="card"><h3>Applications</h3><div class="value">${escapeHtml(data.applications)}</div></article>
      </div>
      <article class="card" style="margin-top:18px">
        <h3>Add job listing</h3>
        <form id="jobForm">
          <div class="page-grid">
            <div class="form-group"><label>Company</label><input name="company_name" required></div>
            <div class="form-group"><label>Job title</label><input name="title" required></div>
            <div class="form-group"><label>Location</label><input name="location"></div>
            <div class="form-group"><label>Work mode</label><select name="work_mode"><option>remote</option><option>hybrid</option><option>onsite</option></select></div>
            <div class="form-group"><label>Skills (comma separated)</label><input name="required_skills"></div>
            <div class="form-group"><label>Application URL</label><input name="application_url"></div>
          </div>
          <button class="btn">Publish listing</button><p id="status"></p>
        </form>
      </article>`;

    document.querySelector("#jobForm").onsubmit = async event => {
      event.preventDefault();
      try {
        await api("/admin/jobs", {
          method: "POST",
          body: JSON.stringify(Object.fromEntries(new FormData(event.target))),
        });
        document.querySelector("#status").textContent = "Job published successfully.";
        event.target.reset();
      } catch (error) {
        document.querySelector("#status").textContent = error.message;
      }
    };
  } catch (error) {
    document.querySelector("#admin").textContent = error.message;
  }
})();
