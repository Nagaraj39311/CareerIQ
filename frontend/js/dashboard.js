requireAuth();
shell("dashboard.html","Student Dashboard","<div id=\"content\"><div class=\"loading\">Loading your career overview...</div></div>");
(async()=>{
 try {
  const d=await api("/dashboard");
  document.querySelector(".topbar h1").textContent = `Welcome, ${d.name}`;
  document.querySelector("#content").innerHTML=`<div class="cards">
   <article class="card metric-card"><h3>Career readiness</h3><div class="value">${d.career_readiness == null ? "Not available" : d.career_readiness + "%"}</div></article>
   <article class="card metric-card"><h3>Resume score</h3><div class="value">${d.resume_score == null ? "Not available" : d.resume_score + "/100"}</div></article>
   <article class="card metric-card"><h3>Recommended jobs</h3><div class="value">${d.recommended_jobs}</div></article>
   <article class="card metric-card"><h3>Applications</h3><div class="value">${d.applications}</div></article></div>
   <div class="card-grid"><article class="card"><h3>Learning roadmap progress</h3><div class="progress"><span style="width:${d.roadmap_progress}%"></span></div><p>${d.roadmap_progress}% complete</p></article><article class="card"><h3>Career skills</h3><div class="value">${d.skills}</div><p>skills in your profile</p></article></div>
   <div class="card-grid"><article class="card"><h3>Recommended actions</h3><ul><li>Complete or refresh your resume</li><li>Explore matching opportunities</li><li>Generate your next learning roadmap</li></ul></article><article class="card"><h3>Recent activity</h3><p>No recent application activity yet.</p></article></div>`;
 } catch(e){document.querySelector("#content").textContent=e.message}
})();
