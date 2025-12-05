document.addEventListener("DOMContentLoaded", () => {
  console.log("JS Loaded");

  const partTypeSelect = document.getElementById("part_type");
  const dynamicFieldsContainer = document.getElementById("form-fields");
  const submitButton = document.getElementById("submitButton");

  if (!partTypeSelect || !dynamicFieldsContainer) {
    console.error("Missing form elements.");
    return;
  }

 // Placeholders for text boxes
  const examplePlaceholders = {
    name: "String – Example: Enter Name Here",
    price: "Decimal – Example: 59.99",

    chipset: "String – Example: NVIDIA RTX 4070",
    memory: "Integer – Example: 16",
    core_clock: "Decimal – Example: 1320.50",
    boost_clock: "Decimal – Example: 1750.25",
    color: "String – Example: Black",
    length: "Integer – Example: 315",

    status: "Enum('approved','denied','pending') – Example: pending",
    user_id: "Integer – Example: 42",

    size: "Integer – Example: 120",
    rpm_min: "Integer – Example: 600",
    rpm_max: "Integer – Example: 2200",
    airflow_min: "Decimal – Example: 15.20",
    airflow_max: "Decimal – Example: 68.50",
    noise_min: "Decimal – Example: 10.50",
    noise_max: "Decimal – Example: 28.40",
    pwm: "Boolean – Example: 1 or 0",

    type: "String – Example: ATX",
    efficiency: "String – Example: 80+ Gold",
    wattage: "Integer – Example: 750",
    modular: "String – Example: Fully Modular",

    socket: "String – Example: AM5",
    form_factor: "String – Example: ATX",
    max_memory: "Integer – Example: 128",
    memory_slots: "Integer – Example: 4",

    speed_type: "Integer – Example: 5",
    speed_value: "Integer – Example: 6000",
    modules_count: "Integer – Example: 2",
    modules_size: "Integer – Example: 16",
    price_per_gb: "Decimal – Example: 3.25",
    first_word_latency: "Decimal – Example: 12.0",
    cas_latency: "Integer – Example: 30",

    capacity: "Integer – Example: 2000",
    type_storage: "String – Example: SSD",
    cache: "Integer – Example: 256",
    interface: "String – Example: SATA III",

    core_count: "Integer – Example: 8",
    microarchitecture: "String – Example: Zen 5",
    tdp: "Integer – Example: 120",
    graphics: "String – Example: Radeon 780M",

    noise_level: "Decimal – Example: 26.5",

    psu: "String – Example: text here",
    side_panel: "String – Example: Tempered Glass",
    external_volume: "Decimal – Example: 45.2",
    internal_35_bays: "Integer – Example: 2"
};
  
  partTypeSelect.addEventListener("change", () => {
    const selectedType = partTypeSelect.value;
    console.log("Selected part type:", selectedType);
    dynamicFieldsContainer.innerHTML = "";

    if (!selectedType) {
      submitButton.style.display = "none";
      return;
    }

    // Use the JSON object already embedded in the template
    const fields = partFields[selectedType];
    if (!fields) {
      console.error("No fields found for:", selectedType);
      submitButton.style.display = "none";
      return;
    }

    console.log("Loaded fields:", fields);
    fields.forEach((field) => {
      const label = document.createElement("label");
      label.textContent = field.replace(/_/g, " ").toUpperCase();

      const input = document.createElement("input");
      input.type = "text";
      input.name = field;
      input.required = true;

      input.placeholder = examplePlaceholders[field] || examplePlaceholders.default;

      const wrapper = document.createElement("div");
      wrapper.className = "form-group";
      wrapper.appendChild(label);
      wrapper.appendChild(input);

      dynamicFieldsContainer.appendChild(wrapper);
    });

    submitButton.style.display = "block";
  });
});
