document.addEventListener("DOMContentLoaded", () => {
  console.log("JS Loaded");

  const partTypeSelect = document.getElementById("part_type");
  const dynamicFieldsContainer = document.getElementById("form-fields");
  const submitButton = document.getElementById("submitButton");

  if (!partTypeSelect || !dynamicFieldsContainer) {
    console.error("Missing form elements.");
    return;
  }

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

      const wrapper = document.createElement("div");
      wrapper.className = "form-group";
      wrapper.appendChild(label);
      wrapper.appendChild(input);

      dynamicFieldsContainer.appendChild(wrapper);
    });

    submitButton.style.display = "block";
  });
});
