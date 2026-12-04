"use strict";

async function askQuestion(question, userId = "default") {
  const form = new FormData();
  form.append("question", question);
  form.append("user_id", userId);

  const res = await fetch("/ask", { method: "POST", body: form });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = await res.json();
  return data.response;
}

async function uploadDocument(file, userId = "default") {
  const form = new FormData();
  form.append("file", file);
  form.append("user_id", userId);

  const res = await fetch("/upload", { method: "POST", body: form });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}
