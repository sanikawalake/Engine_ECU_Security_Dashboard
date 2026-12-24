const $ = (id) => document.getElementById(id);
let latestEvent = null;

document.querySelectorAll(".tab").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach(b => b.classList.toggle("active", b === btn));
    document.querySelectorAll(".tab-content").forEach(s => s.classList.add("hidden"));
    $(btn.dataset.tab).classList.remove("hidden");
  });
});

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}

async function refresh() {
  const response = await fetch("/api/dashboard");
  const data = await response.json();
  $("total").textContent = data.counts.total;
  $("accepted").textContent = data.counts.accepted;
  $("rejected").textContent = data.counts.rejected;
  $("unauthorized").textContent = data.counts.unauthorized;
  $("hmac").textContent = data.counts.hmac_failures;
  $("replay").textContent = data.counts.replay;
  latestEvent = data.latest;

  $("events").innerHTML = data.events.length ? data.events.map(e => `
    <tr>
      <td>${esc(e.timestamp)}</td><td>${esc(e.ecu_id)}</td>
      <td>${esc(e.event_type.replaceAll("_"," "))}</td>
      <td class="decision ${e.status === "ACCEPTED" ? "accepted" : "rejected"}">${esc(e.status)}</td>
      <td>${esc(e.reason)}</td>
    </tr>`).join("") : '<tr><td colspan="5">No events yet. Run a demo below.</td></tr>';

  if (latestEvent) {
    const bad = latestEvent.status === "REJECTED";
    $("owner-title").textContent = bad ? "Vehicle security warning" : "Engine ECU message verified";
    $("owner-message").textContent = bad
      ? "A suspicious Engine ECU communication message was rejected. Contact an authorised service centre if this warning continues."
      : "The latest Engine ECU message passed the security checks.";
    $("owner-title").style.color = bad ? "#c73535" : "#12845d";
    $("owner-icon");
  }
}

document.querySelectorAll(".scenario").forEach(btn => {
  btn.addEventListener("click", async () => {
    btn.disabled = true;
    try {
      const response = await fetch(`/api/demo/${btn.dataset.scenario}`, {method:"POST"});
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Request failed");
      const box = $("result");
      box.className = `result ${data.status.toLowerCase()}`;
      box.classList.remove("hidden");
      box.innerHTML = `<strong>${esc(data.status)} — ${esc(data.event_type.replaceAll("_"," "))}</strong><br>${esc(data.reason)}<br><small>ECU: ${esc(data.message.ecu_id)} | Sequence: ${esc(data.message.sequence_number)}</small>`;
      await refresh();
    } catch (err) {
      alert(err.message);
    } finally {
      btn.disabled = false;
    }
  });
});

$("reset").addEventListener("click", async () => {
  await fetch("/api/reset", {method:"POST"});
  $("result").classList.add("hidden");
  $("owner-title").textContent = "No security event yet";
  $("owner-message").textContent = "Run a demo scenario to see the vehicle owner's notification.";
  await refresh();
});

refresh();
setInterval(refresh, 3000);
