// "Worth picking up" (0.43.0): Got it / Not this time on each row, each with
// Undo, and Copy as text for your own shopping list. URLs come from data-*.
(function () {
  var list = document.getElementById("shop-list");
  if (!list) return;

  function csrfToken() {
    var m = document.querySelector('meta[name="csrf-token"]');
    return m ? m.getAttribute("content") : "";
  }
  function post(url) {
    return fetch(url, { method: "POST", headers: { "X-CSRFToken": csrfToken() } })
      .then(function (r) { if (!r.ok) throw new Error("failed"); return r.json(); });
  }
  function remaining() { return list.querySelectorAll(".shop-item"); }
  function syncEmpty() {
    var none = remaining().length === 0;
    document.querySelector(".shop-empty").hidden = !none;
    var tools = document.querySelector(".shop-tools");
    if (tools) tools.hidden = none;
  }

  list.addEventListener("click", function (event) {
    var btn = event.target.closest(".shop-got, .shop-dismiss");
    if (!btn) return;
    var li = btn.closest(".shop-item");
    li.querySelectorAll("button").forEach(function (b) { b.disabled = true; });
    post(btn.dataset.url)
      .then(function (d) {
        var group = li.closest(".shop-group");
        li.remove();
        var left = group.querySelectorAll(".shop-item").length;
        if (left === 0) group.remove();
        else group.querySelector(".stock-group-count").textContent = left;
        syncEmpty();
        if (!window.showToast) return;
        window.showToast({
          message: btn.dataset.done,
          actionLabel: "Undo",
          onAction: function () {
            post(d.undo_url)
              .then(function () { window.location.reload(); })
              .catch(function () { alert("Could not undo — is the server still running?"); });
          },
        });
      })
      .catch(function () {
        li.querySelectorAll("button").forEach(function (b) { b.disabled = false; });
        alert("Could not update that — is the server still running?");
      });
  });

  // Copy as text: one item per line, in page order. The clipboard API only
  // exists on HTTPS (or localhost), so on a plain-http address this falls back
  // to copying from a hidden text box, which browsers still allow.
  var copyBtn = document.getElementById("shop-copy");
  function copied(n) {
    if (window.showToast) window.showToast({ message: "Copied " + n + (n === 1 ? " item" : " items") });
  }
  function fallbackCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    ta.remove();
    return ok;
  }
  if (copyBtn) {
    copyBtn.addEventListener("click", function () {
      var names = Array.prototype.map.call(remaining(), function (li) { return li.dataset.name; });
      var text = names.join("\n");
      if (!names.length) return;
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text)
          .then(function () { copied(names.length); })
          .catch(function () { if (fallbackCopy(text)) copied(names.length); else alert("Couldn't copy the list."); });
      } else if (fallbackCopy(text)) {
        copied(names.length);
      } else {
        alert("Couldn't copy the list.");
      }
    });
  }
})();
