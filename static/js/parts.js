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

    const keys = Object.keys(data[0]);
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
          html += `<td>${value}</td>`;
        }
      });
      html += `<td>${item.category}</td>`;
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
      const part = {
        id: btn.dataset.id,
        name: btn.dataset.name,
        category: btn.dataset.category,
        price: btn.dataset.price,
        chipset: btn.dataset.chipset,
        capacity: btn.dataset.capacity,
        interface: btn.dataset.interface,
        type: btn.dataset.type
      };

      const sameCategoryExists = buildParts.some(
        p => p.category === part.category
      );

      if (sameCategoryExists && !MULTI_ALLOWED.includes(part.category)) {
        switch (part.category){
          case "gpus":
            alert(`You already have a GPU in your build. Remove it first to add another.`);
            return;
          case "cpus":
            alert(`You already have a CPU in your build. Remove it first to add another.`);
            return;
          case "motherboards":
            alert(`You already have a motherboard in your build. Remove it first to add another.`);
            return;
          case "powersupplies":
            alert(`You already have a power supply in your build. Remove it first to add another.`);
            return;
          case "cases":
            alert(`You already have a case in your build. Remove it first to add another.`);
            return;
          case "cpucoolers":
            alert(`You already have a CPU cooler in your build. Remove it first to add another.`);
          
        }
        alert(`You already have a ${part.category} in your build. Remove it first to add another.`);
        return;
      }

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
    let bComponent = "";
    const li = document.createElement("li");

    switch (part.category){
      case "gpus":
        bComponent = "GPU";
        li.innerHTML = `
          <span>${part.name} | ${part.chipset} (${bComponent}) — $${parseFloat(part.price).toFixed(2)}</span>
          <button class="remove-btn">Remove</button>
        `;
        break;

      case "cpus":
        bComponent = "CPU";
        li.innerHTML = `
          <span>${part.name} (${bComponent}) — $${parseFloat(part.price).toFixed(2)}</span>
          <button class="remove-btn">Remove</button>
        `;
        break;   

      case "motherboards":
        bComponent = "Motherboard";
        li.innerHTML = `
          <span>${part.name} (${bComponent}) — $${parseFloat(part.price).toFixed(2)}</span>
          <button class="remove-btn">Remove</button>
        `;
        break;

      case "powersupplies":
        bComponent = "Power Supply";
        li.innerHTML = `
          <span>${part.name} (${bComponent}) — $${parseFloat(part.price).toFixed(2)}</span>
          <button class="remove-btn">Remove</button>
        `;
        break;

      case "cases":
        bComponent = "Case";
        li.innerHTML = `
          <span>${part.name} (${bComponent}) — $${parseFloat(part.price).toFixed(2)}</span>
          <button class="remove-btn">Remove</button>
        `;
        break;

      case "cpucoolers":
        bComponent = "CPU Cooler";
        li.innerHTML = `
          <span>${part.name} (${bComponent}) — $${parseFloat(part.price).toFixed(2)}</span>
          <button class="remove-btn">Remove</button>
        `;
        break;

      case "memory":
        bComponent = "Memory";
        li.innerHTML = `
          <span>${part.name} (${bComponent}) — $${parseFloat(part.price).toFixed(2)}</span>
          <button class="remove-btn">Remove</button>
      `;
      break;

      case "internalharddrives":
        let size = 0;
        if (part.type == "SSD") {
          bComponent = "SSD";
        }
        else {
          bComponent = "HDD";
        }
        if (part.capacity > 1000){
          size = part.capacity / 1000; 
          li.innerHTML = `
            <span>${part.name} | ${size}TB | ${part.interface} (${bComponent}) — $${parseFloat(part.price).toFixed(2)}</span>
            <button class="remove-btn">Remove</button>
          `;
        }
        else {
          size = part.capacity;
          li.innerHTML = `
          <span>${part.name} | ${size}GB | ${part.interface} (${bComponent}) — $${parseFloat(part.price).toFixed(2)}</span>
          <button class="remove-btn">Remove</button>
        `;
        }
        break;

        case "case_fans":
          bComponent = "Case Fan";
          li.innerHTML = `
          <span>${part.name} (${bComponent}) — $${parseFloat(part.price).toFixed(2)}</span>
          <button class="remove-btn">Remove</button>
        `;
        break;
    
      }

    li.querySelector(".remove-btn").addEventListener("click", () => {
      buildParts = buildParts.filter(p => !(p.id === part.id && p.category === part.category));
      updateBuildList();

      const saveBtn = document.querySelector(`.save-btn[data-id='${part.id}'][data-category='${part.category}']`);
      if (saveBtn) {
        saveBtn.textContent = "Save to Build";
        saveBtn.style.backgroundColor = "var(--save-accent)";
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
