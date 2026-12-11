/* BuildBridge – Client-side interactivity helpers */

document.addEventListener("DOMContentLoaded", () => {
  // Render Lucide icons if loaded
  if (window.lucide) {
    window.lucide.createIcons();
  }

  // Mobile sidebar toggle
  const sidebar = document.getElementById("bbSidebar");
  const sidebarToggle = document.getElementById("bbSidebarToggle");
  const sidebarClose = document.getElementById("bbSidebarClose");
  if (sidebar && sidebarToggle) {
    sidebarToggle.addEventListener("click", () => {
      sidebar.classList.toggle("show");
    });
  }
  if (sidebar && sidebarClose) {
    sidebarClose.addEventListener("click", () => {
      sidebar.classList.remove("show");
    });
  }

  // AJAX Compare Tray Toggle buttons
  document.querySelectorAll(".js-compare-toggle").forEach((btn) => {
    btn.addEventListener("click", async (e) => {
      e.preventDefault();
      const url = btn.dataset.url;
      if (!url) return;

      try {
        const resp = await fetch(url, {
          method: "POST",
          headers: { "X-Requested-With": "XMLHttpRequest" },
        });
        const data = await resp.json();
        if (!resp.ok || !data.ok) {
          alert(data.message || "Unable to update comparison tray.");
          return;
        }
        const isAdded = data.action === "added";
        btn.classList.toggle("btn-teal", isAdded);
        btn.classList.toggle("btn-outline-secondary", !isAdded);
        const label = btn.querySelector(".js-compare-label");
        if (label) {
          label.textContent = isAdded ? "In Compare" : "Compare";
        }
        document.querySelectorAll(".js-compare-count").forEach((el) => {
          el.textContent = data.count;
        });
      } catch (err) {
        // Fallback to standard form submit / navigation if needed
        window.location.href = "/compare";
      }
    });
  });

  // Populate Send Request Modal dynamically
  const requestModal = document.getElementById("sendRequestModal");
  if (requestModal) {
    requestModal.addEventListener("show.bs.modal", (event) => {
      const trigger = event.relatedTarget;
      if (!trigger) return;

      const resId = trigger.getAttribute("data-resource-id");
      const resTitle = trigger.getAttribute("data-resource-title");
      const resProvider = trigger.getAttribute("data-resource-provider");
      const resPrice = trigger.getAttribute("data-resource-price");
      const reqId = trigger.getAttribute("data-requirement-id") || "";

      const idInput = requestModal.querySelector("#modalResourceId");
      const titleEl = requestModal.querySelector("#modalResourceTitle");
      const providerEl = requestModal.querySelector("#modalResourceProvider");
      const priceInput = requestModal.querySelector("#modalQuotedPrice");
      const reqSelect = requestModal.querySelector("#modalRequirementSelect");

      if (idInput) idInput.value = resId || "";
      if (titleEl) titleEl.textContent = resTitle || "Resource";
      if (providerEl) providerEl.textContent = resProvider || "";
      if (priceInput) priceInput.value = resPrice || "";
      if (reqSelect && reqId) {
        reqSelect.value = reqId;
      }
    });
  }
});
