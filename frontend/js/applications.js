requireAuth();
shell("applications.html", "Application Tracker", '<article class="card"><div id="apps" class="loading">Loading applications...</div></article>');

(async () => {
  const container = document.querySelector("#apps");
  try {
    const rows = await api("/applications");
    container.innerHTML = rows.length ? `
      <div class="table-wrap"><table class="table">
        <thead><tr><th>Job</th><th>Status</th><th>Notes</th><th>Date</th><th>Actions</th></tr></thead>
        <tbody>${rows.map(row => `
          <tr>
              <td><strong>${escapeHtml(row.job_title)}</strong><br><span class="muted">${escapeHtml(row.company)}</span></td>
              <td>
                <select class="application-status" data-id="${row.id}" aria-label="Application status">
                  ${["saved","applied","interview","offer","rejected","withdrawn"].map(status =>
                    `<option value="${status}" ${status === row.status ? "selected" : ""}>${escapeHtml(status)}</option>`
                  ).join("")}
                </select>
              </td>
              <td><input class="application-notes" data-id="${row.id}" value="${escapeHtml(row.notes || "")}" aria-label="Application notes"></td>
              <td>${escapeHtml(row.created_at.slice(0, 10))}</td>
              <td><div class="nav-actions">
                <button class="btn secondary save-application" data-id="${row.id}" type="button">Save</button>
                <button class="btn secondary delete-application" data-id="${row.id}" type="button">Delete</button>
              </div></td>
          </tr>`).join("")}</tbody>
      </table></div>` : '<div class="empty">No applications tracked yet.</div>';
    container.querySelectorAll(".save-application").forEach(button => {
        button.onclick = async () => {
          const id = button.dataset.id;
          const status = container.querySelector(`.application-status[data-id="${id}"]`).value;
          const notes = container.querySelector(`.application-notes[data-id="${id}"]`).value;
          try {
            await api(`/applications/${id}`, {
              method: "PATCH",
              body: JSON.stringify({ status, notes }),
            });
            button.textContent = "Saved";
          } catch (error) {
            button.textContent = "Try again";
            container.insertAdjacentHTML("beforeend", `<p class="error">${escapeHtml(error.message)}</p>`);
          }
        };
    });
    container.querySelectorAll(".delete-application").forEach(button => {
        button.onclick = async () => {
          if (!confirm("Remove this application from your tracker?")) return;
          try {
            await api(`/applications/${button.dataset.id}`, { method: "DELETE" });
            button.closest("tr").remove();
          } catch (error) {
            container.insertAdjacentHTML("beforeend", `<p class="error">${escapeHtml(error.message)}</p>`);
          }
        };
    });
  } catch (error) {
    container.textContent = error.message;
  }
})();
