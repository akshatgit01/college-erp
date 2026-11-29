// Top-bar search: fuzzy-filters the pages available in the user's sidebar.
// Ctrl/Cmd+K focuses, arrows move, Enter opens, Esc closes. No external deps.
(function () {
    document.addEventListener('DOMContentLoaded', function () {
        var input = document.getElementById('topbar-search-input');
        var list = document.getElementById('topbar-search-results');
        if (!input || !list) { return; }

        // Collect navigable pages once from the sidebar.
        var pages = [];
        var seen = {};
        document.querySelectorAll('.erpnext-sidebar a.nav-link[href]').forEach(function (a) {
            var href = a.getAttribute('href');
            var textEl = a.querySelector('.nav-text');
            var label = (textEl ? textEl.textContent : a.textContent).trim();
            if (!href || href === '#' || href.indexOf('javascript') === 0 || !label || seen[href]) { return; }
            seen[href] = true;
            var icon = a.querySelector('i');
            pages.push({ href: href, label: label, icon: icon ? icon.className.replace('nav-icon', '').trim() : 'fas fa-file' });
        });

        var active = -1;
        var results = [];

        function render() {
            list.innerHTML = '';
            results.forEach(function (p, i) {
                var li = document.createElement('li');
                li.setAttribute('role', 'option');
                li.className = i === active ? 'active' : '';
                var a = document.createElement('a');
                a.href = p.href;
                var ic = document.createElement('i');
                ic.className = p.icon;
                a.appendChild(ic);
                a.appendChild(document.createTextNode(' ' + p.label));
                li.appendChild(a);
                list.appendChild(li);
            });
            if (!results.length && input.value.trim()) {
                var empty = document.createElement('li');
                empty.className = 'empty';
                empty.textContent = 'No matching pages';
                list.appendChild(empty);
            }
            list.classList.toggle('open', input.value.trim().length > 0);
        }

        input.addEventListener('input', function () {
            var q = input.value.trim().toLowerCase();
            results = q ? pages.filter(function (p) { return p.label.toLowerCase().indexOf(q) !== -1; }).slice(0, 8) : [];
            active = results.length ? 0 : -1;
            render();
        });

        input.addEventListener('keydown', function (e) {
            if (e.key === 'ArrowDown' && results.length) { active = (active + 1) % results.length; render(); e.preventDefault(); }
            else if (e.key === 'ArrowUp' && results.length) { active = (active - 1 + results.length) % results.length; render(); e.preventDefault(); }
            else if (e.key === 'Enter' && active >= 0) { window.location.href = results[active].href; e.preventDefault(); }
            else if (e.key === 'Escape') { input.value = ''; results = []; render(); input.blur(); }
        });

        input.addEventListener('blur', function () { setTimeout(function () { list.classList.remove('open'); }, 150); });
        input.addEventListener('focus', function () { if (input.value.trim()) { list.classList.add('open'); } });

        document.addEventListener('keydown', function (e) {
            if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); input.focus(); input.select(); }
        });
    });
})();
