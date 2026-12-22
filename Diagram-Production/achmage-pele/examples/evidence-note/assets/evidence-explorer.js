/* Host behavior for this trusted, precompiled component. No Pele runtime required. */
(() => {
  const mounted = new WeakMap();
  function attachEvidenceExplorer(root) {
    if (mounted.has(root)) return mounted.get(root);
    const dialog = root.querySelector('dialog');
    const body = root.querySelector('[data-dialog-body]');
    const close = root.querySelector('[data-close]');
    const titleId = dialog?.getAttribute('aria-labelledby');
    const links = [...root.querySelectorAll('[data-evidence]')];
    const methods = new Map([...root.querySelectorAll('[data-method-id]')].map(el => [el.dataset.methodId, el]));
    if (!dialog?.showModal || !body || !close || methods.size !== 3 || links.some(el => !methods.has(el.dataset.evidence))) return null;
    let returnTo = null;
    let scrollState = null;
    const captureScroll = el => {
      const entries = [];
      for (let p = el.parentElement; p; p = p.parentElement) entries.push([p,p.scrollLeft,p.scrollTop]);
      return {entries,x:window.scrollX,y:window.scrollY};
    };
    function restore() {
      if (returnTo?.isConnected) returnTo.focus({preventScroll:true});
      if (scrollState) {
        for (const [el,x,y] of scrollState.entries) { el.scrollLeft=x; el.scrollTop=y; }
        window.scrollTo(scrollState.x,scrollState.y);
      }
      body.replaceChildren();
    }
    function open(id,trigger) {
      const original = methods.get(id);
      if (!original) return false;
      returnTo = trigger;
      scrollState = captureScroll(trigger);
      const content = original.cloneNode(true);
      content.removeAttribute('id');
      content.removeAttribute('data-method-id');
      for (const el of content.querySelectorAll('[id]')) el.removeAttribute('id');
      const heading = content.querySelector('h3');
      if (heading) heading.id = titleId;
      content.querySelector('.return-link')?.remove();
      body.replaceChildren(content);
      dialog.showModal();
      close.focus({preventScroll:true});
      root.dataset.currentEvidence = id;
      return true;
    }
    function click(event) {
      const link = event.target.closest('[data-evidence]');
      if (link && root.contains(link)) {
        event.preventDefault();
        open(link.dataset.evidence,link);
      } else if (event.target.closest('[data-close]')) dialog.close();
    }
    function keydown(event) {
      const link = event.target.closest('[data-evidence]');
      if (link && event.key === ' ') { event.preventDefault(); open(link.dataset.evidence,link); }
    }
    function onClose() { delete root.dataset.currentEvidence; restore(); }
    for (const el of links) {
      el.setAttribute('role','button');
      el.setAttribute('aria-haspopup','dialog');
    }
    root.addEventListener('click',click);
    root.addEventListener('keydown',keydown);
    dialog.addEventListener('close',onClose);
    const details = root.querySelector('.methods');
    const wasOpen = details.open;
    details.open = false;
    const beforePrint = () => { details.dataset.printOpen = String(details.open); details.open=true; };
    const afterPrint = () => { details.open=details.dataset.printOpen==='true'; delete details.dataset.printOpen; };
    window.addEventListener('beforeprint',beforePrint);
    window.addEventListener('afterprint',afterPrint);
    root.dataset.enhanced = 'true';
    const api = {
      destroy() {
        if (dialog.open) { dialog.close(); restore(); }
        root.removeEventListener('click',click);
        root.removeEventListener('keydown',keydown);
        dialog.removeEventListener('close',onClose);
        window.removeEventListener('beforeprint',beforePrint);
        window.removeEventListener('afterprint',afterPrint);
        for (const el of links) { el.removeAttribute('role'); el.removeAttribute('aria-haspopup'); }
        details.open=wasOpen;
        delete root.dataset.enhanced;
        delete root.dataset.currentEvidence;
        mounted.delete(root);
      }
    };
    mounted.set(root,api);
    return api;
  }
  window.attachEvidenceExplorer=attachEvidenceExplorer;
  document.querySelectorAll('[data-evidence-explorer]').forEach(attachEvidenceExplorer);
})();
