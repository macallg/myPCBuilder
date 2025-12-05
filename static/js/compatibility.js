// ---------------------------
//  Compatibility Constants
// ---------------------------

export const SOCKET_MAPPINGS = {
  "Zen 5": "AM5",
  "Zen 4": "AM5",
  "Zen 3": "AM4",
  "Zen 2": "AM4",
  "Zen+": "AM4",
  "Zen": "AM4",
  "Piledriver": "AM3+",
  "Bulldozer": "AM3+",
  "Steamroller": "AM3+",
  "Excavator": "AM4",
  "K10": "AM3",
  "Jaguar": "AM1",
  "Puma+": "AM1",
  "Arrow Lake": "LGA1851",
  "Raptor Lake Refresh": "LGA1700",
  "Raptor Lake": "LGA1700",
  "Alder Lake": "LGA1700",
  "Rocket Lake": "LGA1200",
  "Comet Lake": "LGA1200",
  "Coffee Lake Refresh": "LGA1151",
  "Coffee Lake": "LGA1151",
  "Kaby Lake": "LGA1151",
  "Skylake": "LGA1151",
  "Broadwell": "LGA1150",
  "Haswell Refresh": "LGA1150",
  "Haswell": "LGA1150",
  "Ivy Bridge": "LGA1155",
  "Sandy Bridge": "LGA1155",
  "Westmere": "LGA1156",
  "Nehalem": "LGA1366",
  "Yorkfield": "LGA775",
  "Wolfdale": "LGA775",
  "Core": "LGA775",
  "Cascade Lake": "LGA2066",
  "Lynx": "sTRX4"
};

export const DDR_MAPPINGS = {
  "AM5": 5,
  "AM4": 4,
  "sTRX4": 4,
  "sTR4": 4,
  "AM3+": 3,
  "AM3": 3,
  "FM2": 3,
  "FM2+": 3,
  "FM1": 3,
  "AM2": 2,
  "LGA1851": 5,
  "LGA1700": 5,
  "LGA1200": 4,
  "LGA1151": 4,
  "LGA2066": 4,
  "LGA1150": 3,
  "LGA1155": 3,
  "LGA1156": 3,
  "LGA1366": 3,
  "LGA775": 2
};

// ---------------------------
//  Helper Functions
// ---------------------------

export function normalizeFormFactor(ff) {
  if (!ff) return null;
  const t = ff.toLowerCase();
  if (t.includes("atx")) return "atx";
  if (t.includes("micro")) return "micro atx";
  if (t.includes("mini")) return "mini itx";
  return null;
}

export function getCaseSupportedSizes(caseType) {
  if (!caseType) return [];

  const t = caseType.toLowerCase();
  if (t.includes("atx")) return ["atx", "micro atx", "mini itx"];
  if (t.includes("micro")) return ["micro atx", "mini itx"];
  if (t.includes("mini itx")) return ["mini itx"];
  if (t.includes("htpc")) return ["micro atx", "mini itx"];
  return [];
}

function getCaseFormFactor(caseType) {
  const t = (caseType || "").toLowerCase();

  if (t.startsWith("atx")) return "atx";
  if (t.startsWith("microatx") || t.startsWith("micro atx")) return "micro-atx";
  if (t.startsWith("mini itx")) return "mini-itx";
  if (t.includes("htpc")) return "htpc";

  return null;
}

function getPSUFormFactor(psuType) {
  return (psuType || "").toLowerCase();
}



// ---------------------------
//  Compatibility Checks
// ---------------------------

export function checkCPUMotherboard(newPart, warnings, buildParts) {
  const cpu = newPart.category === "cpus" ? newPart : buildParts.find(p => p.category === "cpus");
  const mobo = newPart.category === "motherboards" ? newPart : buildParts.find(p => p.category === "motherboards");

  if (!cpu || !mobo) return;

  const cpuSocket = SOCKET_MAPPINGS[cpu.microarchitecture];
  const moboSocket = mobo.socket;

  if (cpuSocket && moboSocket && cpuSocket !== moboSocket) {
    warnings.push({
      type: "error",
      message: `CPU requires ${cpuSocket}, but motherboard has ${moboSocket}`
    });
  }
}

export function checkMemoryMotherboard(newPart, warnings, buildParts) {

  const mobo = newPart.category === "motherboards"
    ? newPart
    : buildParts.find(p => p.category === "motherboards");

  let memoryParts;

  if (newPart.category === "memory") {
    memoryParts = [newPart, ...buildParts.filter(p => p.category === "memory" && p.id !== newPart.id)];
  } else {
    memoryParts = buildParts.filter(p => p.category === "memory");
  }

  if (!mobo || memoryParts.length === 0) return;

  
  const expectedDDR = DDR_MAPPINGS[mobo.socket];
  const ddrTypes = [...new Set(memoryParts.map(m => m.speed_type).filter(Boolean))];

  //Check for mixed DDR types (DDR4 + DDR5)
  if (ddrTypes.length > 1) {
    warnings.push({
      type: "error",
      message: `Cannot mix DDR generations (DDR${ddrTypes.join(" / DDR")})`
    });
  }

  //Check each memory stick against motherboard DDR requirement
  memoryParts.forEach(mem => {
    if (expectedDDR && mem.speed_type && mem.speed_type !== expectedDDR) {
      warnings.push({
        type: "error",
        message: `DDR${mem.speed_type} RAM incompatible with DDR${expectedDDR} motherboard`
      });
    }
  });

  //Slot count check
  const totalSticks = memoryParts.reduce((sum, m) => {
    const count = m.modules_count || 1;
    const qty = m.quantity || 1;
    return sum + (qty * count);
  }, 0);

  if (mobo.memory_slots && totalSticks > mobo.memory_slots) {
    warnings.push({
      type: "error",
      message: `RAM uses ${totalSticks} sticks but motherboard only supports ${mobo.memory_slots} slots`
    });
  }

  // ---------------------------------------------------
  // Total Memory Capacity Check
  // ---------------------------------------------------
  const totalMemoryGB = memoryParts.reduce((sum, m) => {
    const size = m.modules_size || 0;
    const count = m.modules_count || 1;
    return sum + (m.quantity * size * count);
  }, 0);

  if (mobo.max_memory && totalMemoryGB > mobo.max_memory) {
    warnings.push({
      type: "error",
      message: `Total RAM ${totalMemoryGB}GB exceeds motherboard maximum of ${mobo.max_memory}GB`
    });
  }

  // ---------------------------------------------------
  //Mixed capacities warning
  // ---------------------------------------------------
  const uniqueSizes = [...new Set(memoryParts.map(m => m.modules_size).filter(Boolean))];

  if (uniqueSizes.length > 1) {
    warnings.push({
      type: "warning",
      message: `Mixed RAM module sizes (${uniqueSizes.join("GB / ")}GB). Performance may be reduced.`
    });
  }
}


export function checkMotherboardCase(newPart, warnings, buildParts) {
  const mobo = newPart.category === "motherboards"
    ? newPart
    : buildParts.find(p => p.category === "motherboards");

  const caseItem = newPart.category === "cases"
    ? newPart
    : buildParts.find(p => p.category === "cases");

  if (!mobo || !caseItem) return;

  const moboFF = normalizeFormFactor(mobo.form_factor);
  const supported = getCaseSupportedSizes(caseItem.type);

  if (!moboFF || supported.length === 0) {
    warnings.push({
      type: "warning",
      message: `Case/motherboard compatibility uncertain: ${mobo.form_factor} vs ${caseItem.type}`
    });
    return;
  }

  if (!supported.includes(moboFF)) {
    warnings.push({
      type: "error",
      message: `${mobo.form_factor} motherboard does NOT fit in ${caseItem.type}`
    });
  }
}

export function checkPSUCompatibility(newPart, warnings, buildParts) {
  const psu = newPart.category === "powersupplies"
    ? newPart
    : buildParts.find(p => p.category === "powersupplies");

  const caseItem = newPart.category === "cases"
    ? newPart
    : buildParts.find(p => p.category === "cases");

  if (!psu || !caseItem) return;

  const psuFF = getPSUFormFactor(psu.type);
  const caseFF = getCaseFormFactor(caseItem.type);

  // ---------------------------
  // HARD ERRORS
  // ---------------------------

  //ATX PSU cannot fit Mini ITX case
  if (psuFF === "atx" && caseFF === "mini-itx") {
    warnings.push({
      type: "error",
      message: `ATX PSU cannot fit in a Mini ITX case (${caseItem.type}).`
    });
    return;
  }

  //Mini ITX PSU only fits Mini ITX cases
  if (psuFF === "mini itx" && caseFF !== "mini-itx") {
    warnings.push({
      type: "error",
      message: `Mini ITX PSU requires a Mini ITX case, but case is ${caseItem.type}.`
    });
  }

  // ---------------------------
  // WARNINGS (UNCERTAIN FITS)
  // ---------------------------

  //SFX PSU usually requires adapter in ATX/MicroATX case
  if (psuFF === "sfx" && (caseFF === "atx" || caseFF === "micro-atx")) {
    warnings.push({
      type: "warning",
      message: `SFX PSU in ${caseItem.type} — adapter bracket required.`
    });
  }

  //TFX PSU is for slim desktops; case compatibility uncertain
  if (psuFF === "tfx") {
    warnings.push({
      type: "warning",
      message: `TFX PSU compatibility unknown for ${caseItem.type} — check case specifications.`
    });
  }

  //Flex ATX PSU used only in special HTPC/server cases
  if (psuFF === "flex atx" && caseFF !== "htpc" && caseFF !== "mini-itx") {
    warnings.push({
      type: "warning",
      message: `Flex ATX PSU may not physically fit in ${caseItem.type}.`
    });
  }
}





export function checkCompatibility(newPart, buildParts) {
  const warnings = [];
  checkCPUMotherboard(newPart, warnings, buildParts);
  checkMemoryMotherboard(newPart, warnings, buildParts);
  checkMotherboardCase(newPart, warnings, buildParts);
  checkPSUCompatibility(newPart, warnings, buildParts);
  return warnings;
}

export function checkAllCompatibility(buildParts) {
  return checkCompatibility({ category: "check_all" }, buildParts);
}

export function formatWarnings(warnings) {
  return warnings.map(w => {
    const icon = w.type === "error" ? "❌" : w.type === "warning" ? "⚠️" : "ℹ️";
    return `${icon} ${w.message}`;
  }).join("\n\n");
}
