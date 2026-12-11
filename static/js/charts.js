// Chart.js helper initializers for Budget Tracker and Admin Dashboard
function renderBudgetOverviewChart(canvasId, estimated, committed, actual) {
  const ctx = document.getElementById(canvasId);
  if (!ctx || typeof Chart === "undefined") return;

  new Chart(ctx, {
    type: "bar",
    data: {
      labels: ["Estimated Budget", "Committed Orders", "Actual Expenses"],
      datasets: [
        {
          label: "Amount ($)",
          data: [estimated, committed, actual],
          backgroundColor: ["#0F2942", "#0D9488", actual > estimated ? "#E11D48" : "#38BDF8"],
          borderRadius: 8,
          barThickness: 42,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
      },
      scales: {
        y: {
          beginAtZero: true,
          grid: { color: "#F1F5F9" },
          ticks: {
            callback: (val) => "$" + Number(val).toLocaleString(),
          },
        },
        x: { grid: { display: false } },
      },
    },
  });
}

function renderCategoryDonutChart(canvasId, categoryMap) {
  const ctx = document.getElementById(canvasId);
  if (!ctx || typeof Chart === "undefined") return;

  const labels = Object.keys(categoryMap);
  const values = Object.values(categoryMap);
  if (labels.length === 0) return;

  const palette = [
    "#0F2942", "#0D9488", "#0284C7", "#F59E0B",
    "#6366F1", "#10B981", "#EC4899", "#8B5CF6",
  ];

  new Chart(ctx, {
    type: "doughnut",
    data: {
      labels,
      datasets: [
        {
          data: values,
          backgroundColor: labels.map((_, i) => palette[i % palette.length]),
          borderWidth: 2,
          borderColor: "#FFFFFF",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "65%",
      plugins: {
        legend: {
          position: "bottom",
          labels: { boxWidth: 12, padding: 14 },
        },
      },
    },
  });
}
