requireAuth();
shell("interview.html", "Interview Studio", `
  <article class="card">
    <div class="page-grid">
      <div class="form-group"><label for="type">Interview type</label><select id="type">
        <option value="technical">Technical</option><option value="hr">HR</option>
        <option value="python">Python</option><option value="java">Java</option>
        <option value="sql">SQL</option><option value="dsa">Data structures and algorithms</option>
      </select></div>
      <div class="form-group"><label for="difficulty">Difficulty</label><select id="difficulty">
        <option value="easy">Easy</option><option value="medium" selected>Medium</option><option value="hard">Hard</option>
      </select></div>
      <div class="form-group"><label for="role">Target role</label><input id="role" value="Python Backend Developer"></div>
    </div>
    <button class="btn" id="start">Start interview</button>
  </article>
  <div id="session" aria-live="polite"></div>
`);

let interviewId = null;

document.querySelector("#start").onclick = async () => {
  const startButton = document.querySelector("#start");
  startButton.disabled = true;
  startButton.textContent = "Preparing questions...";
  try {
    const result = await api("/interview/start", {
      method: "POST",
      body: JSON.stringify({
        interview_type: document.querySelector("#type").value,
        difficulty: document.querySelector("#difficulty").value,
        target_role: document.querySelector("#role").value,
      }),
    });
    interviewId = result.id;
    document.querySelector("#session").innerHTML = `
      <div class="card" style="margin-top:18px">
        ${result.generation_notice ? `<p class="muted">${escapeHtml(result.generation_notice)}</p>` : ""}
        ${result.questions.map((question, index) => `
          <div class="form-group">
            <label for="answer-${index}">Question ${index + 1}: ${escapeHtml(question)}</label>
            <textarea id="answer-${index}" class="answer" data-question="${escapeHtml(question)}" placeholder="Write your answer..."></textarea>
            <button class="btn secondary submit-answer" type="button">Evaluate answer</button>
            <div class="feedback" aria-live="polite"></div>
          </div>`).join("")}
        <button class="btn" type="button" id="finish">Finish interview</button>
      </div>`;
    bindInterview();
  } catch (error) {
    document.querySelector("#session").innerHTML = `<p class="error">${escapeHtml(error.message)}</p>`;
  } finally {
    startButton.disabled = false;
    startButton.textContent = "Start interview";
  }
};

function bindInterview() {
  document.querySelectorAll(".submit-answer").forEach(button => {
    button.onclick = async () => {
      const group = button.closest(".form-group");
      const textarea = group.querySelector("textarea");
      const feedback = group.querySelector(".feedback");
      button.disabled = true;
      try {
        const result = await api("/interview/answer", {
          method: "POST",
          body: JSON.stringify({
            interview_id: interviewId,
            question: textarea.dataset.question,
            answer: textarea.value,
          }),
        });
        feedback.innerHTML = `
          <p><strong>Score:</strong> ${escapeHtml(result.score)}/100 · ${escapeHtml(result.evaluation_method)}</p>
          <p>${escapeHtml(result.feedback)}</p>
          <p><strong>Suggested structure:</strong> ${escapeHtml(result.improved_answer)}</p>
          ${result.evaluation_notice ? `<p class="muted">${escapeHtml(result.evaluation_notice)}</p>` : ""}`;
      } catch (error) {
        feedback.innerHTML = `<p class="error">${escapeHtml(error.message)}</p>`;
      } finally {
        button.disabled = false;
      }
    };
  });

  document.querySelector("#finish").onclick = async () => {
    const button = document.querySelector("#finish");
    button.disabled = true;
    try {
      const report = await api("/interview/finish", {
        method: "POST",
        body: JSON.stringify({ interview_id: interviewId }),
      });
      document.querySelector("#session").innerHTML = `
        <article class="card" style="margin-top:18px">
          <h2>Final performance report</h2>
          <div class="cards">
            <article class="card"><h3>Average answer score</h3><div class="value">${escapeHtml(report.total_score)}%</div></article>
            <article class="card"><h3>Answers evaluated</h3><div class="value">${escapeHtml(report.answers_evaluated)}</div></article>
            <article class="card"><h3>Evaluation</h3><div class="value">${escapeHtml(report.evaluation_method)}</div></article>
          </div>
          <h3>Performance: ${escapeHtml(report.performance)}</h3>
          <h3>Areas to improve</h3>
          <ul>${report.areas_for_improvement.map(item => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
          <h3>Recommended topics</h3>
          <ul>${report.recommended_topics.map(item => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
        </article>`;
    } catch (error) {
      document.querySelector("#session").insertAdjacentHTML("beforeend", `<p class="error">${escapeHtml(error.message)}</p>`);
      button.disabled = false;
    }
  };
}
