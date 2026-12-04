/* eigensound|lab — small page behaviours. Everything works without this file;
   it adds the catalogue filter, the "recently updated" marker and click-to-load videos. */
(function () {
  'use strict';
  var doc = document;

  /* ---- catalogue: filter by field, show a first batch then all ---- */
  var cat = doc.querySelector('[data-catalogue]');
  if (cat) {
    var tiles = Array.prototype.slice.call(cat.querySelectorAll('.tile'));
    var filters = cat.querySelector('.filters');
    var pills = Array.prototype.slice.call(cat.querySelectorAll('[data-filter]'));
    var more = cat.querySelector('[data-more]');
    var count = cat.querySelector('[data-count]');
    var initial = parseInt(cat.getAttribute('data-initial'), 10) || 9;
    var field = 'all';
    var expanded = false;

    var render = function () {
      var matching = tiles.filter(function (t) { return field === 'all' || t.getAttribute('data-field') === field; });
      var limit = (!expanded && field === 'all' && matching.length > initial) ? initial : matching.length;
      tiles.forEach(function (t) { t.hidden = true; });
      matching.forEach(function (t, i) { t.hidden = i >= limit; });
      if (more) {
        more.hidden = limit >= matching.length;
        more.textContent = 'Show all ' + matching.length;
      }
      if (count) {
        var label = '';
        pills.forEach(function (p) { if (p.getAttribute('data-filter') === field) { label = p.textContent; } });
        count.textContent = field === 'all' ? matching.length + ' instruments and tools' : matching.length + ' in ' + label;
      }
      pills.forEach(function (p) {
        var on = p.getAttribute('data-filter') === field;
        p.classList.toggle('is-on', on);
        p.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    };

    /* hide filter buttons for fields that have no tools yet */
    pills.forEach(function (p) {
      var f = p.getAttribute('data-filter');
      if (f !== 'all' && !tiles.some(function (t) { return t.getAttribute('data-field') === f; })) { p.hidden = true; p.style.display = 'none'; }
      p.addEventListener('click', function () { field = f; expanded = false; render(); });
    });
    if (more) { more.addEventListener('click', function () { expanded = true; render(); }); }
    if (filters) { filters.hidden = false; }
    render();
  }

  /* ---- recently updated tools ---- */
  var days = parseInt(doc.body.getAttribute('data-fresh-days'), 10) || 30;
  var now = Date.now();
  Array.prototype.forEach.call(doc.querySelectorAll('.tile[data-updated]'), function (t) {
    var then = Date.parse(t.getAttribute('data-updated') + 'T00:00:00Z');
    if (isNaN(then)) { return; }
    var age = Math.floor((now - then) / 86400000);
    if (age < 0 || age > days) { return; }
    t.classList.add('is-fresh');
    var label = t.querySelector('.fresh-label');
    if (label) {
      label.textContent = age === 0 ? 'updated today' : age === 1 ? 'updated yesterday' : 'updated ' + age + ' days ago';
      label.hidden = false;
    }
  });

  /* ---- videos: load the YouTube player only after a click ---- */
  Array.prototype.forEach.call(doc.querySelectorAll('[data-yt]'), function (link) {
    link.addEventListener('click', function (ev) {
      var id = link.getAttribute('data-yt');
      if (!/^[\w-]{6,20}$/.test(id)) { return; }
      ev.preventDefault();
      var frame = doc.createElement('iframe');
      frame.src = 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1&rel=0';
      frame.title = link.getAttribute('aria-label') || 'Video';
      frame.allow = 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture';
      frame.allowFullscreen = true;
      var holder = doc.createElement('div');
      holder.className = 'video-frame';
      holder.appendChild(frame);
      link.parentNode.replaceChild(holder, link);
    });
  });
})();
