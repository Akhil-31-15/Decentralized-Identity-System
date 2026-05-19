/**
 * blockchain.js
 * Fetches and renders the full blockchain ledger as stacked block cards.
 * Includes chain validation UI.
 */

"use strict";

async function loadChain() {
  try {
    const res  = await fetch("/api/blockchain");
    const data = await res.json();

    // Update summary bar
    document.getElementById("cs-height").textContent = `${data.height} blocks`;
    const validEl = document.getElementById("cs-valid");
    validEl.textContent = data.valid ? "✓ Intact" : "✗ Tampered!";
    validEl.className   = `cs-valid ${data.valid ? "valid" : "invalid"}`;

    renderChain(data.chain);
  } catch (err) {
    document.getElementById("chain-container").innerHTML =
      `<div class="table-loading"><i class="fas fa-exclamation-triangle"></i> Failed to load blockchain.</div>`;
  }
}

function renderChain(chain) {
  const container = document.getElementById("chain-container");
  container.innerHTML = "";

  // Render newest first (reverse), but keep genesis at bottom
  const reversed = [...chain].reverse();

  reversed.forEach((block, i) => {
    const isGenesis = block.index === 0;

    // Connector arrow between blocks (not after last)
    if (i > 0) {
      const connector = document.createElement("div");
      connector.className = "chain-connector";
      connector.innerHTML = `<i class="fas fa-arrow-down"></i>`;
      container.appendChild(connector);
    }

    // Parse data field
    let dataDisplay;
    try {
      const parsed = typeof block.data === "string" ? JSON.parse(block.data) : block.data;
      dataDisplay  = JSON.stringify(parsed, null, 2);
    } catch {
      dataDisplay = String(block.data);
    }

    const card = document.createElement("div");
    card.className = `block-card${isGenesis ? " genesis" : ""}`;
    card.style.animationDelay = `${i * 0.04}s`;

    card.innerHTML = `
      <div class="block-header ${isGenesis ? "genesis-h" : ""}">
        <span class="block-index">${isGenesis ? "GENESIS" : `Block #${block.index}`}</span>
        <span class="block-ts">${fmtTs(block.timestamp)}</span>
        <i class="fas fa-link block-chain-icon"></i>
      </div>

      <div class="block-hashes">
        <div class="hash-entry">
          <div class="hash-entry-label">Block Hash</div>
          <div class="hash-entry-value" title="${block.hash}">${block.hash}</div>
        </div>
        <div class="hash-entry">
          <div class="hash-entry-label">Previous Hash</div>
          <div class="hash-entry-value" title="${block.previous_hash}">${block.previous_hash}</div>
        </div>
      </div>

      <div class="block-data">${escHtml(dataDisplay)}</div>
    `;

    container.appendChild(card);
  });
}

async function validateChain() {
  const btn = document.getElementById("btn-validate");
  btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Validating…';
  btn.disabled  = true;

  try {
    const res  = await fetch("/api/blockchain/validate");
    const data = await res.json();

    if (data.valid) {
      showToast(`Chain validated ✓ — ${data.height} blocks intact.`, "success");
    } else {
      showToast("⚠ Chain integrity violation detected!", "error");
    }

    const validEl = document.getElementById("cs-valid");
    validEl.textContent = data.valid ? "✓ Intact" : "✗ Tampered!";
    validEl.className   = `cs-valid ${data.valid ? "valid" : "invalid"}`;
  } catch {
    showToast("Validation request failed.", "error");
  } finally {
    btn.innerHTML = '<i class="fas fa-shield-check"></i> Validate';
    btn.disabled  = false;
  }
}

function fmtTs(iso) {
  try {
    return new Date(iso).toLocaleString();
  } catch {
    return iso;
  }
}

function escHtml(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

document.addEventListener("DOMContentLoaded", loadChain);
