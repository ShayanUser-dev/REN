/* SHIVA HAIR COMPANY — progressive, dependency-free interactions */
(function () {
  'use strict';

  document.documentElement.classList.add('js');

  function byData(name, root) {
    return (root || document).querySelectorAll('[data-' + name + ']');
  }

  /* Navigation */
  var navToggle = document.querySelector('[data-nav-toggle]');
  var nav = document.querySelector('[data-primary-nav]');
  if (navToggle && nav) {
    navToggle.addEventListener('click', function () {
      var open = nav.classList.toggle('is-open');
      navToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      navToggle.querySelector('span').textContent = open ? 'Close' : 'Menu';
    });
    nav.addEventListener('click', function (event) {
      if (event.target.closest('a')) {
        nav.classList.remove('is-open');
        navToggle.setAttribute('aria-expanded', 'false');
        navToggle.querySelector('span').textContent = 'Menu';
      }
    });
  }

  /* Marketplace filter drawer and auto-submit */
  var filterPanel = document.querySelector('[data-filters-panel]');
  var filterOpen = document.querySelector('[data-filter-open]');
  var filterClose = document.querySelector('[data-filter-close]');
  var backdrop = null;

  function closeFilters() {
    if (!filterPanel) return;
    filterPanel.classList.remove('is-open');
    document.body.classList.remove('filters-open');
    if (filterOpen) filterOpen.setAttribute('aria-expanded', 'false');
    if (backdrop) backdrop.classList.remove('is-open');
  }

  function openFilters() {
    if (!filterPanel || !filterOpen) return;
    if (!backdrop) {
      backdrop = document.createElement('div');
      backdrop.className = 'filter-backdrop';
      backdrop.setAttribute('aria-hidden', 'true');
      backdrop.addEventListener('click', closeFilters);
      document.body.appendChild(backdrop);
    }
    filterPanel.classList.add('is-open');
    document.body.classList.add('filters-open');
    backdrop.classList.add('is-open');
    filterOpen.setAttribute('aria-expanded', 'true');
    var first = filterPanel.querySelector('select, input, button');
    if (first) first.focus();
  }

  if (filterOpen) filterOpen.addEventListener('click', openFilters);
  if (filterClose) filterClose.addEventListener('click', closeFilters);
  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape') closeFilters();
  });

  var filterForm = document.querySelector('[data-filter-form]');
  if (filterForm) {
    byData('auto-submit', filterForm).forEach(function (control) {
      control.addEventListener('change', function () {
        if (typeof filterForm.requestSubmit === 'function') filterForm.requestSubmit();
        else filterForm.submit();
      });
    });
  }

  /* Editorial image gallery */
  var gallery = document.querySelector('[data-gallery]');
  if (gallery) {
    var main = gallery.querySelector('[data-gallery-main]');
    byData('gallery-thumb', gallery).forEach(function (thumb) {
      thumb.addEventListener('click', function () {
        if (!main) return;
        main.src = thumb.getAttribute('data-full') || main.src;
        main.alt = thumb.getAttribute('data-alt') || main.alt;
        byData('gallery-thumb', gallery).forEach(function (item) { item.classList.remove('is-active'); });
        thumb.classList.add('is-active');
      });
    });
  }

  /* Copy private management links */
  byData('copy-button').forEach(function (button) {
    button.addEventListener('click', async function () {
      var scope = button.closest('.confirmation__token') || document;
      var source = scope.querySelector('[data-copy-source]');
      if (!source) return;
      var original = button.textContent;
      try {
        if (navigator.clipboard && window.isSecureContext) {
          await navigator.clipboard.writeText(source.value);
        } else {
          source.select();
          document.execCommand('copy');
        }
        button.textContent = 'Copied';
      } catch (error) {
        source.select();
        button.textContent = 'Select and copy';
      }
      window.setTimeout(function () { button.textContent = original; }, 2200);
    });
  });

  /* Confirm destructive controls */
  byData('confirm').forEach(function (control) {
    control.addEventListener('click', function (event) {
      if (!window.confirm(control.getAttribute('data-confirm'))) event.preventDefault();
    });
  });

  /* Client-side photograph resizing and metadata removal */
  function loadImage(file) {
    return new Promise(function (resolve, reject) {
      var url = URL.createObjectURL(file);
      var image = new Image();
      image.onload = function () { URL.revokeObjectURL(url); resolve(image); };
      image.onerror = function () { URL.revokeObjectURL(url); reject(new Error('Image could not be read')); };
      image.src = url;
    });
  }

  function canvasBlob(canvas, mime, quality) {
    return new Promise(function (resolve) {
      canvas.toBlob(function (blob) { resolve(blob); }, mime, quality);
    });
  }

  async function optimizeFile(file, index) {
    var image = await loadImage(file);
    var maxEdge = 1600;
    var scale = Math.min(1, maxEdge / Math.max(image.naturalWidth, image.naturalHeight));
    var width = Math.max(1, Math.round(image.naturalWidth * scale));
    var height = Math.max(1, Math.round(image.naturalHeight * scale));
    var canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    var context = canvas.getContext('2d');
    context.fillStyle = '#ffffff';
    context.fillRect(0, 0, width, height);
    context.drawImage(image, 0, 0, width, height);
    var probe = canvas.toDataURL('image/webp', 0.82);
    var mime = probe.indexOf('data:image/webp') === 0 ? 'image/webp' : 'image/jpeg';
    var blob = await canvasBlob(canvas, mime, 0.82);
    if (!blob) throw new Error('Image compression failed');
    var extension = mime === 'image/webp' ? 'webp' : 'jpg';
    var name = 'seller-photo-' + (index + 1) + '-' + Date.now() + '.' + extension;
    return new File([blob], name, { type: mime, lastModified: Date.now() });
  }

  byData('optimize-uploads').forEach(function (form) {
    form.addEventListener('submit', async function (event) {
      if (form.dataset.optimizedDone === '1') return;
      var input = form.querySelector('[data-image-input]');
      var status = form.querySelector('[data-upload-status]');
      var optimizedFlag = form.querySelector('[data-client-optimized]');
      var submitButton = form.querySelector('[data-submit-button]');
      var files = input && input.files ? Array.prototype.slice.call(input.files) : [];
      if (!files.length) {
        if (optimizedFlag) optimizedFlag.value = '0';
        return;
      }
      if (files.length > 6) {
        event.preventDefault();
        if (status) status.textContent = 'Please select no more than six photographs.';
        return;
      }
      event.preventDefault();
      if (status) status.textContent = 'Preparing ' + files.length + ' photograph' + (files.length === 1 ? '' : 's') + '…';
      if (submitButton) submitButton.disabled = true;
      try {
        var optimized = [];
        for (var i = 0; i < files.length; i += 1) {
          optimized.push(await optimizeFile(files[i], i));
        }
        if (typeof DataTransfer !== 'undefined') {
          var transfer = new DataTransfer();
          optimized.forEach(function (file) { transfer.items.add(file); });
          input.files = transfer.files;
          if (optimizedFlag) optimizedFlag.value = '1';
          if (status) status.textContent = 'Photographs optimized. Submitting…';
        } else if (status) {
          status.textContent = 'Submitting original photographs…';
        }
      } catch (error) {
        if (optimizedFlag) optimizedFlag.value = '0';
        if (status) status.textContent = 'Photographs could not be optimized; submitting originals within the size limit.';
      }
      form.dataset.optimizedDone = '1';
      if (submitButton) submitButton.disabled = false;
      HTMLFormElement.prototype.submit.call(form);
    });
  });

  /* Restrained reveal animation */
  var revealItems = byData('reveal');
  if (revealItems.length) {
    if ('IntersectionObserver' in window) {
      var observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-visible');
            observer.unobserve(entry.target);
          }
        });
      }, { threshold: 0.08, rootMargin: '0px 0px -30px 0px' });
      revealItems.forEach(function (item) { observer.observe(item); });
    } else {
      revealItems.forEach(function (item) { item.classList.add('is-visible'); });
    }
  }
}());
