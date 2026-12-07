async function submitAuth(path, form) {
  const error = document.querySelector("#error");
  error.textContent = "";
  const data = Object.fromEntries(new FormData(form));
  try {
    const result = await api(path,{method:"POST",body:JSON.stringify(data)});
    localStorage.setItem("careeriq_token",result.access_token);
    localStorage.setItem("careeriq_role",result.role);
    location.href = "dashboard.html";
  } catch (e) { error.textContent = e.message; }
}
const loginForm=document.querySelector("#loginForm");
if(loginForm) loginForm.addEventListener("submit",e=>{e.preventDefault();submitAuth("/auth/login",loginForm)});
const registerForm=document.querySelector("#registerForm");
if(registerForm) registerForm.addEventListener("submit",e=>{e.preventDefault();submitAuth("/auth/register",registerForm)});
