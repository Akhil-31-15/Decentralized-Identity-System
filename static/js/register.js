/**
 * register.js
 * Handles the identity registration form:
 *   - Drag-and-drop / click image upload with preview
 *   - Field validation
 *   - Animated progress bar during AI processing
 *   - Result panel population
 */

"use strict";

// ── State ──────────────────────────────────────────────────────────────────────
let selectedFile = null;

// ── Image Upload ───────────────────────────────────────────────────────────────
const uploadZone    = document.getElementById("upload-zone");
const fileInput     = document.getElementById("reg-image");
const placeholder   = document.getElementById("upload-placeholder");
const previewWrap   = document.getElementById("upload-preview");
const previewImg    = document.getElementById("preview-img");
const removeBtn     = document.getElementById("remove-img");

// Drag-and-drop events
["dragenter", "dragover"].forEach((ev) =>
  uploadZone.addEventListener(ev, (e) => {
    e.preventDefault();
    uploadZone.classList.add("drag-over");
  })
);

["dragleave", "drop"].forEach((ev) =>
  uploadZone.addEventListener(ev, (e) => {
    e.preventDefault();
    uploadZone.classList.remove("drag-over");
  })
);

uploadZone.addEventListener("drop", (e) => {
  const file = e.dataTransfer?.files[0];
  if (file) handleFileSelected(file);
});

fileInput.addEventListener("change", () => {
  if (fileInput.files[0]) handleFileSelected(fileInput.files[0]);
});

function handleFileSelected(file) {
  if (!file.type.startsWith("image/")) {
    showToast("Please upload a valid image file.", "warning");
    return;
  }
  selectedFile = file;
  const reader = new FileReader();
  reader.onload = (e) => {
    previewImg.src = e.target.result;
    placeholder.style.display  = "none";
    previewWrap.style.display  = "flex";
  };
  reader.readAsDataURL(file);
}

removeBtn?.addEventListener("click", (e) => {
  e.preventDefault();
  e.stopPropagation();
  selectedFile               = null;
  fileInput.value            = "";
  previewImg.src             = "";
  placeholder.style.display  = "flex";
  previewWrap.style.display  = "none";
});

// ── Progress Simulation ────────────────────────────────────────────────────────
const PROGRESS_STEPS = [
  { pct: 15, label: "Validating input fields…" },
  { pct: 30, label: "Running duplicate detection…" },
  { pct: 50, label: "Hashing identity (SHA-256)…" },
  { pct: 65, label: "Calculating AI confidence score…" },
  { pct: 80, label: "Appending block to blockchain…" },
  { pct: 95, label: "Persisting verification record…" },
];

function simulateProgress(onDone) {
  const progressWrap  = document.getElementById("progress-wrap");
  const progressFill  = document.getElementById("progress-fill");
  const progressLabel = document.getElementById("progress-label");

  progressWrap.style.display = "block";
  setProgress(0, "Initialising AI pipeline…");

  let i = 0;
  const interval = setInterval(() => {
    if (i < PROGRESS_STEPS.length) {
      setProgress(PROGRESS_STEPS[i].pct, PROGRESS_STEPS[i].label);
      i++;
    } else {
      clearInterval(interval);
      onDone();
    }
  }, 380);
}

function setProgress(pct, label) {
  document.getElementById("progress-fill").style.width  = `${pct}%`;
  document.getElementById("progress-label").textContent = label;
}

// ── Form Submission ────────────────────────────────────────────────────────────
const form      = document.getElementById("register-form");
const submitBtn = document.getElementById("submit-btn");

form.addEventListener("submit", async (e) => {
  e.preventDefault();

  const name     = document.getElementById("reg-name").value.trim();
  const idNumber = document.getElementById("reg-id").value.trim();

  // Validation
  let valid = true;
  if (!name) {
    document.getElementById("err-name").textContent = "Full name is required.";
    valid = false;
  } else {
    document.getElementById("err-name").textContent = "";
  }

  if (!idNumber) {
    document.getElementById("err-id").textContent  = "ID number is required.";
    valid = false;
  } else if (idNumber.length < 4 || idNumber.length > 24) {
    document.getElementById("err-id").textContent  = "ID number must be 4–24 characters.";
    valid = false;
  } else {
    document.getElementById("err-id").textContent = "";
  }

  if (!valid) return;

  // Disable submit + advance step indicator
  submitBtn.disabled = true;
  submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> <span>Processing…</span>';
  markStep(2);

  simulateProgress(async () => {
    setProgress(100, "Finalising…");

    const formData = new FormData();
    formData.append("name",      name);
    formData.append("id_number", idNumber);
    if (selectedFile) formData.append("image", selectedFile);

    try {
      const res  = await fetch("/api/register", { method: "POST", body: formData });
      const data = await res.json();

      if (res.status === 409) {
        // Duplicate ID
        showResult({
          name,
          confidence_score: 0,
          risk_level: "Critical",
          status: "Rejected",
          identity_hash: "N/A — duplicate rejected",
          blockchain_index: null,
        });
        showToast("Duplicate ID detected — registration rejected.", "error");
      } else if (!res.ok) {
        throw new Error(data.error || "Unknown server error");
      } else {
        showResult(data);
        showToast("Identity registered and verified successfully!", "success");
      }

      markStep(3);
    } catch (err) {
      showToast(`Registration failed: ${err.message}`, "error");
      resetStep();
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerHTML = '<i class="fas fa-bolt"></i> <span>Verify & Register</span>';
    }
  });
});

// ── Result Panel ───────────────────────────────────────────────────────────────
function showResult(data) {
  const panel  = document.getElementById("result-panel");
  const header = document.getElementById("result-header");
  const icon   = document.getElementById("result-icon");

  // Status style
  const statusMap = {
    Verified: { bg: "res-verified", icon: "fa-circle-check",      iconCls: "ri-verified" },
    Pending:  { bg: "res-pending",  icon: "fa-clock",             iconCls: "ri-pending" },
    Flagged:  { bg: "res-flagged",  icon: "fa-triangle-exclamation", iconCls: "ri-flagged" },
    Rejected: { bg: "res-rejected", icon: "fa-circle-xmark",      iconCls: "ri-rejected" },
  };

  const cfg = statusMap[data.status] || statusMap["Pending"];
  header.className  = `result-header ${cfg.bg}`;
  const iconWrap = document.querySelector(".result-icon-wrap");
  iconWrap.className = `result-icon-wrap ${cfg.iconCls}`;
  icon.className     = `fas ${cfg.icon} result-icon`;

  document.getElementById("result-status-text").textContent = data.status || "Unknown";
  document.getElementById("res-name").textContent           = data.name || "—";
  document.getElementById("res-risk").textContent           = data.risk_level || "—";
  document.getElementById("res-confidence").textContent     = `${data.confidence_score ?? 0}%`;
  document.getElementById("res-block").textContent          = data.blockchain_index != null ? `#${data.blockchain_index}` : "—";
  document.getElementById("res-hash").textContent           = data.identity_hash || "—";

  // Gauge
  const gaugeFill  = document.getElementById("res-gauge");
  const gaugeLabel = document.getElementById("res-gauge-label");
  const score      = data.confidence_score ?? 0;
  setTimeout(() => {
    gaugeFill.style.width    = `${score}%`;
    gaugeLabel.textContent   = `${score}%`;
  }, 100);

  panel.style.display = "block";
  panel.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

// ── Step indicator helpers ─────────────────────────────────────────────────────
function markStep(n) {
  for (let i = 1; i <= 3; i++) {
    const el = document.getElementById(`step-${i}`);
    el.classList.remove("active", "done");
    if (i < n)      el.classList.add("done");
    else if (i === n) el.classList.add("active");
  }
}

function resetStep() { markStep(1); }

// ── Reset form for another entry ───────────────────────────────────────────────
function resetForm() {
  form.reset();
  selectedFile               = null;
  previewImg.src             = "";
  placeholder.style.display  = "flex";
  previewWrap.style.display  = "none";
  document.getElementById("result-panel").style.display  = "none";
  document.getElementById("progress-wrap").style.display = "none";
  document.getElementById("err-name").textContent = "";
  document.getElementById("err-id").textContent   = "";
  markStep(1);
  setProgress(0, "Initialising AI pipeline…");
}
