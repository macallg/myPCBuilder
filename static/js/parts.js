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
    const data = await res.json();

    spinner.style.display = "none";
    tbody.innerHTML = "";

    if (data.length === 0) {
      table.style.display = "none";
      noResults.style.display = "block";
      return;
    }

    noResults.style.display = "none";
    table.style.display = "table";
    table.classList.add("show");

    const rawKeys = Object.keys(data[0]);
    const keys = orderColumns(rawKeys);

    headerRow.innerHTML = "";
    keys.forEach(key => {
      if (key !== "id" && key !== "category") {
        headerRow.innerHTML += `<th>${key.replace(/_/g, " ").replace(/\b\w/g, l => l.toUpperCase())}</th>`;
      }
    });
    headerRow.innerHTML += `<th>Category</th><th></th>`;

    data.forEach(item => {
      const row = document.createElement("tr");
      let html = "";
      keys.forEach(key => {
        if (key !== "id" && key !== "category") {
          let value = item[key] ?? "—";
          if (key === "price" && !isNaN(value)) {
            value = `$${parseFloat(value).toFixed(2)}`;
          }
          
          //Handles including the TB or GB for the drives capacity
          if (key === "capacity") {
            let size = item[key];
            if (size >= 1000) {
            value = `${value / 1000} TB`;
            }
            else {
            value = `${value} GB`;
            }
          }
          if (key === "size" && !isNaN(value)) {
            value = `${value} mm`;
          }
          // Handles adding the GHz after the core clock for CPUs and GPUs
          if (key === "core_clock" && !isNaN(value)) {
            let coreClock = item[key];
            if (coreClock >= 1000) {
              value = `${value / 1000}`;
              value = `${parseFloat(value).toFixed(2)} GHz`;
            }
            else {
              value = `${value} MHz`;
            }
          }
          // Handles adding GB after memory module sizes and GPU VRAM
          if (key === "modules_size" || key === "memory") {
            value = `${value} GB`
          }

          if (key == "wattage") {
            value = `${value} W`
          }
          html += `<td>${value}</td>`;
        }
      });
      html += `<td>${CATEGORY_LABELS[item.category] || item.category}</td>`;
      html += `<td><button class="save-btn" data-id="${item.id}" data-name="${item.name}" data-category="${item.category}"
       data-price="${item.price || 0}" data-chipset="${item.chipset || ''}" 
      data-capacity="${item.capacity || ''}" data-interface="${item.interface || ''}" 
      data-type="${item.type || ''}">Save to Build</button></td>`;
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
      const partId = btn.dataset.id;
      const category = btn.dataset.category;
      
      if (!MULTI_ALLOWED.includes(category) && buildParts.some(p => p.category === category)) {
        alert(`You already have a ${CATEGORY_LABELS[category] || category} in your build. Remove it first to add another.`);
        return;
      }

      // Multi-allowed categories: increment quantity for same ID, otherwise add new entry.
      if (MULTI_ALLOWED.includes(category)) {
        const sameId = buildParts.find(p => p.id === partId && p.category === category);
        if (sameId) {
          sameId.quantity = (sameId.quantity || 1) + 1;
        } else {
          buildParts.push({
            id: partId,
            category: category,
            name: btn.dataset.name,
            chipset: btn.dataset.chipset,
            // normalise price to a Number (strip currency if present)
            price: Number(String(btn.dataset.price).replace(/[^0-9.]/g, "")) || 0,
            interface: btn.dataset.interface,
            capacity: btn.dataset.capacity,
            type: btn.dataset.type,
            quantity: 1
          });
        }
      } else {
        // Single-instance category and none exists yet — add it
        buildParts.push({
          id: partId,
          category: category,
          name: btn.dataset.name,
          chipset: btn.dataset.chipset,
          price: Number(String(btn.dataset.price).replace(/[^0-9.]/g, "")) || 0,
          interface: btn.dataset.interface,
          capacity: btn.dataset.capacity,
          type: btn.dataset.type,
          quantity: 1
        });
      }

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
  buildList.innerHTML = "";
  let total = 0;

  buildParts.forEach(part => {
    const li = document.createElement("li");

    const label = CATEGORY_LABELS[part.category] || part.category;

    const qty = part.quantity || 1;
    let unitPrice = Number(String(part.price).replace(/[^0-9.]/g, "")) || 0;
    const lineTotal = unitPrice * qty;
    

    let description = "";
    /*Determines whether the storage should be displayed as GB or TB*/
    if (part.category === "internalharddrives") {
      let size;
      if (part.capacity > 1000) {
        size = `${part.capacity / 1000}TB`;
      }
      else {
        size = `${part.capacity}GB`
      }
      description = `${part.name} | ${size} |  ${part.interface} (${part.type})`;
    }
    /*Adds the necessary chipset to the part description*/
    else if (part.category === "gpus" && part.chipset) {
      description = `${part.name} | ${part.chipset} (${label})`;
    }
    else {
      description = `${part.name} (${label})`;
    }

    let buildControls = "";

    if(MULTI_ALLOWED.includes(part.category)) {
      buildControls = 
        `<span class = "part-actions">
        <button class="decrease-btn">-</button>
        <span class="quantity">${qty}</span>
        <button class="increase-btn">+</button>
        <button class = "remove-btn">Remove</button>
        </span>`;
    }
    else {
      buildControls = 
        `<button class = "remove-btn">Remove</button>`;
    }

    li.innerHTML = `
      <span class="part-info">${description} - $${lineTotal.toFixed(2)}</span>
      ${buildControls}`;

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
    
    
    total += lineTotal;
  });

  totalPriceElement.textContent = `Total: $${total.toFixed(2)}`;
  buildContainer.style.display = buildParts.length > 0 ? "block" : "none";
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
