(() => {
  const v = document.querySelector("#pickcase"),
    kind = document.querySelector("#kind");
  const params = new URLSearchParams(location.search);
  if (/^(?:[1-9]|1[0-2])$/.test(params.get("case") || "")) v.value = params.get("case");
  if (["student", "key", "both"].includes(params.get("edition")))
    kind.value = params.get("edition");
  function refresh() {
    const j = Number(v.value);
    document.querySelectorAll(".sheetpage").forEach((page) => {
      const allowed = kind.value === "both" || page.classList.contains(kind.value + "-page");
      page.hidden = !(allowed && (!j || Number(page.dataset.sheet) === Math.ceil(j / 2)));
      page
        .querySelectorAll(".exercise")
        .forEach((card) => (card.hidden = !!j && Number(card.dataset.pair) !== j));
      page.classList.toggle("solo", !!j);
    });
    if (location.protocol !== "file:") {
      const loc = new URL(location.href);
      loc.search = "";
      loc.hash = "";
      if (j) loc.searchParams.set("case", String(j));
      if (kind.value !== "student") loc.searchParams.set("edition", kind.value);
      history.replaceState(null, "", loc);
    }
  }
  v.addEventListener("change", refresh);
  kind.addEventListener("change", refresh);
  document.getElementById("printkit").addEventListener("click", () => window.print());
  refresh();
  document.body.classList.add("activekit");
})();
