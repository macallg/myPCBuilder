const input = document.getElementById("searchBox");
const categorySelect = document.getElementById("categorySelect");
const table = document.getElementById("resultsTable");
const tbody = document.getElementById("resultsBody");
const headerRow = table.querySelector("thead tr");
const noResults = document.getElementById("noResults");
const buildContainer = document.getElementById("buildContainer");
const buildList = document.getElementById("buildList");
const totalPriceElement = document.getElementById("totalPrice");
const spinner = document.getElementById("loadingSpinner");
const clearBuildBtn = document.getElementById("clearBuildBtn");

let buildParts = [];
let debounceTimeout;

async function performSearch() {
  const query = input.value.trim();
  const category = categorySelect.value;

  if (query === "") {
    spinner.style.display = "none";
    table.style.display = "none";
    noResults.style.display = "none";
    tbody.innerHTML = "";
    return;
  }

  spinner.style.display = "block";
  try {
    const res = await fetch(`/search?q=${encodeURIComponent(query)}&category=${encodeURIComponent(category)}`);
    if (!res.ok) throw new Error("Search request failed");
    let data = await res.json();

    spinner.style.display = "none";
    tbody.innerHTML = "";

    if (data.length === 0) {
      table.style.display = "none";
      noResults.style.display = "block";
      return;
    }

    // 🔥 Fix for tuple/numeric-key responses
    data = data.map(row => {
      if (Array.isArray(row)) return row; // if already array, skip
      const firstKey = Object.keys(row)[0];
      if (!isNaN(firstKey)) {
        console.warn("[WARN] Detected numeric keys in data; converting to fallback fields.");
        const fields = ["id", "name", "price", "extra1", "extra2", "category"];
        const converted = {};
        fields.forEach((f, i) => (converted[f] = row[i]));
        return converted;
      }
      return row;
    });

    noResults.style.display = "none";
    table.style.display = "table";
    table.classList.add("show");

    // ✅ Dynamically create table headers
    const keys = Object.keys(data[0]);
    headerRow.innerHTML = "";
    keys.forEach(key => {
      if (key !== "id" && key !== "category") {
        headerRow.innerHTML += `<th>${key.replace(/_/g, " ").replace(/\b\w/g, l => l.toUpperCase())}</th>`;
      }
    });
    headerRow.innerHTML += `<th>Category</th><th></th>`;

    // ✅ Populate table rows
    data.forEach(item => {
      const row = document.createElement("tr");
      let html = "";
      keys.forEach(key => {
        if (key !== "id" && key !== "category") {
          let value = item[key] ?? "—";
          if (key === "price") {
            const num = parseFloat(value);
            if (!isNaN(num)) value = `$${num.toFixed(2)}`;
          }
          html += `<td>${value}</td>`;
        }
      });
      html += `<td>${item.category || "—"}</td>`;
      html += `<td><button class="save-btn" data-id="${item.id}" data-name="${item.name}" data-category="${item.category}" data-price="${item.price || 0}">Save to Build</button></td>`;
      row.innerHTML = html;
      tbody.appendChild(row);
    });

    attachSaveListeners();
    localStorage.setItem("lastQuery", query);
    localStorage.setItem("lastCategory", category);
  } catch (err) {
    console.error("[ERROR] Search failed:", err);
    spinner.style.display = "none";
  }
}

function attachSaveListeners() {
  document.querySelectorAll(".save-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      const part = {
        id: btn.dataset.id,
        name: btn.dataset.name,
        category: btn.dataset.category,
        price: btn.dataset.price
      };

      const alreadyAdded = buildParts.some(p => p.id === part.id && p.category === part.category);
      if (!alreadyAdded) {
        buildParts.push(part);
        updateBuildList();
        btn.textContent = "✓ Saved";
        btn.classList.add("saved");
        btn.style.backgroundColor = "var(--success)";
        setTimeout(() => {
          btn.textContent = "Save to Build";
          btn.style.backgroundColor = "var(--accent)";
          btn.classList.remove("saved");
        }, 400);
      }
    });
  });
}

function updateBuildList() {
  buildList.innerHTML = "";
  let total = 0;

  buildParts.forEach(part => {
    const li = document.createElement("li");
    li.innerHTML = `
      <span>${part.name} (${part.category}) — $${parseFloat(part.price).toFixed(2)}</span>
      <button class="remove-btn">Remove</button>
    `;

    li.querySelector(".remove-btn").addEventListener("click", () => {
      buildParts = buildParts.filter(p => !(p.id === part.id && p.category === part.category));
      updateBuildList();

      const saveBtn = document.querySelector(`.save-btn[data-id='${part.id}'][data-category='${part.category}']`);
      if (saveBtn) {
        saveBtn.textContent = "Save to Build";
        saveBtn.style.backgroundColor = "var(--accent)";
      }
    });

    buildList.appendChild(li);
    const numericPrice = parseFloat(part.price);
    if (!isNaN(numericPrice)) total += numericPrice;
  });

  totalPriceElement.textContent = `Total: $${total.toFixed(2)}`;
  buildContainer.style.display = buildParts.length > 0 ? "block" : "none";
}

clearBuildBtn.addEventListener("click", () => {
  buildParts = [];
  updateBuildList();
  document.querySelectorAll(".save-btn").forEach(btn => {
    btn.textContent = "Save to Build";
    btn.style.backgroundColor = "var(--accent)";
  });
});

input.addEventListener("input", () => {
  clearTimeout(debounceTimeout);
  debounceTimeout = setTimeout(performSearch, 300);
});

categorySelect.addEventListener("change", performSearch);

window.addEventListener("load", () => {
  const lastQuery = localStorage.getItem("lastQuery");
  const lastCategory = localStorage.getItem("lastCategory");
  if (lastQuery) input.value = lastQuery;
  if (lastCategory) categorySelect.value = lastCategory;
  if (lastQuery) performSearch();
});
