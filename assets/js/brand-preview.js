/* Public SILO brand viewer. Single click remains Home; double click previews. */
(function () {
  'use strict';
  const dialog = document.getElementById('silo-brand-dialog');
  if (!dialog || typeof dialog.showModal !== 'function') return;
  const closeButton = dialog.querySelector('[data-brand-close]');
  let pending = null, previousFocus = null;
  const clearPending = () => { if (pending !== null) clearTimeout(pending); pending = null; };
  function closeMenu() {
    const layer = document.querySelector('[data-mobile-menu-layer].is-open');
    if (layer) layer.querySelector('.mobile-menu-close')?.click();
  }
  function openPreview(trigger) {
    clearPending();
    if (dialog.open) return;
    previousFocus = trigger.closest('.mobile-menu-panel') ? document.querySelector('[data-mobile-menu-toggle]') : trigger;
    closeMenu();
    dialog.showModal();
    closeButton.focus();
  }
  for (const link of document.querySelectorAll('[data-brand-home]')) {
    link.addEventListener('click', event => {
      if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
      if (event.detail === 0 || event.pointerType === 'touch') { clearPending(); closeMenu(); return; }
      event.preventDefault();
      if (event.detail > 1 || pending !== null) { openPreview(link); return; }
      pending = setTimeout(() => {
        pending = null;
        closeMenu();
        if (link.href !== window.location.href) window.location.assign(link.href);
      }, 500);
    });
    link.addEventListener('dblclick', event => { if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return; event.preventDefault(); openPreview(link); });
    link.addEventListener('keydown', event => { if (event.key === 'Enter' && event.shiftKey) { event.preventDefault(); openPreview(link); } });
  }
  for (const link of document.querySelectorAll('[data-brand-preview]')) {
    link.addEventListener('click', event => {
      if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
      event.preventDefault(); openPreview(link);
    });
  }
  closeButton.addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  });
  dialog.addEventListener('close', () => { previousFocus?.focus({preventScroll:true}); previousFocus = null; });
  window.addEventListener('pagehide', clearPending);
})();
