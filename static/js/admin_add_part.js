document.addEventListener("DOMContentLoaded", () => {
  const partTypeSelect = document.getElementById("part_type");
  const dynamicFieldsContainer = document.getElementById("form-fields");
  const submitButton = document.getElementById("submitButton");

  if (!partTypeSelect || !dynamicFieldsContainer) return;

  partTypeSelect.addEventListener("change", () => {
    const selectedType = partTypeSelect.value;
    dynamicFieldsContainer.innerHTML = "";

    if (!selectedType) {
      submitButton.style.display = "none";
      return;
    }

    const fields = partFields[selectedType];
    if (!fields) {
      submitButton.style.display = "none";
      return;
    }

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
