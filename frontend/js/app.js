// Single-page app: hash routing, role-based navigation, all views.
const $ = (sel, el = document) => el.querySelector(sel);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmtDate = (d) => (d ? new Date(d).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" }) : "—");

let me = null;
const modal = $("#modal");
const confirmModal = $("#confirmModal");

function confirmAction(title, message, confirmText = "Confirm", danger = false) {
  return new Promise((resolve) => {
    confirmModal.innerHTML = `
      <div class="confirm-icon${danger ? " danger" : ""}" aria-hidden="true">${danger ? "!" : "?"}</div>
      <h3 id="confirmTitle">${esc(title)}</h3>
      <p class="confirm-message">${esc(message)}</p>
      <div class="form-actions">
        <button type="button" class="btn ghost" id="confirmCancel">Cancel</button>
        <button type="button" class="btn${danger ? " danger" : ""}" id="confirmAccept">${esc(confirmText)}</button>
      </div>`;
    let settled = false;
    const finish = (confirmed) => {
      if (settled) return;
      settled = true;
      confirmModal.close();
      resolve(confirmed);
    };
    $("#confirmCancel", confirmModal).onclick = () => finish(false);
    $("#confirmAccept", confirmModal).onclick = () => finish(true);
    confirmModal.onclose = () => finish(false);
    confirmModal.showModal();
  });
}

async function runWithBusy(button, action) {
  if (!button || button.disabled) return;
  button.disabled = true;
  try {
    await action();
  } finally {
    button.disabled = false;
  }
}

function toast(msg) {
  const t = $("#toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => t.classList.remove("show"), 2600);
}

async function guarded(fn) {
  try { await fn(); } catch (e) {
    if (e.status === 401) { me = null; render(); } else toast(e.message);
  }
}

/* ---------- routes ---------- */
const ROUTES = {
  books:     { label: "Catalogue",    view: booksView },
  loans:     { label: "My record",    view: myLoansView },
  dashboard: { label: "Dashboard",    view: dashboardView, admin: true },
  allloans:  { label: "Borrow records", view: allLoansView, admin: true },
  users:     { label: "Members",      view: usersView,     admin: true },
};

function currentRoute() {
  const key = location.hash.replace("#/", "") || (me.role === "admin" ? "dashboard" : "books");
  const route = ROUTES[key];
  return route && (!route.admin || me.role === "admin") ? [key, route] : ["books", ROUTES.books];
}

async function boot() {
  try { me = (await api("GET", "/auth/me")).user; } catch (_) { me = null; }
  render();
}
window.addEventListener("hashchange", () => me && render());

function render() {
  if (!me) return authView();
  const [key, route] = currentRoute();
  const links = Object.entries(ROUTES)
    .filter(([, r]) => !r.admin || me.role === "admin")
    .map(([k, r]) => `<a href="#/${k}" class="${k === key ? "on" : ""}">${r.label}</a>`).join("");
  $("#app").innerHTML = `
    <div class="shell">
      <aside class="side">
        <div class="brand">Library Management System</div>
        <nav>${links}</nav>
        <div class="who">${esc(me.name)}<small>${me.role === "admin" ? "Administrator" : "Member"}</small>
          <button class="link" id="logout" style="color:#9fd3e6;margin-top:.4rem">Log out</button></div>
      </aside>
      <main id="view"></main>
    </div>`;
  $("#logout").onclick = async (e) => {
    const logoutButton = e.currentTarget;
    if (!await confirmAction("Log out?", "End your current library session?", "Log out", true)) return;
    await runWithBusy(logoutButton, async () => {
      await api("POST", "/auth/logout");
      me = null;
      location.hash = "";
      render();
    });
  };
  guarded(() => route.view($("#view")));
}

/* ---------- auth ---------- */
function authView(mode = "login") {
  const reg = mode === "register";
  $("#app").innerHTML = `
    <div class="auth"><form class="auth-card" id="authForm">
      <h1>${reg ? "Create your account" : "Library sign in"}</h1>
      <p class="sub">${reg ? "Join to browse and borrow books." : "Browse the catalogue and manage your loans."}</p>
      ${reg ? `<label for="name">Full name</label><input id="name" required>` : ""}
      <label for="email">Email</label><input id="email" type="email" required>
      <label for="password">Password</label><input id="password" type="password" minlength="6" required>
      <div class="err" id="authErr"></div>
      <button class="btn" style="width:100%;margin-top:.5rem">${reg ? "Create account" : "Sign in"}</button>
      <p class="hint">${reg ? "Already registered?" : "New here?"}
        <button type="button" class="link" id="switch">${reg ? "Sign in" : "Create an account"}</button></p>
    </form></div>`;
  $("#switch").onclick = () => authView(reg ? "login" : "register");
  $("#authForm").onsubmit = async (e) => {
    e.preventDefault();
    const email = $("#email").value.trim();
    const password = $("#password").value;
    const name = reg ? $("#name").value.trim() : "";
    if (reg && name.length < 1) {
      $("#authErr").textContent = "Name is required.";
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      $("#authErr").textContent = "Enter a valid email address.";
      return;
    }
    if (password.length < 6) {
      $("#authErr").textContent = "Password must be at least 6 characters.";
      return;
    }
    const body = { email, password };
    if (reg) body.name = name;
    await runWithBusy(e.submitter, async () => {
      try {
        me = (await api("POST", reg ? "/auth/register" : "/auth/login", body)).user;
        location.hash = me.role === "admin" ? "#/dashboard" : "#/books";
        render();
      } catch (err) { $("#authErr").textContent = err.message; }
    });
  };
}

/* ---------- catalogue ---------- */
async function booksView(el) {
  const isAdmin = me.role === "admin";
  el.innerHTML = `
    <div class="head"><h2>Catalogue</h2>${isAdmin ? `<button class="btn" id="addBook">Add book</button>` : ""}</div>
    <div class="toolbar"><input id="q" placeholder="Search title, author or ISBN"><select id="cat"><option value="">All categories</option></select></div>
    <div class="table-wrap" id="list"></div>`;
  if (isAdmin) $("#addBook").onclick = () => bookForm(null, () => booksView(el));
  const { categories } = await api("GET", "/books/categories");
  $("#cat").innerHTML += categories.map((c) => `<option>${esc(c)}</option>`).join("");

  let books = [];
  const load = async () => {
    const params = new URLSearchParams({ search: $("#q").value, category: $("#cat").value });
    books = (await api("GET", `/books?${params}`)).books;
    $("#list").innerHTML = books.length ? `<table>
      <thead><tr><th>Book</th><th>Category</th><th>Availability</th><th></th></tr></thead><tbody>
      ${books.map((b) => `<tr>
        <td><div class="title">${esc(b.title)}</div><div class="by">${esc(b.author)}${b.isbn ? " · ISBN " + esc(b.isbn) : ""}</div></td>
        <td>${esc(b.category)}</td>
        <td><span class="pill ${b.available_copies ? "ok" : "bad"}">${b.available_copies} of ${b.total_copies} available</span></td>
        <td class="actions">
          <button class="btn sm" data-borrow="${b.id}" ${b.available_copies ? "" : "disabled"}>Borrow</button>
          ${isAdmin ? `<button class="btn sm ghost" data-edit="${b.id}">Edit</button>
                       <button class="btn sm ghost" data-del="${b.id}">Delete</button>` : ""}
        </td></tr>`).join("")}</tbody></table>`
      : `<div class="empty">No books match your search. Try a different title or category.</div>`;
  };
  await load();

  let timer;
  $("#q").oninput = () => { clearTimeout(timer); timer = setTimeout(() => guarded(load), 250); };
  $("#cat").onchange = () => guarded(load);

  $("#list").onclick = (e) => guarded(async () => {
    const t = e.target.closest("button"); if (!t) return;
    if (t.dataset.borrow) {
      const confirmed = await confirmAction("Borrow this book?", "Confirm that you want to borrow this title.", "Borrow");
      if (!confirmed) return;
      await runWithBusy(t, async () => {
        const { loan } = await api("POST", "/loans", { book_id: +t.dataset.borrow });
        toast(`Borrowed. Return by ${fmtDate(loan.due_date)}.`);
        await load();
      });
    } else if (t.dataset.edit) {
      bookForm(books.find((b) => b.id === +t.dataset.edit), () => booksView(el));
    } else if (t.dataset.del) {
      const confirmed = await confirmAction(
        "Delete this book?",
        "This removes the book from the catalogue.",
        "Delete",
        true,
      );
      if (!confirmed) return;
      await runWithBusy(t, async () => {
        await api("DELETE", `/books/${t.dataset.del}`);
        toast("Book deleted.");
        booksView(el);
      });
    }
  });
}

function bookForm(book, done) {
  modal.innerHTML = `<form id="bookForm"><h3>${book ? "Edit book" : "Add book"}</h3>
    <label for="f_title">Title</label><input id="f_title" required value="${esc(book?.title)}">
    <label for="f_author">Author</label><input id="f_author" required value="${esc(book?.author)}">
    <div class="row2"><div><label for="f_cat">Category</label><input id="f_cat" value="${esc(book?.category || "General")}"></div>
    <div><label for="f_copies">Copies</label><input id="f_copies" type="number" min="0" value="${book?.total_copies ?? 1}"></div></div>
    <label for="f_isbn">ISBN (optional)</label><input id="f_isbn" value="${esc(book?.isbn)}">
    <div class="err" id="formErr"></div>
    <div class="form-actions"><button type="button" class="btn ghost" id="cancel">Cancel</button><button class="btn">Save book</button></div></form>`;
  modal.showModal();
  $("#cancel").onclick = () => modal.close();
  $("#bookForm").onsubmit = async (e) => {
    e.preventDefault();
    const title = $("#f_title").value.trim();
    const author = $("#f_author").value.trim();
    const copies = Number($("#f_copies").value);
    if (!title || !author) {
      $("#formErr").textContent = "Title and author are required.";
      return;
    }
    if (!Number.isInteger(copies) || copies < 1) {
      $("#formErr").textContent = "Copies must be a positive whole number.";
      return;
    }
    const body = { title, author, category: $("#f_cat").value.trim(), total_copies: copies, isbn: $("#f_isbn").value.trim() };
    await runWithBusy(e.submitter, async () => {
      try {
        await (book ? api("PUT", `/books/${book.id}`, body) : api("POST", "/books", body));
        modal.close(); toast(book ? "Book updated." : "Book added."); done();
      } catch (err) { $("#formErr").textContent = err.message; }
    });
  };
}

/* ---------- loans ---------- */
const statusPill = (l) => `<span class="pill ${{ active: "", overdue: "bad", returned: "ok" }[l.status]}">${l.status}</span>`;
const fineCell = (l) => (l.fine ? `<span class="pill warn">${l.fine} fine</span>` : "—");

async function myLoansView(el) {
  const { loans } = await api("GET", "/loans/mine");
  el.innerHTML = `<div class="head"><h2>My record</h2></div><div class="table-wrap">${loans.length ? `<table>
    <thead><tr><th>Book</th><th>Borrowed</th><th>Due</th><th>Status</th><th>Fine</th><th></th></tr></thead><tbody>
    ${loans.map((l) => `<tr><td><div class="title">${esc(l.book.title)}</div><div class="by">${esc(l.book.author)}</div></td>
      <td>${fmtDate(l.borrowed_at)}</td><td>${fmtDate(l.due_date)}</td><td>${statusPill(l)}</td><td>${fineCell(l)}</td>
      <td class="actions">${l.returned_at ? `Returned ${fmtDate(l.returned_at)}` : `<button class="btn sm" data-ret="${l.id}">Return</button>`}</td></tr>`).join("")}
    </tbody></table>` : `<div class="empty">You haven't borrowed anything yet. Find a book in the catalogue.</div>`}</div>`;
  el.onclick = (e) => guarded(async () => {
    const button = e.target.closest("button");
    const id = button?.dataset?.ret; if (!id) return;
    const confirmed = await confirmAction("Return this book?", "Confirm that this borrowed book is being returned.", "Return");
    if (!confirmed) return;
    await runWithBusy(button, async () => {
      await api("POST", `/loans/${id}/return`);
      toast("Book returned.");
      myLoansView(el);
    });
  });
}

async function allLoansView(el) {
  el.innerHTML = `<div class="head"><h2>Borrow records</h2></div>
    <div class="toolbar"><select id="status"><option value="">All</option><option value="active">Active</option>
    <option value="overdue">Overdue</option><option value="returned">Returned</option></select></div><div class="table-wrap" id="list"></div>`;
  const load = async () => {
    const { loans } = await api("GET", `/loans?status=${$("#status").value}`);
    $("#list").innerHTML = loans.length ? `<table><thead><tr><th>Book</th><th>Member</th><th>Due</th><th>Status</th><th>Fine</th><th></th></tr></thead><tbody>
      ${loans.map((l) => `<tr><td class="title">${esc(l.book.title)}</td><td>${esc(l.user.name)}<div class="by">${esc(l.user.email)}</div></td>
      <td>${fmtDate(l.due_date)}</td><td>${statusPill(l)}</td><td>${fineCell(l)}</td>
      <td class="actions">${l.returned_at ? "" : `<button class="btn sm" data-ret="${l.id}">Mark returned</button>`}</td></tr>`).join("")}</tbody></table>`
      : `<div class="empty">No loans in this view.</div>`;
  };
  await load();
  $("#status").onchange = () => guarded(load);
  $("#list").onclick = (e) => guarded(async () => {
    const button = e.target.closest("button");
    const id = button?.dataset?.ret; if (!id) return;
    const confirmed = await confirmAction("Mark as returned?", "Confirm that this loan has been returned.", "Mark returned");
    if (!confirmed) return;
    await runWithBusy(button, async () => {
      await api("POST", `/loans/${id}/return`);
      toast("Marked as returned.");
      load();
    });
  });
}

/* ---------- admin ---------- */
async function dashboardView(el) {
  let res = await api("GET", "/stats");
  while (res && typeof res === "object" && !Array.isArray(res)) {
    const nested = res.data ?? res.stats;
    if (!nested || typeof nested !== "object" || Array.isArray(nested)) break;
    res = nested;
  }
  const titles = res.titles ?? res.total_titles ?? 0;
  const copies = res.total_books ?? res.total_copies ?? 0;
  const available = res.available_books ?? res.copies_on_shelf ?? 0;
  const members = res.total_users ?? res.active_users ?? res.total_members ?? 0;
  const activeLoans = res.active_loans ?? res.books_on_loan ?? 0;
  const overdue = res.overdue_loans ?? res.overdue ?? 0;
  const finesAccruing = res.fines_accruing ?? res.finesAccruing ?? 0;
  const finesRecorded = res.fines_recorded ?? res.finesRecorded ?? 0;
  const card = (n, label, cls = "") => `<div class="stat ${cls}"><b>${n}</b><span>${label}</span></div>`;
  el.innerHTML = `<div class="head"><h2>Dashboard</h2></div><div class="stats">
    ${card(titles, "Titles")}${card(copies, "Total copies")}${card(available, "Copies on shelf")}${card(members, "Members")}
    ${card(activeLoans, "Books on loan")}${card(overdue, "Overdue", overdue ? "alert" : "")}
    ${card(finesAccruing, "Fines accruing")}${card(finesRecorded, "Fines recorded")}</div>`;
}

async function usersView(el) {
  const { users } = await api("GET", "/users");
  el.innerHTML = `<div class="head"><h2>Members</h2><button class="btn" id="addUser">Add user</button></div>
    <div class="table-wrap"><table><thead><tr><th>Name</th><th>Role</th><th>Joined</th><th>Status</th><th></th></tr></thead><tbody>
    ${users.map((u) => `<tr><td><div class="title">${esc(u.name)}</div><div class="by">${esc(u.email)}</div></td>
      <td>${u.role === "admin" ? "Administrator" : "Member"}</td><td>${fmtDate(u.created_at)}</td>
      <td><span class="pill ${u.is_active ? "ok" : "bad"}">${u.is_active ? "Active" : "Deactivated"}</span></td>
      <td class="actions">${u.id === me.id ? "You" : `
        <button class="btn sm ghost" data-role="${u.id}" data-to="${u.role === "admin" ? "member" : "admin"}">Make ${u.role === "admin" ? "member" : "admin"}</button>
        <button class="btn sm ghost" data-active="${u.id}" data-to="${u.is_active ? 0 : 1}">${u.is_active ? "Deactivate" : "Reactivate"}</button>`}</td></tr>`).join("")}
    </tbody></table></div>`;
  $("#addUser").onclick = () => userForm(() => usersView(el));
  el.onclick = (e) => guarded(async () => {
    const d = e.target.dataset; if (!d.role && !d.active) return;
    const isRoleChange = Boolean(d.role);
    const title = isRoleChange ? "Change member role?" : d.to === "0" ? "Deactivate account?" : "Reactivate account?";
    const message = isRoleChange
      ? `Change this member's role to ${d.to}?`
      : d.to === "0" ? "This account will no longer be able to sign in." : "This account will be able to sign in again.";
    const confirmed = await confirmAction(title, message, isRoleChange ? "Change role" : d.to === "0" ? "Deactivate" : "Reactivate", d.to === "0");
    if (!confirmed) return;
    const button = e.target.closest("button");
    await runWithBusy(button, async () => {
      await api("PATCH", `/users/${d.role || d.active}`, d.role ? { role: d.to } : { is_active: d.to === "1" });
      toast("User updated.");
      usersView(el);
    });
  });
}

function userForm(done) {
  modal.innerHTML = `<form id="userForm"><h3>Add user</h3>
    <label for="u_name">Full name</label><input id="u_name" required>
    <label for="u_email">Email</label><input id="u_email" type="email" required>
    <div class="row2"><div><label for="u_pass">Password</label><input id="u_pass" type="password" minlength="6" required></div>
    <div><label for="u_role">Role</label><select id="u_role"><option value="member">Member</option><option value="admin">Administrator</option></select></div></div>
    <div class="err" id="formErr"></div>
    <div class="form-actions"><button type="button" class="btn ghost" id="cancel">Cancel</button><button class="btn">Create user</button></div></form>`;
  modal.showModal();
  $("#cancel").onclick = () => modal.close();
  $("#userForm").onsubmit = async (e) => {
    e.preventDefault();
    const name = $("#u_name").value.trim();
    const email = $("#u_email").value.trim();
    const password = $("#u_pass").value;
    if (!name) {
      $("#formErr").textContent = "Name is required.";
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      $("#formErr").textContent = "Enter a valid email address.";
      return;
    }
    if (password.length < 6) {
      $("#formErr").textContent = "Password must be at least 6 characters.";
      return;
    }
    await runWithBusy(e.submitter, async () => {
      try {
        await api("POST", "/users", { name, email, password, role: $("#u_role").value });
        modal.close(); toast("User created."); done();
      } catch (err) { $("#formErr").textContent = err.message; }
    });
  };
}

boot();
