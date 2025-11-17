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
const MULTI_ALLOWED = ["memory", "case_fans", "internalharddrives"]

let buildParts = [];
let debounceTimeout;

let currentPage = 1;
let totalPages = 1;

// Pagination UI
const paginationContainer = document.getElementById("paginationContainer");
const prevBtn = document.getElementById("prevPage");
const nextBtn = document.getElementById("nextPage");
const pageInfo = document.getElementById("pageInfo");

const CATEGORY_LABELS = {
    "gpus": "GPU",
    "cpus": "CPU",
    "motherboards": "Motherboard",
    "memory": "Memory",
    "powersupplies": "Power Supply",
    "cases": "Case",
    "cpucoolers": "CPU Cooler",
    "case_fans": "Case Fan",
    "internalharddrives": "Internal Storage Drive"
}

//helper functions to try to clean up code, chatGPT helped with refactoring/cleaning of code

function formatValue(key, value) {
  if (value == null) return "—";
  switch (key) {
    case "price": return `$${parseFloat(value).toFixed(2)}`;
    case "capacity": return `${value} GB`;
    case "size": return `${value} mm`;
    case "core_clock": return value >= 1000 ? `${(value / 1000).toFixed(2)} GHz` : `${value} MHz`;
    case "modules_size": case "memory": return `${value} GB`;
    case "wattage": return `${value} W`;
    default: return value;
  }
}

function orderColumns(keys) {
  const FIRST = "name";
  const LAST = "price";
  const middle_keys = [];

  for (let i = 0; i < keys.length; i++) {
    const k = keys[i];
    if (k !== "id" && k !== "category") {
      middle_keys.push(k);
    }
  }
  const middle = [];
  for (let i = 0; i < middle_keys.length; i++) {
    const k = middle_keys[i];
    if (k !== FIRST && k !== LAST) {
      middle.push(k);
    }
  }
  middle.sort();
  const finalKeys = [];
  finalKeys.push(FIRST);
  for (let i = 0; i < middle.length; i++) {
    finalKeys.push(middle[i]);
  }
  finalKeys.push(LAST);
  return finalKeys;
}

function createBuildPart(btn) {
  return {
    id: btn.dataset.id,
    category: btn.dataset.category,
    name: btn.dataset.name,
    chipset: btn.dataset.chipset,
    price: btn.dataset.price === "0" ? null : Number(btn.dataset.price),
    interface: btn.dataset.interface,
    capacity: btn.dataset.capacity,
    type: btn.dataset.type,
    quantity: 1
  };
}

function getPartDescription(part) {
  const label = CATEGORY_LABELS[part.category] || part.category;
  if (part.category === "internalharddrives") {
    const size = part.capacity > 1000 ? `${part.capacity / 1000}TB` : `${part.capacity}GB`;
    return `${part.name} | ${size} | ${part.interface} (${part.type})`;
  }
  if (part.category === "gpus" && part.chipset) return `${part.name} | ${part.chipset} (${label})`;
  return `${part.name} (${label})`;
}

async function performSearch(page = 1) {
  const query = input.value.trim();
  const category = categorySelect.value;

  currentPage = page;

  if (!query) {
    spinner.style.display = "none";
    table.style.display = "none";
    noResults.style.display = "none";
    tbody.innerHTML = "";
    paginationContainer.style.display = "none";
    return;
  }

  spinner.style.display = "block";
  try {
    const res = await fetch(
        `/search?q=${encodeURIComponent(query)}&category=${encodeURIComponent(category)}&page=${page}`
    );

    if (!res.ok) throw new Error("Search failed");

    const data = await res.json();

    totalPages = data.total_pages;

    spinner.style.display = "none";
    tbody.innerHTML = "";

    if (!data.results || data.results.length === 0) {
            table.style.display = "none";
            noResults.style.display = "block";
            paginationContainer.style.display = "none";
            return;
        }

    noResults.style.display = "none";
    table.style.display = "table";
    table.classList.add("show");

    const keys = orderColumns(Object.keys(data.results[0]));

    headerRow.innerHTML = keys
      .filter(k => k !== "id" && k !== "category")
    .map(k => `<th>${k.replace(/_/g, " ").replace(/\b\w/g, l => l.toUpperCase())}</th>`)
    .join("") +
    `<th>Category</th><th></th>`;


    data.results.forEach(item => {
      const row = document.createElement("tr");
      row.innerHTML = keys.filter(k => k !== "id" && k !== "category")
                          .map(k => `<td>${formatValue(k, item[k])}</td>`).join("") +
                      `<td>${CATEGORY_LABELS[item.category] || item.category}</td>` +
                      `<td><button class="save-btn" data-id="${item.id}" data-name="${item.name}" data-category="${item.category}"` +
                      ` data-price="${item.price || 0}" data-chipset="${item.chipset || ''}" data-capacity="${item.capacity || ''}"` +
                      ` data-interface="${item.interface || ''}" data-type="${item.type || ''}">Save to Build</button></td>`;
      tbody.appendChild(row);
    });

    attachSaveListeners();
    pageInfo.textContent = `Page ${currentPage} of ${totalPages}`;
        prevBtn.disabled = currentPage <= 1;
        nextBtn.disabled = currentPage >= totalPages;
        paginationContainer.style.display = "block";
    localStorage.setItem("lastQuery", query);
    localStorage.setItem("lastCategory", category);
  }
  catch (err) {
    console.error("[ERROR] Search failed:", err);
    spinner.style.display = "none";
}
}

function attachSaveListeners() {
  document.querySelectorAll(".save-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      const partId = btn.dataset.id;
      const category = btn.dataset.category;
      
      if (!MULTI_ALLOWED.includes(category) && buildParts.some(p => p.category === category)) {
        alert(`You already have a ${CATEGORY_LABELS[category] || category} in your build. Remove it first to add another.`);
        return;
      }
      
      const existing = buildParts.find(p => p.id === partId && p.category === category);
      if (MULTI_ALLOWED.includes(category) && existing) existing.quantity++;
      else buildParts.push(createBuildPart(btn));
      
      btn.textContent = "✓ Saved";
      btn.classList.add("saved");
      btn.classList.remove("removed");
      setTimeout(() => {
        btn.textContent = "Save to Build";
        btn.classList.remove("saved");
      }, 400);
      
      updateBuildList();
    });
  });
}


function updateBuildList() {
  buildContainer.style.display = buildParts.length ? "block" : "none";
  buildList.innerHTML = "";
  let total = 0;

  buildParts.forEach(part => {
    const li = document.createElement("li");
    const label = CATEGORY_LABELS[part.category] || part.category;
    const qty = part.quantity || 1;
    let unitPrice = part.price === null ? null : Number(part.price);
    let lineTotal = unitPrice === null ? null : unitPrice * qty;
    const description = getPartDescription(part);

    li.innerHTML = `
      <span class="part-info">
      ${description} - ${lineTotal === null ? "Unknown price" : "$" + lineTotal.toFixed(2)}
      </span>

      ${MULTI_ALLOWED.includes(part.category)
        ? `<span class ="part-actions">
            <button class = "decrease-btn">-</button>
            <span class="quantity">${qty}</span>
            <button class="increase-btn">+</button>
            <button class="remove-btn">Remove</button>
           </span>`
        : `<button class="remove-btn">Remove</button>`
      }`;

      if (MULTI_ALLOWED.includes(part.category)) {
        li.querySelector(".increase-btn").addEventListener("click", () => {
        part.quantity++;
        updateBuildList();
        });
        li.querySelector(".decrease-btn").addEventListener("click", () => {
          if (part.quantity > 1) {
            part.quantity--;
          }
          else {
            // Remove entirely if quantity drops below 1
            buildParts = buildParts.filter(p => !(p.id === part.id && p.category === part.category));
          }
          updateBuildList();
        });
      }
      
    li.querySelector(".remove-btn").addEventListener("click", () => {
      buildParts = buildParts.filter(p => !(p.id === part.id && p.category === part.category));
      updateBuildList();

      const saveBtn = document.querySelector(`.save-btn[data-id='${part.id}'][data-category='${part.category}']`);
      if (saveBtn) {
        saveBtn.textContent = "Save to Build";
        saveBtn.classList.remove("saved");     
        saveBtn.classList.add("removed");      
      }
    });

    buildList.appendChild(li);
    if (lineTotal !== null) total += lineTotal;
  });

  const buildData = {};

  for (const part of buildParts) {

    if (part.category === "memory") {
      if (!buildData.memory_id) buildData.memory_id = {};
      buildData.memory_id[part.id] = part.quantity;
    }

    else if (part.category === "internalharddrives") {
      if (!buildData.internalharddrive_id) buildData.internalharddrive_id = {};
      buildData.internalharddrive_id[part.id] = part.quantity;
    }

    else if (part.category === "case_fans") {
      if (!buildData.case_fan_id) buildData.case_fan_id = {};
      buildData.case_fan_id[part.id] = part.quantity;
    }

    // SINGLE-QUANTITY PARTS
    else {
      let key;
      if (part.category === "powersupplies") {
        key = "powersupply_id";
      }
       else {
        key = part.category.replace(/s$/, "") + "_id";
      }
      buildData[key] = parseInt(part.id);
    }
  }

  localStorage.setItem("currentBuild", JSON.stringify(buildData));
  totalPriceElement.textContent = `$${total.toFixed(2)}`;
} 

clearBuildBtn.addEventListener("click", () => {
  buildParts = [];
  updateBuildList();

  document.querySelectorAll(".save-btn").forEach(btn => {
    btn.textContent = "Save to Build";
    btn.classList.remove("saved");
    btn.classList.remove("removed");
  });
});

input.addEventListener("input", () => {
  clearTimeout(debounceTimeout);
  debounceTimeout = setTimeout(() => performSearch(1), 300);
});

categorySelect.addEventListener("change", () => performSearch(1));

prevBtn.addEventListener("click", () => {
    if (currentPage > 1) performSearch(currentPage - 1);
});

nextBtn.addEventListener("click", () => {
    if (currentPage < totalPages) performSearch(currentPage + 1);
});

window.addEventListener("load", () => {
  const lastQuery = localStorage.getItem("lastQuery");
  const lastCategory = localStorage.getItem("lastCategory");
  if (lastQuery) input.value = lastQuery;
  if (lastCategory) categorySelect.value = lastCategory;
  if (lastQuery) performSearch();
});

// Save Build Button Logic
// Save Build Button Logic
document.getElementById("saveBuildBtn").addEventListener("click", async () => {
  try {
    // quick session check
    const checkRes = await fetch("/check_session");
    const checkData = await checkRes.json();
    if (!checkData.signed_in) {
      alert("You must be signed in to save a build");
      return;
    }

    const buildName = prompt("Enter a name for this build:");
    if (!buildName) {
      alert("Build not saved — name required.");
      return;
    }

    const buildData = JSON.parse(localStorage.getItem("currentBuild")) || {};
    const payload = { build_name: buildName, build_data: buildData };

    const res = await fetch("/save_build", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });

    // parse body (still do this even if res.ok is false so we read server message)
    const data = await res.json().catch(() => ({}));

    // prefer server boolean success flag; also treat non-2xx as failure
    if (!res.ok || !data.success) {
      // if server asks for overwrite, handle it
      if (data.require_overwrite) {
        const slot = prompt("You already have 3 builds. Enter which slot (1, 2, or 3) to overwrite:");
        if (slot && ["1", "2", "3"].includes(slot)) {
          payload.overwrite_id = parseInt(slot);
          const overwriteRes = await fetch("/save_build", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
          });
          const overwriteData = await overwriteRes.json().catch(() => ({}));
          alert(overwriteData.message || "Build overwrite result unknown.");
          const saveStatusEl = document.getElementById("saveStatus");
          if (saveStatusEl && overwriteData.message) saveStatusEl.textContent = overwriteData.message;
        }
        else {
          alert("No build overwritten.");
        }
      }
      else {
        alert(data.message || "An error occurred while saving the build.");
      }
      return;
    }

    alert(data.message || "Build saved successfully!");
    const saveStatusEl = document.getElementById("saveStatus");
    if (saveStatusEl && data.message) saveStatusEl.textContent = data.message;

  }
  catch (err) {
    console.error("[ERROR] Saving build:", err);
    alert("An error occured while saving the build.");
  }
  if (lastQuery) performSearch(1);
});

    