document.addEventListener("DOMContentLoaded", () => {
  const yearEl = document.getElementById("current-year");
  if (yearEl) {
    yearEl.textContent = String(new Date().getFullYear());
  }

  const copyBtn = document.getElementById("copy-email-btn");
  const feedbackEl = document.getElementById("copy-feedback");

  if (copyBtn && feedbackEl) {
    copyBtn.addEventListener("click", async () => {
      const email = copyBtn.getAttribute("data-email") || "hello@sbcs.uk";

      try {
        if (navigator.clipboard && window.isSecureContext) {
          await navigator.clipboard.writeText(email);
        } else {
          const tempInput = document.createElement("textarea");
          tempInput.value = email;
          tempInput.setAttribute("readonly", "");
          tempInput.style.position = "absolute";
          tempInput.style.left = "-9999px";
          document.body.appendChild(tempInput);
          tempInput.select();
          document.execCommand("copy");
          document.body.removeChild(tempInput);
        }

        feedbackEl.textContent = `${email} copied to clipboard.`;
      } catch (_err) {
        feedbackEl.textContent = `Send enquiries directly to ${email}.`;
      }
    });
  }
});
