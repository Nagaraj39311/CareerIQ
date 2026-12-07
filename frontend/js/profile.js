requireAuth();

shell("profile.html","Student Profile",`
  <div class="card-grid">
    <article class="card">
      <h2 class="section-title">Personal and career details</h2>
      <form id="profileForm">
        <div class="page-grid">
          <div class="form-group"><label for="education">Education</label><input id="education" name="education" placeholder="B.Tech Computer Science"></div>
          <div class="form-group"><label for="graduation_year">Graduation year</label><input id="graduation_year" name="graduation_year" type="number" min="1990" max="2040"></div>
          <div class="form-group"><label for="college_name">College</label><input id="college_name" name="college_name" placeholder="College name"></div>
          <div class="form-group"><label for="target_role">Target role</label><input id="target_role" name="target_role" placeholder="Python Backend Developer"></div>
          <div class="form-group"><label for="career_interests">Career interests</label><input id="career_interests" name="career_interests" placeholder="AI, backend, cloud"></div>
          <div class="form-group"><label for="preferred_locations">Preferred locations</label><input id="preferred_locations" name="preferred_locations" placeholder="Bangalore, Remote"></div>
        </div>
        <button class="btn" type="submit">Save profile</button>
        <p id="profileStatus"></p>
      </form>
    </article>

    <aside>
      <article class="card">
        <h2 class="section-title">Technical skills</h2>
        <div id="skillsEditor"></div>
        <button class="btn secondary" type="button" id="addSkill">Add skill</button>
        <button class="btn" type="button" id="saveSkills" style="width:100%;margin-top:10px">Save skills</button>
        <p id="skillsStatus"></p>
      </article>
      <article class="card danger-zone" style="margin-top:18px">
        <h3>Privacy</h3>
        <p class="muted">Delete your account and associated profile, resumes, applications, and conversations.</p>
        <button class="btn danger" type="button" id="deleteAccount">Delete account</button>
      </article>
    </aside>
  </div>
`);

function toast(message, type = "success") {
  const node = document.createElement("div");
  node.className = `toast ${type}`;
  node.textContent = message;
  document.body.appendChild(node);
  setTimeout(() => node.remove(), 3200);
}

async function loadProfile() {
  try {
    const profile = await api("/profile");
    const form = document.querySelector("#profileForm");
    for (const [key, value] of Object.entries(profile)) {
      if (form.elements[key]) form.elements[key].value = value || "";
    }
  } catch (error) {
    document.querySelector("#profileStatus").textContent = error.message;
  }
}

document.querySelector("#profileForm").addEventListener("submit", async event => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.target));
  data.graduation_year = data.graduation_year ? Number(data.graduation_year) : null;
  try {
    await api("/profile", { method:"PUT", body:JSON.stringify(data) });
    document.querySelector("#profileStatus").textContent = "Profile saved successfully.";
    document.querySelector("#profileStatus").className = "success";
    toast("Profile saved");
  } catch (error) {
    document.querySelector("#profileStatus").textContent = error.message;
    document.querySelector("#profileStatus").className = "error";
  }
});

function skillRow(name = "", proficiency = 3) {
  const row = document.createElement("div");
  row.className = "skill-editor";
  row.style.marginBottom = "10px";
  row.innerHTML = `
    <input class="skill-name" placeholder="Skill name" value="${escapeHtml(name)}">
    <select class="skill-level" aria-label="Skill proficiency">
      ${[1,2,3,4,5].map(level => `<option value="${level}" ${level === Number(proficiency) ? "selected" : ""}>${level}/5</option>`).join("")}
    </select>
    <button class="icon-button remove-skill" type="button" title="Remove skill">&times;</button>`;
  row.querySelector(".remove-skill").onclick = () => row.remove();
  document.querySelector("#skillsEditor").appendChild(row);
}

async function loadSkills() {
  try {
    const skills = await api("/profile/skills");
    if (skills.length) skills.forEach(skill => skillRow(skill.name, skill.proficiency));
    else skillRow();
  } catch (error) {
    skillRow();
  }
}

document.querySelector("#addSkill").onclick = () => skillRow();
document.querySelector("#saveSkills").onclick = async () => {
  const skills = {};
  document.querySelectorAll(".skill-editor").forEach(row => {
    const name = row.querySelector(".skill-name").value.trim();
    if (name) skills[name] = Number(row.querySelector(".skill-level").value);
  });
  try {
    await api("/profile/skills", { method:"PUT", body:JSON.stringify({ skills }) });
    document.querySelector("#skillsStatus").textContent = "Skills updated.";
    document.querySelector("#skillsStatus").className = "success";
    toast("Skills updated");
  } catch (error) {
    document.querySelector("#skillsStatus").textContent = error.message;
    document.querySelector("#skillsStatus").className = "error";
  }
};

document.querySelector("#deleteAccount").onclick = async () => {
  if (!confirm("Delete your CareerIQ account and all associated data?")) return;
  try {
    await api("/auth/account", { method:"DELETE" });
    localStorage.clear();
    location.href = "register.html";
  } catch (error) {
    toast(error.message, "error");
  }
};

loadProfile();
loadSkills();
