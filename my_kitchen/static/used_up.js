// "Used anything up?" on the recipe page (Phase 32). Opens the stock sheet in
// "out" mode with this recipe's in-stock ingredients, none picked, and (0.43.0)
// its staples in a row of their own. Marking them removes them from the lists
// here (no reload); Undo puts them back. A staple marked used up only goes on
// "Worth picking up" — the server keeps it a staple.
(function () {
  var btn = document.getElementById("used-up-open");
  var data = document.getElementById("used-up-items");
  var stapleData = document.getElementById("used-up-staples");
  if (!btn || !data || !window.mkStockSheet) return;
  var items = [], staples = [];
  try { items = JSON.parse(data.textContent); } catch (e) { return; }
  try { staples = stapleData ? JSON.parse(stapleData.textContent) : []; } catch (e) { staples = []; }

  function sync() { btn.closest(".used-up").hidden = items.length === 0 && staples.length === 0; }
  function isChanged(changed) { return function (i) { return changed.indexOf(i.id) !== -1; }; }
  function notChanged(changed) { return function (i) { return changed.indexOf(i.id) === -1; }; }

  btn.addEventListener("click", function () {
    window.mkStockSheet.open({
      mode: "out",
      title: "Used anything up?",
      note: items.length ? "Tap anything that's run out." : "",
      items: items,
      staples: staples,
      onDone: function (changed) {
        if (!changed.length) return;
        var goneItems = items.filter(isChanged(changed));
        var goneStaples = staples.filter(isChanged(changed));
        items = items.filter(notChanged(changed));
        staples = staples.filter(notChanged(changed));
        sync();
        if (!window.showToast) return;
        window.showToast({
          message: "Marked " + changed.length + " as used up",
          actionLabel: "Undo",
          onAction: function () {
            window.mkStockUndo(changed, false)
              .then(function () {
                items = items.concat(goneItems);
                staples = staples.concat(goneStaples);
                sync();
              })
              .catch(function () { alert("Could not undo — is the server still running?"); });
          },
        });
      },
    });
  });
})();
