// BuildBridge Frontend Interactive Helpers
document.addEventListener("DOMContentLoaded", () => {
  if (window.lucide) {
    lucide.createIcons();
  }

  // Mobile Sidebar Toggle
  const sidebar = document.getElementById("bbSidebar");
  const backdrop = document.getElementById("bbSidebarBackdrop");
  const toggleBtn = document.getElementById("bbSidebarToggle");

  function closeSidebar() {
    if (sidebar) sidebar.classList.remove("open");
    if (backdrop) backdrop.classList.remove("open");
  }

  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener("click", () => {
      sidebar.classList.toggle("open");
      if (backdrop) backdrop.classList.toggle("open");
    });
  }
  if (backdrop) {
    backdrop.addEventListener("click", closeSidebar);
  }

  // Marketplace Compare Tray Management
  initCompareTray();
});

function getCompareIds() {
  try {
    const raw = localStorage.getItem("bb_compare_ids");
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

function saveCompareIds(ids) {
  localStorage.setItem("bb_compare_ids", JSON.stringify(ids));
}

function initCompareTray() {
  const checkboxes = document.querySelectorAll(".bb-compare-check");
  const tray = document.getElementById("bbCompareTray");
  const countEl = document.getElementById("bbCompareCount");
  const goBtn = document.getElementById("bbCompareGoBtn");
  const clearBtn = document.getElementById("bbCompareClearBtn");

  if (!tray && checkboxes.length === 0) return;

  let selected = getCompareIds().map(Number);

  function syncUI() {
    checkboxes.forEach((cb) => {
      const id = Number(cb.value);
      cb.checked = selected.includes(id);
    });
    if (tray) {
      if (selected.length > 0) {
        tray.classList.add("visible");
        if (countEl) countEl.textContent = selected.length;
        if (goBtn) goBtn.href = `/compare?ids=${selected.join(",")}`;
      } else {
        tray.classList.remove("visible");
      }
    }
  }

  checkboxes.forEach((cb) => {
    cb.addEventListener("change", () => {
      const id = Number(cb.value);
      if (cb.checked) {
        if (!selected.includes(id)) {
          if (selected.length >= 4) {
            cb.checked = false;
            alert("You can compare up to 4 providers side-by-side at once.");
            return;
          }
          selected.push(id);
        }
      } else {
        selected = selected.filter((x) => x !== id);
      }
      saveCompareIds(selected);
      syncUI();
    });
  });

  if (clearBtn) {
    clearBtn.addEventListener("click", () => {
      selected = [];
      saveCompareIds(selected);
      syncUI();
    });
  }

  syncUI();
}
